import re
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from ...dependencies import get_locust_storage
from ...schemas.locust import Dashboard, HistoryRun, Summary, UploadResult
from ...schemas.report import MessageResponse
from ...services.locust import LocustStorage
from ...storage_shim import SHIM

router = APIRouter(prefix="/api/locust/reports", tags=["locust"])
Storage = Depends(get_locust_storage)
SANDBOX = {
    "Content-Security-Policy": "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; "
                               "style-src 'unsafe-inline'; img-src data: blob:; font-src data:; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


@router.get("", response_model=list[Summary])
def list_reports(service: LocustStorage = Storage):
    return service.list_reports()


@router.get("/history", response_model=list[HistoryRun], summary="История всех прогонов Locust")
def history(service: LocustStorage = Storage):
    return service.history()


@router.post("/upload", response_model=UploadResult)
def upload_report(file: UploadFile = File(...), service: LocustStorage = Storage):
    report = service.upload(file)
    return UploadResult(id=report.id, message="Отчёт Locust загружен", report=report)


@router.get("/{report_id}/dashboard", response_model=Dashboard)
def dashboard(report_id: UUID, service: LocustStorage = Storage):
    return Dashboard.model_validate_json((service.directory(report_id) / "dashboard.json").read_bytes())


@router.get("/{report_id}/view", response_class=HTMLResponse)
def view_report(report_id: UUID, service: LocustStorage = Storage):
    html = (service.directory(report_id) / "report.html").read_bytes()
    html = re.sub(rb"<head\b[^>]*>", lambda match: match[0] + SHIM, html, count=1, flags=re.I)
    return HTMLResponse(html, headers=SANDBOX)


@router.get("/{report_id}/download", response_class=FileResponse)
def download_report(report_id: UUID, service: LocustStorage = Storage):
    folder = service.directory(report_id)
    summary = Summary.model_validate_json((folder / "summary.json").read_bytes())
    return FileResponse(folder / "report.html", filename=summary.name, media_type="application/octet-stream",
                        headers=SANDBOX)


@router.delete("/{report_id}", response_model=MessageResponse)
def delete_report(report_id: UUID, service: LocustStorage = Storage):
    service.delete(report_id)
    return {"message": "Отчёт Locust удалён"}
