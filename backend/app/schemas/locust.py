from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Metric = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Count = Annotated[int, Field(ge=0, strict=True)]


class RequestStats(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    name: str
    method: str
    num_requests: Count
    num_failures: Count
    total_rps: Metric
    avg_response_time: Metric | None
    p95: Metric | None = Field(None, validation_alias="response_time_percentile_0.95")
    p99: Metric | None = Field(None, validation_alias="response_time_percentile_0.99")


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
    is_report: Literal[True]
    host: str | None = None
    locustfile: str
    start_time: datetime
    end_time: datetime
    requests_statistics: list[RequestStats]
    failures_statistics: list[Failure] = []
    exceptions_statistics: list[ExceptionStats] = []
    history: list[Sample] = []


class Summary(BaseModel):
    id: str
    name: str
    size: int
    created_at: datetime
    host: str | None
    locustfile: str
    start_time: datetime
    end_time: datetime
    total: RequestStats
    peak_users: int | None
    peak_rps: float | None


class Dashboard(Summary):
    requests: list[RequestStats]
    failures: list[Failure]
    exceptions: list[ExceptionStats]


class UploadResult(BaseModel):
    id: str
    message: str
    report: Summary


class HistoryRun(Dashboard):
    has_html: bool
