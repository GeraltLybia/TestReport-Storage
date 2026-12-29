from functools import lru_cache

from .config import get_jira_settings, get_settings
from .services.reporting import (
    HistoryAnalyticsService,
    HistoryIndexService,
    HistoryService,
    ReportStorageService,
    StorageContext,
)


@lru_cache(maxsize=1)
def get_storage_context() -> StorageContext:
    settings = get_settings()
    return StorageContext(
        reports_folder=settings.reports_folder,
        history_file=settings.history_file,
        history_archive_folder=settings.history_archive_folder,
        history_index_file=settings.history_index_file,
        max_reports=settings.max_reports,
        max_history_file_size_bytes=settings.max_history_file_size_bytes,
        max_upload_size_bytes=settings.max_upload_size_bytes,
        max_indexed_runs=settings.max_indexed_runs,
        locust_max_reports=settings.locust_max_reports,
        locust_max_indexed_runs=settings.locust_max_indexed_runs,
    )


@lru_cache(maxsize=1)
def get_report_storage_service() -> ReportStorageService:
    return ReportStorageService(get_storage_context())


@lru_cache(maxsize=1)
def get_history_index_service() -> HistoryIndexService:
    return HistoryIndexService(get_storage_context())


@lru_cache(maxsize=1)
def get_history_service() -> HistoryService:
    index_service = get_history_index_service()
    analytics_service = HistoryAnalyticsService(index_service)
    return HistoryService(
        context=get_storage_context(),
        index_service=index_service,
        analytics_service=analytics_service,
    )


@lru_cache(maxsize=1)
def get_coverage_service():
    from .services.coverage.service import CoverageService

    return CoverageService(get_storage_context())


@lru_cache(maxsize=1)
def get_jira_service():
    from .services.jira.service import JiraService

    return JiraService(get_storage_context(), get_jira_settings())


@lru_cache(maxsize=1)
def get_locust_storage():
    from .services.locust import LocustStorage

    return LocustStorage(get_storage_context())
