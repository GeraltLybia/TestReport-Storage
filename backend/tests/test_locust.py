import json

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.routes.locust import router
from app.dependencies import get_locust_storage
from app.services.locust import LocustStorage
from app.services.reporting.context import StorageContext

pytestmark = pytest.mark.anyio

BASE = "/api/locust/reports"


def html(**overrides):
    row = dict(
        name="/test",
        method="GET",
        num_requests=10,
        num_failures=2,
        total_rps=2.5,
        avg_response_time=12,
        **{"response_time_percentile_0.95": 23},
    )
    data = dict(
        is_report=True,
        host="http://example.test",
        locustfile="example.py",
        start_time="2026-01-01T10:00:00Z",
        end_time="2026-01-01T10:00:04Z",
        requests_statistics=[row, dict(row, name="Aggregated", method="")],
        history=[dict(user_count=["t", 3], current_rps=["t", 5])],
        failures_statistics=[dict(name="/test", method="GET", occurrences=2, error="timeout")],
        exceptions_statistics=[dict(count=1, msg="error")],
    )
    data.update(overrides)
    return (
        "<html><head></head><body><script>window.templateArgs = "
        + json.dumps(data, indent=2)
        + ';\nwindow.theme = "dark"</script></body></html>'
    ).encode()


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path):
    ctx = StorageContext(
        tmp_path / "reports",
        tmp_path / "history",
        tmp_path / "archive",
        tmp_path / "index",
        5,
        100,
        4096,
        10,
        locust_max_reports=1,
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_locust_storage] = lambda: LocustStorage(ctx)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as session:
        yield session


async def upload(client, content, name="отчёт.html"):
    return await client.post(BASE + "/upload", files={"file": (name, content, "text/html")})


async def test_locust_lifecycle(client, tmp_path):
    raw = html()
    result = await upload(client, raw)
    assert result.status_code == 200
    report = result.json()["report"]
    path = BASE + "/" + result.json()["id"]
    assert (await client.get(BASE)).json() == [report]
    assert report["peak_users"] == 3 and report["peak_rps"] == 5
    assert report["total"]["num_requests"] == 10
    assert report["total"]["p95"] == 23
    assert "requests" not in report
    detail = (await client.get(path + "/dashboard")).json()
    assert len(detail["requests"]) == 1
    assert detail["failures"][0]["occurrences"] == 2
    assert detail["exceptions"][0]["msg"] == "error"
    view = await client.get(path + "/view")
    assert "sandbox allow-scripts" in view.headers["Content-Security-Policy"]
    assert b"localStorage" in view.content
    download = await client.get(path + "/download")
    assert download.content == raw
    assert download.headers["Content-Disposition"].startswith("attachment")
    assert not (tmp_path / "reports").exists()
    assert (await client.delete(path)).status_code == 200
    assert (await client.get(path + "/view")).status_code == 404
    assert (await client.get(BASE)).json() == []


@pytest.mark.parametrize(
    "data",
    [b"", b"<html>other</html>", html(is_report=False), html(requests_statistics=[]), html(history=[{}])],
    ids=["empty", "unrelated", "not-report", "no-total", "bad-history"],
)
async def test_bad_input(client, tmp_path, data):
    assert (await upload(client, data)).status_code == 400
    assert not list((tmp_path / "locust").iterdir())


async def test_limits_and_isolation(client, tmp_path):
    allure = tmp_path / "reports" / "allure"
    allure.mkdir(parents=True)
    first = (await upload(client, html())).json()["id"]
    assert (await upload(client, html(), "report.zip")).status_code == 400
    assert (await upload(client, b"x" * 4097)).status_code == 413
    assert (await client.get(BASE)).json()[0]["id"] == first
    second = (await upload(client, html(history=[]))).json()["report"]
    assert second["peak_users"] is None
    assert (await client.get(BASE)).json() == [second]
    assert (await client.get(f"{BASE}/{first}/download")).status_code == 404
    history = (await client.get(BASE + "/history")).json()
    assert {run["id"]: run["has_html"] for run in history} == {first: False, second["id"]: True}
    assert all(run["requests"][0]["num_requests"] == 10 for run in history)
    assert (await client.delete(BASE + "/" + second["id"])).status_code == 200
    assert [r["id"] for r in (await client.get(BASE + "/history")).json()] == [first]
    assert allure.exists()


