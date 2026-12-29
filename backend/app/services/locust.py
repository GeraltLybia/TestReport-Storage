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
from .reporting.context import StorageContext

logger = logging.getLogger(__name__)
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
        data = TemplateArgs.model_validate_json(html[marker.end():end.start() + 1])
        size = len(html)
    if data.end_time < data.start_time:
        raise ValueError("Invalid time range")
    totals = [row for row in data.requests_statistics if row.name == "Aggregated" and not row.method]
    if len(totals) != 1:
        raise ValueError("Missing or ambiguous totals")
    return Dashboard(
        id=report_id, name=name, size=size, created_at=datetime.now(timezone.utc),
        host=data.host, locustfile=data.locustfile, start_time=data.start_time, end_time=data.end_time,
        total=totals[0], requests=[row for row in data.requests_statistics if row is not totals[0]],
        peak_users=max((point.user_count[1] for point in data.history), default=None),
        peak_rps=max((point.current_rps[1] for point in data.history), default=None),
        failures=data.failures_statistics, exceptions=data.exceptions_statistics,
    )


class LocustStorage:
    def __init__(self, context: StorageContext):
        self.root = context.reports_folder.parent / "locust"
        self.root.mkdir(parents=True, exist_ok=True)
        self.archive = self.root / "history"
        self.context = context
        self.lock = Lock()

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
        # Existing reports already have dashboard.json. Only evicted HTML needs an archive.
        runs = {}
        with self.lock:
            paths = list(self.archive.glob("*.json")) + list(self.root.glob("*/dashboard.json"))
            for path in paths:
                if path.parent.name.startswith("."):
                    continue
                try:
                    data = Dashboard.model_validate_json(path.read_bytes())
                    runs[data.id] = HistoryRun(**data.model_dump(), has_html=path.parent != self.archive)
                except (OSError, ValueError):
                    logger.warning("Cannot load Locust run %s", path)
        return sorted(runs.values(), key=lambda run: run.start_time.timestamp(), reverse=True)

    def upload(self, file: UploadFile) -> Summary:
        name = Path((file.filename or "").replace("\\", "/")).name
        if not name.lower().endswith(".html"):
            raise HTTPException(400, "Загрузите HTML-отчёт Locust")
        report_id = str(uuid4())
        with TemporaryDirectory(dir=self.root, prefix=".upload-") as temp:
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
                folder.rename(self.root / report_id)
                for old in self.list_reports()[self.context.max_reports:]:
                    self.archive.mkdir(exist_ok=True)
                    directory = self.root / old.id
                    (directory / "dashboard.json").replace(self.archive / f"{old.id}.json")
                    shutil.rmtree(directory)
            return summary

    def delete(self, report_id: UUID):
        with self.lock:
            shutil.rmtree(self.directory(report_id))
