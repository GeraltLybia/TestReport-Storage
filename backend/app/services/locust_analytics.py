from collections import Counter, defaultdict
from datetime import datetime

from ..schemas.locust import (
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


def point(run: HistoryRun) -> RunPoint:
    stats = run.total
    return RunPoint(
        id=run.id,
        name=run.name,
        host=run.host,
        locustfile=run.locustfile,
        start_time=run.start_time,
        end_time=run.end_time,
        has_html=run.has_html,
        peak_users=run.peak_users,
        num_requests=stats.num_requests,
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
) -> LocustAnalytics:
    # Preserve the index order so the first two occurrences are the latest comparable runs.
    selected = [
        r
        for r in history
        if (not host or (r.host or "Не указан") == host)
        and (not locustfile or r.locustfile == locustfile)
        and (not start_from or r.start_time.timestamp() >= start_from.timestamp())
        and (not start_before or r.start_time.timestamp() < start_before.timestamp())
    ]
    groups = defaultdict(list)
    occurrences = Counter()
    affected = Counter()
    for run in selected:
        for stats in run.requests:
            groups[run.host, run.locustfile, stats.method, stats.name].append(stats)
        messages = Counter()
        for failure in run.failures:
            messages[f"{failure.method} {failure.name} · {failure.error}"] += failure.occurrences
        for exc in run.exceptions:
            messages[f"Исключение · {exc.msg}"] += exc.count
        occurrences.update(messages)
        affected.update(messages.keys())

    operations = []
    for (target, script, method, name), rows in groups.items():
        current = rows[0].p95
        previous = rows[1].p95 if len(rows) > 1 else None
        operations.append(
            OperationTotals(
                host=target,
                locustfile=script,
                method=method,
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
        total=summarize([r.total for r in selected]),
        failed_runs=sum(r.total.num_failures > 0 for r in selected),
        peak_rps=max((r.peak_rps for r in selected if r.peak_rps is not None), default=None),
        peak_users=max((r.peak_users for r in selected if r.peak_users is not None), default=None),
        runs=[point(r) for r in selected],
        operations=sorted(operations, key=lambda g: (g.num_failures, g.num_requests), reverse=True),
        issues=sorted(issues, key=lambda i: (i.runs, i.count), reverse=True),
    )