async def test_locust_openapi(client):
    spec = (await client.get("/openapi.json")).json()
    paths = spec["paths"]
    assert len(paths) == 9
    analytics = paths[BASE + "/dashboard"]["get"]
    assert {param["name"] for param in analytics["parameters"]} == {
        "host",
        "locustfile",
        "user_class",
        "task",
        "method",
        "endpoint",
        "start_from",
        "start_before",
    }
    assert "post" in paths[BASE + "/rebuild-index"]
    for operations in paths.values():
        for operation in operations.values():
            assert operation["description"] and operation["summary"]
            assert operation["tags"] == ["locust"]
    post = paths[BASE + "/upload"]["post"]
    ref = post["requestBody"]["content"]["multipart/form-data"]["schema"]["$ref"]
    schemas = spec["components"]["schemas"]
    assert schemas[ref.split("/")[-1]]["properties"]["file"]["format"] == "binary"
    assert {"200", "400", "413", "422"} <= post["responses"].keys()
    assert schemas["UploadResult"]["example"]["report"]["total"]["p95"] == 160
    assert schemas["HistoryRun"]["example"]["has_html"] is True
    for suffix, mime in [("view", "text/html"), ("download", "application/octet-stream")]:
        responses = paths[f"{BASE}/{{report_id}}/{suffix}"]["get"]["responses"]
        assert mime in responses["200"]["content"]
        assert "404" in responses


async def test_incremental_and_recovery(client, tmp_path, monkeypatch):
    from app.services.locust_index import LocustIndex

    first = (await upload(client, html())).json()["id"]
    index = tmp_path / "locust_history_index.json"
    assert json.loads(index.read_bytes())["runs"][0]["id"] == first
    with monkeypatch.context() as patch:

        def unexpected_scan(self):
            pytest.fail("Normal dashboard reads and uploads must not scan source files")

        patch.setattr(LocustIndex, "_read_sources", unexpected_scan)
        second = (await upload(client, html())).json()["id"]
        before = index.stat().st_mtime_ns
        dashboard = (await client.get(BASE + "/dashboard")).json()
        assert dashboard["indexed"] == 2
        assert index.stat().st_mtime_ns == before
        assert [p["has_html"] for p in dashboard["runs"]] == [True, False]
    index.unlink()
    assert (await client.get(BASE + "/dashboard")).json() == dashboard
    index.write_text("invalid")
    assert (await client.get(BASE + "/dashboard")).json() == dashboard
    assert (await client.post(BASE + "/rebuild-index")).json() == {"indexed": 2, "limit": 1000}
    assert [r["id"] for r in json.loads(index.read_bytes())["runs"]] == [second, first]


async def test_aggregate_and_filters(client):
    await upload(client, html())
    row = dict(
        method="GET",
        name="/test",
        num_requests=90,
        num_failures=0,
        total_rps=5,
        avg_response_time=2,
        **{"response_time_percentile_0.95": 30},
    )
    await upload(
        client,
        html(
            start_time="2026-01-02T10:00:00Z",
            end_time="2026-01-02T10:01:00Z",
            requests_statistics=[row, dict(row, method="", name="Aggregated")],
            failures_statistics=[],
            exceptions_statistics=[dict(msg="error", count=3), dict(msg="error", count=2)],
        ),
    )
    url = BASE + "/dashboard"
    data = (await client.get(url)).json()
    assert data["total"] == dict(num_requests=100, num_failures=2, rate=2, avg=3)
    assert data["failed_runs"] == 1
    assert data["operations"][0]["delta"] == 7
    assert data["issues"][0] == dict(message="Исключение · error", runs=2, count=6)
    assert "requests" not in data["runs"][0]
    assert data["peak_users"] == 3 and data["peak_rps"] == 5
    await upload(client, html(host="other", locustfile="other.py"))
    assert len((await client.get(url)).json()["operations"]) == 2
    for params in [
        {"host": "other"},
        {"locustfile": "other.py"},
        {"start_from": "2026-01-02T10:00:00Z", "start_before": "2026-01-03T00:00:00Z"},
    ]:
        selected = (await client.get(url, params=params)).json()
        assert selected["indexed"] == 3 and len(selected["runs"]) == 1
        assert selected["operations"][0]["delta"] is None
    before = "2026-01-01T10:00:00Z"
    empty = (await client.get(url, params={"start_before": before})).json()
    assert empty["runs"] == [] and empty["total"]["rate"] is None
    assert (await client.get(url, params={"start_from": before, "start_before": before})).status_code == 400
    assert (await client.get(url, params={"start_from": "bad"})).status_code == 422


async def test_index_limit_backfill_and_change(tmp_path):
    from dataclasses import replace
    from io import BytesIO
    from uuid import UUID
    from fastapi import UploadFile

    ctx = StorageContext(
        tmp_path / "reports",
        tmp_path / "history",
        tmp_path / "archive",
        tmp_path / "index",
        1,
        100,
        4096,
        1,
        locust_max_reports=3,
        locust_max_indexed_runs=2,
    )
    store = LocustStorage(ctx)

    def add(day):
        content = html(start_time=f"2026-01-0{day}T00:00:00Z", end_time=f"2026-01-0{day}T01:00:00Z")
        return store.upload(UploadFile(BytesIO(content), filename="test.html")).id

    latest, middle, oldest = add(3), add(2), add(1)
    assert len(store.list_reports()) == 3
    assert [r.id for r in store.history()] == [latest, middle]
    expanded = LocustStorage(replace(ctx, locust_max_indexed_runs=3))
    assert [r.id for r in expanded.history()] == [latest, middle, oldest]
    assert len(store.history()) == 2
    store.delete(UUID(latest))
    assert [r.id for r in store.history()] == [middle, oldest]


