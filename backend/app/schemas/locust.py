from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Metric = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Count = Annotated[int, Field(ge=0, strict=True)]


class RequestStats(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    name: str
    method: str
    num_requests: Count = Field(description="Всего запросов, включая неуспешные")
    num_failures: Count = Field(description="Неуспешные запросы")
    total_rps: Metric = Field(description="Среднее число запросов в секунду за прогон")
    avg_response_time: Metric | None = Field(description="Среднее время ответа в мс")
    p95: Metric | None = Field(
        None,
        validation_alias="response_time_percentile_0.95",
        description="95-й перцентиль времени ответа в мс",
    )
    p99: Metric | None = Field(
        None,
        validation_alias="response_time_percentile_0.99",
        description="99-й перцентиль времени ответа в мс",
    )


class Failure(BaseModel):
    name: str
    method: str
    error: str
    occurrences: Count


class ExceptionStats(BaseModel):
    msg: str
    count: Count


class Sample(BaseModel):
    user_count: tuple[str, Count]
    current_rps: tuple[str, Metric]


class TemplateArgs(BaseModel):
    tasks: dict | None = None
    is_report: Literal[True]
    host: str | None = None
    locustfile: str
    start_time: datetime
    end_time: datetime
    requests_statistics: list[RequestStats]
    failures_statistics: list[Failure] = []
    exceptions_statistics: list[ExceptionStats] = []
    history: list[Sample] = []


_REPORT_ID = "c31462c6-eb96-43b4-9ed8-11f977477342"
_SUMMARY = {
    "id": _REPORT_ID,
    "name": "report.html",
    "size": 912743,
    "created_at": "2026-04-06T14:03:00Z",
    "host": "https://stand.example.org",
    "locustfile": "locustfile.py",
    "start_time": "2026-04-06T14:01:00Z",
    "end_time": "2026-04-06T14:02:00Z",
    "peak_users": 10,
    "peak_rps": 15,
    "total": {
        "name": "Aggregated",
        "method": "",
        "num_requests": 600,
        "num_failures": 3,
        "total_rps": 10,
        "avg_response_time": 109.2,
        "p95": 160,
        "p99": 190,
    },
}
_DETAIL = {
    **_SUMMARY,
    "tasks_by_class": {"OrderUser": ["list_orders"]},
    "requests": [{**_SUMMARY["total"], "name": "/orders", "method": "GET"}],
    "failures": [{"method": "GET", "name": "/orders", "error": "HTTP 503", "occurrences": 3}],
    "exceptions": [],
}


class Summary(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": _SUMMARY})

    id: str
    name: str
    size: int = Field(description="Размер исходного HTML в байтах")
    created_at: datetime = Field(description="Время загрузки отчёта")
    host: str | None
    locustfile: str
    start_time: datetime
    end_time: datetime
    total: RequestStats
    peak_users: int | None = Field(description="Максимум пользователей по точкам истории, null без истории")
    peak_rps: float | None = Field(description="Максимальный RPS по точкам истории, null без истории")


class Dashboard(Summary):
    model_config = ConfigDict(json_schema_extra={"example": _DETAIL})

    tasks_by_class: dict[str, list[str]] = Field(
        default_factory=dict, description="Функции задач по классам Locust"
    )
    requests: list[RequestStats]
    failures: list[Failure]
    exceptions: list[ExceptionStats]


class UploadResult(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": _REPORT_ID,
                "message": "Отчёт Locust загружен",
                "report": _SUMMARY,
            }
        }
    )

    id: str
    message: str
    report: Summary


class HistoryRun(Dashboard):
    model_config = ConfigDict(json_schema_extra={"example": {**_DETAIL, "has_html": True}})

    has_html: bool = Field(description="Доступен оригинал для просмотра и скачивания")


class Scenario(BaseModel):
    tasks_by_class: dict[str, list[str]]


class RunPoint(Scenario):
    id: str
    name: str
    host: str | None
    locustfile: str
    start_time: datetime
    end_time: datetime
    has_html: bool
    num_requests: int
    num_failures: int
    avg_response_time: float | None = Field(description="Среднее время ответа в мс")
    rate: float | None = Field(description="Доля ошибок в процентах")
    total_rps: float
    peak_users: int | None
    p95: float | None
    p99: float | None


class LocustTotals(BaseModel):
    num_requests: int
    num_failures: int
    avg: float | None = Field(description="Среднее время ответа в мс с учётом количества запросов")
    rate: float | None = Field(description="Доля ошибок в процентах, null при отсутствии запросов")


class OperationTotals(LocustTotals, Scenario):
    host: str | None
    method: str
    name: str
    count: int
    p95: float | None = Field(description="P95 последнего запуска в мс")
    delta: float | None = Field(description="Изменение P95 относительно предыдущего запуска в мс")


class IssueTotals(BaseModel):
    message: str
    runs: int
    count: int


class Endpoint(BaseModel):
    method: str
    name: str


class LocustAnalytics(BaseModel):
    classes: list[str]
    tasks: list[str] = Field(description="Задачи выбранного класса или всех классов")
    endpoints: list[Endpoint] = Field(description="Операции доступных прогонов до фильтрации по эндпоинту")
    max_run_rps: float | None = Field(description="Максимум среднего RPS среди выбранных прогонов")
    indexed: int = Field(description="Число прогонов до фильтрации")
    hosts: list[str]
    files: list[str]
    total: LocustTotals
    failed_runs: int
    peak_rps: float | None
    peak_users: int | None
    runs: list[RunPoint] = Field(description="Данные графика и таблицы от новых прогонов к старым")
    operations: list[OperationTotals]
    issues: list[IssueTotals]


class IndexStatus(BaseModel):
    indexed: int = Field(description="Количество прогонов после пересборки", examples=[42])
    limit: int = Field(description="Текущий APP_LOCUST_MAX_INDEXED_RUNS", examples=[1000])
