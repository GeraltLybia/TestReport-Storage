import re
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, UploadFile
from pydantic import AwareDatetime
from fastapi.responses import FileResponse, HTMLResponse

from ...dependencies import get_locust_storage
from ...schemas.locust import Dashboard, HistoryRun, IndexStatus, LocustAnalytics, Summary, UploadResult
from ...schemas.report import MessageResponse
from ...services.locust import LocustStorage
from ...services.locust_analytics import aggregate
from ...storage_shim import SHIM

router = APIRouter(prefix="/api/locust/reports", tags=["locust"])
Storage = Depends(get_locust_storage)
SANDBOX = {
    "Content-Security-Policy": "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
    "style-src 'unsafe-inline'; img-src data: blob:; font-src data:; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


ReportId = Annotated[
    UUID, Path(description="UUID из ответа на загрузку или из списка доступных HTML-отчётов.")
]


def error_response(description: str, detail: str) -> dict:
    return {
        "description": description,
        "content": {
            "application/json": {
                "schema": {"type": "object", "properties": {"detail": {"type": "string"}}},
                "example": {"detail": detail},
            }
        },
    }


NOT_FOUND = {
    404: error_response(
        "Отчёт не найден или HTML удалён при ротации. Проверьте поле has_html в истории.",
        "Отчёт Locust не найден",
    )
}


@router.get(
    "",
    response_model=list[Summary],
    summary="Список доступных HTML-отчётов",
    description="Возвращает сводки в порядке загрузки, начиная с последней. "
    "Для сводной аналитики используйте `/dashboard`.",
)
def list_reports(service: LocustStorage = Storage):
    return service.list_reports()


@router.get(
    "/history",
    response_model=list[HistoryRun],
    summary="Подробная история в пределах индекса",
    description="Возвращает прогоны по убыванию времени старта, включая метрики после ротации HTML. "
    "Каждый элемент содержит итоги, операции, ошибки и исключения. "
    "При `has_html=false` оригинал уже недоступен. "
    "Лимит задаёт `APP_LOCUST_MAX_INDEXED_RUNS`. Для агрегатов используйте `/dashboard`.",
)
def history(service: LocustStorage = Storage):
    return service.history()


@router.get(
    "/dashboard",
    response_model=LocustAnalytics,
    summary="Аналитика по истории Locust",
    description=(
        "Бэкенд фильтрует индекс по времени старта, хосту и файлу сценария. Возвращает общие показатели, "
        "точки графика, статистику операций и причины ошибок без подробностей каждого запроса. "
        "`indexed`, `hosts` и `files` описывают весь индекс до фильтрации. "
        "Среднее время взвешивается по количеству запросов. Δ P95 сравнивает два последних запуска "
        "операции на одном хосте с одним сценарием в выбранном периоде.\n\n"
        "Время передавайте с часовым поясом. Пример за апрель 2026 года по UTC\n\n"
        "`GET /api/locust/reports/dashboard?start_from=2026-04-01T00:00:00Z&start_before=2026-05-01T00:00:00Z`"
    ),
    responses={
        400: error_response("Некорректный диапазон дат", "start_from должен быть раньше start_before")
    },
)
def locust_dashboard(
    host: str | None = Query(None, description="Точное значение из hosts, включая схему и порт"),
    locustfile: str | None = Query(None, description="Имя сценария из files"),
    start_from: AwareDatetime | None = Query(None, description="Включительно, например 2026-04-01T00:00:00Z"),
    start_before: AwareDatetime | None = Query(
        None, description="Исключительно, например 2026-05-01T00:00:00Z"
    ),
    service: LocustStorage = Storage,
):
    if start_from and start_before and start_from >= start_before:
        raise HTTPException(400, "start_from должен быть раньше start_before")
    return aggregate(service.history(), host, locustfile, start_from, start_before)


@router.post(
    "/rebuild-index",
    response_model=IndexStatus,
    summary="Пересобрать индекс Locust",
    description="Заново читает dashboard.json и архив locust/history, сохраняет последние прогоны "
    "по времени старта в `locust_history_index.json` в пределах `APP_LOCUST_MAX_INDEXED_RUNS`. HTML и архив не изменяются. "
    "Используйте после ручного восстановления файлов. При обычной загрузке индекс обновляется автоматически.",
)
def rebuild_index(service: LocustStorage = Storage):
    return service.rebuild_index()


@router.post(
    "/upload",
    response_model=UploadResult,
    summary="Загрузить HTML-отчёт Locust",
    description=(
        "Передайте один файл `.html` в поле `file` формы `multipart/form-data`. "
        "Подходит автономный экспорт Locust с JSON в `window.templateArgs` и строкой `Aggregated`. "
        "Сервис сохраняет HTML, извлекает показатели, обновляет индекс и возвращает UUID. "
        "Каждая повторная загрузка создаёт отдельную запись.\n\n"
        "В Swagger нажмите **Try it out**, выберите файл и нажмите **Execute**. "
        "Пример для локального Docker Compose\n\n"
        "```bash\ncurl -fsS -F 'file=@report.html' http://localhost:8080/api/locust/reports/upload\n```"
    ),
    responses={
        400: error_response(
            "Неверное расширение, повреждённый или неподдерживаемый отчёт.",
            "Некорректный или неподдерживаемый HTML-отчёт Locust",
        ),
        413: error_response(
            "Превышен APP_MAX_UPLOAD_SIZE_MB. У nginx есть отдельный лимит тела запроса.",
            "Превышен лимит размера отчёта",
        ),
    },
)
def upload_report(
    file: UploadFile = File(..., description="Файл из locust --html report.html"),
    service: LocustStorage = Storage,
):
    report = service.upload(file)
    return UploadResult(id=report.id, message="Отчёт Locust загружен", report=report)


@router.get(
    "/{report_id}/dashboard",
    response_model=Dashboard,
    responses=NOT_FOUND,
    summary="Получить показатели одного прогона",
    description="Итоги, статистика по операциям, ошибки запросов и исключения. "
    "Доступно, пока хранится HTML. Общие показатели находятся в `GET /api/locust/reports/dashboard`.",
)
def dashboard(report_id: ReportId, service: LocustStorage = Storage):
    return Dashboard.model_validate_json((service.directory(report_id) / "dashboard.json").read_bytes())


@router.get(
    "/{report_id}/view",
    response_class=HTMLResponse,
    responses=NOT_FOUND,
    summary="Открыть отчёт в браузере",
    description="Возвращает HTML для изолированного просмотра со встроенной заменой localStorage. "
    "Для получения исходных байтов используйте `/download`.",
)
def view_report(report_id: ReportId, service: LocustStorage = Storage):
    html = (service.directory(report_id) / "report.html").read_bytes()
    html = re.sub(rb"<head\b[^>]*>", lambda match: match[0] + SHIM, html, count=1, flags=re.I)
    return HTMLResponse(html, headers=SANDBOX)


@router.get(
    "/{report_id}/download",
    response_class=FileResponse,
    summary="Скачать оригинальный HTML",
    description="Возвращает файл без изменений под исходным именем.",
    responses={
        **NOT_FOUND,
        200: {
            "description": "Исходный файл Locust",
            "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}},
            "headers": {"Content-Disposition": {"schema": {"type": "string"}, "description": "Имя вложения"}},
        },
    },
)
def download_report(report_id: ReportId, service: LocustStorage = Storage):
    folder = service.directory(report_id)
    summary = Summary.model_validate_json((folder / "summary.json").read_bytes())
    return FileResponse(
        folder / "report.html", filename=summary.name, media_type="application/octet-stream", headers=SANDBOX
    )


@router.delete(
    "/{report_id}",
    response_model=MessageResponse,
    summary="Удалить HTML и показатели прогона",
    description="Удаляет доступный HTML вместе с метриками из истории Locust. "
    "При автоматической ротации удаляется только HTML. Данные Allure не затрагиваются.",
    responses={
        **NOT_FOUND,
        200: {
            "content": {
                "application/json": {
                    "example": {"message": "Отчёт Locust удалён"},
                }
            }
        },
    },
)
def delete_report(report_id: ReportId, service: LocustStorage = Storage):
    service.delete(report_id)
    return {"message": "Отчёт Locust удалён"}