async def test_independent_config(monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("APP_MAX_REPORTS", "2")
    monkeypatch.setenv("APP_LOCUST_MAX_REPORTS", "4")
    monkeypatch.setenv("APP_MAX_INDEXED_RUNS", "6")
    monkeypatch.setenv("APP_LOCUST_MAX_INDEXED_RUNS", "8")
    config = get_settings()
    assert (config.max_reports, config.locust_max_reports) == (2, 4)
    assert (config.max_indexed_runs, config.locust_max_indexed_runs) == (6, 8)
    monkeypatch.setenv("APP_LOCUST_MAX_REPORTS", "0")
    with pytest.raises(ValueError):
        get_settings()


async def test_class_tasks_and_endpoint(client):
    tasks = {
        "per_class": {
            "Buyer": {"tasks": {"create_order": {}, "Flow": {"tasks": {"send_order": {}}}}},
            "Admin": {"tasks": {"approve": {}}},
        }
    }
    get = dict(
        name="/orders",
        method="GET",
        num_requests=10,
        num_failures=0,
        total_rps=5,
        avg_response_time=30,
        **{"response_time_percentile_0.95": 60, "response_time_percentile_0.99": 70},
    )
    post = dict(get, method="POST", num_requests=2, num_failures=1, total_rps=1, avg_response_time=90)
    total = dict(get, name="Aggregated", method="", num_requests=12, num_failures=1, total_rps=6)
    for i, script in enumerate(["first.py", "renamed.py"]):
        post["response_time_percentile_0.95"] = 100 + i
        await upload(
            client,
            html(
                tasks=tasks,
                locustfile=script,
                requests_statistics=[get, post, total],
                start_time=f"2026-01-0{i + 1}T00:00:00Z",
                end_time=f"2026-01-0{i + 1}T00:01:00Z",
                failures_statistics=[dict(name="/orders", method="POST", error="timeout", occurrences=1)],
            ),
        )
    await upload(client, html(tasks={"total": {"Other": {"tasks": {"approve": {}}}}}))
    url = BASE + "/dashboard"
    params = dict(user_class="Buyer", task="send_order", method="POST", endpoint="/orders")
    data = (await client.get(url, params=params)).json()
    assert data["classes"] == ["Admin", "Buyer", "Other"]
    assert data["tasks"] == ["create_order", "send_order"]
    assert [r["method"] for r in data["endpoints"]] == ["GET", "POST"]
    assert data["total"] == dict(num_requests=4, num_failures=2, avg=90, rate=50)
    assert data["failed_runs"] == 2
    assert data["peak_users"] is None and data["peak_rps"] is None
    assert data["max_run_rps"] == 1
    assert [(r["num_failures"], r["avg_response_time"]) for r in data["runs"]] == [(1, 90), (1, 90)]
    assert [r["p95"] for r in data["runs"]] == [101, 100]
    assert len(data["operations"]) == 1 and data["operations"][0]["delta"] == 1
    assert data["issues"] == [dict(message="POST /orders · timeout", runs=2, count=2)]
    get_only = (await client.get(url, params=dict(params, method="GET"))).json()
    assert get_only["total"]["num_requests"] == 20 and not get_only["issues"]
    assert (await client.get(url, params=dict(params, task="approve"))).json()["runs"] == []
    assert (await client.get(url, params={"endpoint": "/orders"})).status_code == 400


async def test_existing_html_migrates_before_rotation(client, tmp_path):
    rid = (await upload(client, html(tasks={"per_class": {"Buyer": {"tasks": {"order": {}}}}}))).json()["id"]
    source = tmp_path / "locust" / rid / "dashboard.json"
    old = json.loads(source.read_text())
    old.pop("tasks_by_class")
    source.write_text(json.dumps(old))
    index = tmp_path / "locust_history_index.json"
    index.write_text(json.dumps(dict(json.loads(index.read_text()), version=1)))
    data = (await client.get(BASE + "/dashboard")).json()
    assert data["classes"] == ["Buyer"]
    assert json.loads(source.read_text())["tasks_by_class"] == {"Buyer": ["order"]}
    await upload(client, html())
    await client.post(BASE + "/rebuild-index")
    archived = (await client.get(BASE + "/dashboard", params={"task": "order"})).json()["runs"]
    assert [r["id"] for r in archived] == [rid] and not archived[0]["has_html"]
