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
    row = dict(name="/test", method="GET", num_requests=10, num_failures=2,
               total_rps=2.5, avg_response_time=12, **{"response_time_percentile_0.95": 23})
    data = dict(
        is_report=True, host="http://example.test", locustfile="example.py",
        start_time="2026-01-01T10:00:00Z", end_time="2026-01-01T10:00:04Z",
        requests_statistics=[row, dict(row, name="Aggregated", method="")],
        history=[dict(user_count=["t", 3], current_rps=["t", 5])],
        failures_statistics=[dict(name="/test", method="GET", occurrences=2, error="timeout")],
        exceptions_statistics=[dict(count=1, msg="error")],
    )
    data.update(overrides)
    return ('<html><head></head><body><script>window.templateArgs = '
            + json.dumps(data, indent=2) + ';\nwindow.theme = "dark"</script></body></html>').encode()


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(tmp_path):
    ctx = StorageContext(tmp_path / "reports", tmp_path / "history", tmp_path / "archive",
                         tmp_path / "index", 1, 100, 4096, 10)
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


@pytest.mark.parametrize("data", [b"", b"<html>other</html>", html(is_report=False),
                                  html(requests_statistics=[]), html(history=[{}])],
                         ids=["empty", "unrelated", "not-report", "no-total", "bad-history"])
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
    assert len(paths) == 7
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
