import mmap
import re
from datetime import datetime, timezone
from pathlib import Path

from ..schemas.locust import Dashboard, TemplateArgs

# Locust exports a JSON assignment followed by optional theme settings.
_ARGS = re.compile(rb"<script\b[^<>]*>\s*window\.templateArgs\s*=\s*", re.I)
_END = re.compile(rb"}\s*(?:;\s*)?(?:window\.theme\s*=|</script\s*>)", re.I)


def task_names(details: object) -> list[str]:
    """Collect leaf functions, including functions nested under TaskSets."""
    if not isinstance(details, dict) or not isinstance(details.get("tasks"), dict):
        return []
    names = set()
    for name, child in details["tasks"].items():
        names.update(task_names(child) or [name])
    return sorted(names)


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
    tasks = data.tasks or {}
    classes = tasks.get("per_class") or tasks.get("total") or {}
    classes = classes if isinstance(classes, dict) else {}
    return Dashboard(
        tasks_by_class={key: task_names(classes[key]) for key in sorted(classes)},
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
