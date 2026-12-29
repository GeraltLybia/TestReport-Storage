import logging
from collections.abc import Iterator
from heapq import nlargest
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal

from pydantic import BaseModel

from ..schemas.locust import Dashboard, HistoryRun
from .locust_parser import parse_report

logger = logging.getLogger(__name__)


class IndexData(BaseModel):
    version: Literal[2]
    limit: int
    sources: tuple[int, int]
    runs: list[HistoryRun]


def as_run(data: Dashboard, has_html: bool) -> HistoryRun:
    return HistoryRun(**data.model_dump(), has_html=has_html)


def newest(run: HistoryRun):
    return run.start_time.timestamp(), run.created_at.timestamp(), run.id


def atomic_write(path: Path, model: BaseModel):
    handle = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            handle.write(model.model_dump_json().encode())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def read_dashboard(path: Path) -> Dashboard:
    data = Dashboard.model_validate_json(path.read_bytes())
    # Older summaries have no class metadata. Preserve the original upload time and metrics.
    html = path.parent / "report.html"
    if "tasks_by_class" not in data.model_fields_set and html.is_file():
        try:
            parsed = parse_report(html, data.name, data.id)
        except (ValueError, TypeError, OverflowError, OSError):
            logger.warning("Cannot recover Locust scenario from %s", html)
        else:
            data.tasks_by_class = parsed.tasks_by_class
            atomic_write(path, data)
    return data


class LocustIndex:
    """Immutable run files change by addition, rotation or removal under the storage lock."""

    def __init__(self, root: Path, limit: int):
        self.root = root
        self.archive = root / "history"
        self.path = root.parent / "locust_history_index.json"
        self.limit = limit
        self._cached: IndexData | None = None
        self._stamp = None

    def _sources(self):
        return self.root.stat().st_mtime_ns, self.archive.stat().st_mtime_ns if self.archive.exists() else 0

    def _file_stamp(self):
        stat = self.path.stat()
        return stat.st_ino, stat.st_mtime_ns, stat.st_size

    def load(self) -> list[HistoryRun]:
        try:
            stamp = self._file_stamp()
            if self._cached is None or self._stamp != stamp:
                self._cached = IndexData.model_validate_json(self.path.read_bytes())
                self._stamp = stamp
            if self._cached.limit == self.limit and self._cached.sources == self._sources():
                return self._cached.runs
        except FileNotFoundError:
            pass
        except ValueError:
            logger.warning("Rebuilding invalid Locust index")
        return self.rebuild()

    def rebuild(self) -> list[HistoryRun]:
        return self.save(nlargest(self.limit, self._read_sources(), key=newest))

    def _read_sources(self) -> Iterator[HistoryRun]:
        for paths in (self.root.glob("*/dashboard.json"), self.archive.glob("*.json")):
            for path in paths:
                if path.parent.name.startswith("."):
                    continue
                try:
                    data = read_dashboard(path)
                    available = path.parent != self.archive and (path.parent / "report.html").is_file()
                    yield as_run(data, available)
                except (OSError, ValueError):
                    logger.warning("Cannot load Locust run %s", path)

    def save(self, runs: list[HistoryRun]) -> list[HistoryRun]:
        selected = sorted(runs, key=newest, reverse=True)[: self.limit]
        index = IndexData(version=2, limit=self.limit, sources=self._sources(), runs=selected)
        atomic_write(self.path, index)
        self._cached = index
        self._stamp = self._file_stamp()
        return index.runs
