from collections import Counter, defaultdict
from datetime import datetime

from ..schemas.locust import (
    Endpoint,
    HistoryRun,
    IssueTotals,
    LocustAnalytics,
    LocustTotals,
    OperationTotals,
    RequestStats,
    RunPoint,
)


def error_rate(requests: int, failures: int) -> float | None:
    return 100 * failures / requests if requests else None


def summarize(rows: list[RequestStats]) -> LocustTotals:
    requests = failures = timed = 0
    elapsed = 0.0
    for row in rows:
        requests += row.num_requests
        failures += row.num_failures
        if row.avg_response_time is not None:
            timed += row.num_requests
            elapsed += row.avg_response_time * row.num_requests
    return LocustTotals(
        num_requests=requests,
        num_failures=failures,
        rate=error_rate(requests, failures),
        avg=elapsed / timed if timed else None,
    )


def point(run: HistoryRun, stats: RequestStats) -> RunPoint:
    return RunPoint(
        id=run.id,
        name=run.name,
        host=run.host,
        locustfile=run.locustfile,
        start_time=run.start_time,
        end_time=run.end_time,
        has_html=run.has_html,
        tasks_by_class=run.tasks_by_class,
        peak_users=run.peak_users if stats is run.total else None,
        num_requests=stats.num_requests,
        num_failures=stats.num_failures,
        avg_response_time=stats.avg_response_time,
        total_rps=stats.total_rps,
        p95=stats.p95,
        p99=stats.p99,
        rate=error_rate(stats.num_requests, stats.num_failures),
    )


def aggregate(
    history: list[HistoryRun],
    host: str | None = None,
    locustfile: str | None = None,
    start_from: datetime | None = None,
    start_before: datetime | None = None,
    *,
    user_class: str | None = None,
    task: str | None = None,
    method: str | None = None,
    endpoint: str | None = None,
) -> LocustAnalytics:
    # Preserve the index order so the first two occurrences are the latest comparable runs.
    candidates = [
        r
        for r in history
        if (not host or (r.host or "Не указан") == host)
        and (not locustfile or r.locustfile == locustfile)
        and (not user_class or user_class in r.tasks_by_class)
        and (
            not task
            or any(
                task in names
                for cls, names in r.tasks_by_class.items()
                if not user_class or cls == user_class
            )
        )
        and (not start_from or r.start_time.timestamp() >= start_from.timestamp())
        and (not start_before or r.start_time.timestamp() < start_before.timestamp())
    ]
    groups = defaultdict(list)
    occurrences = Counter()
    affected = Counter()
    selected = []
    endpoints = set()
    for run in candidates:
        scenario = tuple(sorted((cls, tuple(names)) for cls, names in run.tasks_by_class.items()))
        rows = []
        for stats in run.requests:
            endpoints.add((stats.method, stats.name))
            if endpoint is None or (stats.method, stats.name) == (method, endpoint):
                rows.append(stats)
                groups[run.host, scenario, stats.method, stats.name].append(stats)
        if endpoint is not None and not rows:
            continue
        selected.append((run, run.total if endpoint is None else rows[0]))
        messages = Counter()
        for failure in run.failures:
            if endpoint is not None and (failure.method, failure.name) != (method, endpoint):
                continue
            messages[f"{failure.method} {failure.name} · {failure.error}"] += failure.occurrences
        if endpoint is None:
            for exc in run.exceptions:
                messages[f"Исключение · {exc.msg}"] += exc.count
        occurrences.update(messages)
        affected.update(messages.keys())

    operations = []
    for (target, scenario, verb, name), rows in groups.items():
        current = rows[0].p95
        previous = rows[1].p95 if len(rows) > 1 else None
        operations.append(
            OperationTotals(
                host=target,
                tasks_by_class=dict(scenario),
                method=verb,
                name=name,
                count=len(rows),
                p95=current,
                delta=current - previous if current is not None and previous is not None else None,
                **summarize(rows).model_dump(),
            )
        )
    issues = [IssueTotals(message=k, count=n, runs=affected[k]) for k, n in occurrences.items()]
    return LocustAnalytics(
        indexed=len(history),
        hosts=sorted({r.host or "Не указан" for r in history}),
        files=sorted({r.locustfile for r in history}),
        classes=sorted({c for r in history for c in r.tasks_by_class}),
        tasks=sorted(
            {
                t
                for r in history
                for cls, names in r.tasks_by_class.items()
                if not user_class or cls == user_class
                for t in names
            }
        ),
        endpoints=[Endpoint(method=m, name=n) for m, n in sorted(endpoints)],
        max_run_rps=max((row.total_rps for _, row in selected), default=None),
        total=summarize([row for _, row in selected]),
        failed_runs=sum(row.num_failures > 0 for _, row in selected),
        peak_rps=max(
            (r.peak_rps for r, _ in selected if endpoint is None and r.peak_rps is not None), default=None
        ),
        peak_users=max(
            (r.peak_users for r, _ in selected if endpoint is None and r.peak_users is not None), default=None
        ),
        runs=[point(r, row) for r, row in selected],
        operations=sorted(operations, key=lambda g: (g.num_failures, g.num_requests), reverse=True),
        issues=sorted(issues, key=lambda i: (i.runs, i.count), reverse=True),
    )
