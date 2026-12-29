import logging
import mmap
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import UUID, uuid4

from fastapi import HTTPException, UploadFile

from ..schemas.locust import Dashboard, HistoryRun, Summary, TemplateArgs
from .locust_index import LocustIndex, as_run
from .reporting.context import StorageContext

logger = logging.getLogger(__name__)
_STORAGE_LOCK = Lock()
# Locust exports a JSON assignment followed by optional theme settings.
_ARGS = re.compile(rb"<script\b[^<>]*>\s*window\.templateArgs\s*=\s*", re.I)
_END = re.compile(rb"}\s*(?:;\s*)?(?:window\.theme\s*=|</script\s*>)", re.I)


def parse_report(path: Path, name: str, report_id: str) -> Dashboard:
    # Match the assignment in its script context, without evaluating JavaScript.
    with path.open("rb") as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as html:
        marker = _ARGS.search(html)
        if not marker:
            raise ValueError("Missing templateArgs")
        end = _END.search(html, marker.end())
        if not end:
            raise ValueError("Incomplete report")
        data = TemplateArgs.model_validate_json(html[marker.end() : end.start() + 1])
        size = len(html)
    if data.end_time < data.start_time:
        raise ValueError("Invalid time range")
    totals = [row for row in data.requests_statistics if row.name == "Aggregated" and not row.method]
    if len(totals) != 1:
        raise ValueError("Missing or ambiguous totals")
    return Dashboard(
        id=report_id,
        name=name,
        size=size,
        created_at=datetime.now(timezone.utc),
        host=data.host,
        locustfile=data.locustfile,
        start_time=data.start_time,
        end_time=data.end_time,
        total=totals[0],
        requests=[row for row in data.requests_statistics if row is not totals[0]],
        peak_users=max((point.user_count[1] for point in data.history), default=None),
        peak_rps=max((point.current_rps[1] for point in data.history), default=None),
        failures=data.failures_statistics,
        exceptions=data.exceptions_statistics,
    )


class LocustStorage:
    def __init__(self, context: StorageContext):
        self.root = context.reports_folder.parent / "locust"
        self.root.mkdir(parents=True, exist_ok=True)
        self.archive = self.root / "history"
        self.context = context
        self.lock = _STORAGE_LOCK
        self.index = LocustIndex(self.root, context.locust_max_indexed_runs)

    def directory(self, report_id: UUID) -> Path:
        path = self.root / str(report_id)
        if not (path / "report.html").is_file():
            raise HTTPException(404, "Отчёт Locust не найден")
        return path

    def list_reports(self) -> list[Summary]:
        items = []
        for path in self.root.glob("*/summary.json"):
            if path.parent.name.startswith("."):
                continue
            try:
                item = Summary.model_validate_json(path.read_bytes())
                if str(UUID(item.id)) == path.parent.name and (path.parent / "report.html").is_file():
                    items.append(item)
            except (OSError, ValueError):
                logger.warning("Cannot load Locust summary %s", path)
        return sorted(items, key=lambda item: item.created_at, reverse=True)

    def history(self) -> list[HistoryRun]:
        with self.lock:
            return self.index.load()

    def rebuild_index(self):
        with self.lock:
            return {"indexed": len(self.index.rebuild()), "limit": self.index.limit}

    def upload(self, file: UploadFile) -> Summary:
        name = Path((file.filename or "").replace("\\", "/")).name
        if not name.lower().endswith(".html"):
            raise HTTPException(400, "Загрузите HTML-отчёт Locust")
        report_id = str(uuid4())
        with TemporaryDirectory(dir=self.root.parent, prefix=".upload-") as temp:
            folder = Path(temp)
            path = folder / "report.html"
            with path.open("wb") as target:
                while chunk := file.file.read(1024 * 1024):
                    if target.tell() + len(chunk) > self.context.max_upload_size_bytes:
                        raise HTTPException(413, "Превышен лимит размера отчёта")
                    target.write(chunk)
            try:
                dashboard = parse_report(path, name, report_id)
            except (ValueError, TypeError, OverflowError) as exc:
                raise HTTPException(400, "Некорректный или неподдерживаемый HTML-отчёт Locust") from exc
            summary = Summary(**dashboard.model_dump(include=set(Summary.model_fields)))
            (folder / "summary.json").write_bytes(summary.model_dump_json().encode())
            (folder / "dashboard.json").write_bytes(dashboard.model_dump_json().encode())
            with self.lock:
                runs = self.index.load()
                folder.rename(self.root / report_id)
                evicted = set()
                for old in self.list_reports()[self.context.locust_max_reports :]:
                    self.archive.mkdir(exist_ok=True)
                    directory = self.root / old.id
                    (directory / "dashboard.json").replace(self.archive / f"{old.id}.json")
                    shutil.rmtree(directory)
                    evicted.add(old.id)
                updated = [
                    run.model_copy(update={"has_html": False}) if run.id in evicted else run for run in runs
                ]
                updated.append(as_run(dashboard, report_id not in evicted))
                self.index.save(updated)
            return summary

    def delete(self, report_id: UUID):
        with self.lock:
            directory = self.directory(report_id)
            runs = self.index.load()
            shutil.rmtree(directory)
            remaining = [run for run in runs if run.id != str(report_id)]
            if len(runs) == self.index.limit and len(remaining) < len(runs):
                # The next oldest source may now be inside the index window.
                self.index.rebuild()
            else:
                self.index.save(remaining)
