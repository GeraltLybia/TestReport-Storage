from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StorageContext:
    reports_folder: Path
    history_file: Path
    history_archive_folder: Path
    history_index_file: Path
    max_reports: int
    max_history_file_size_bytes: int
    max_upload_size_bytes: int
    max_indexed_runs: int
    locust_max_reports: int = 10
    locust_max_indexed_runs: int = 1000

    def ensure_directories(self) -> None:
        self.reports_folder.mkdir(parents=True, exist_ok=True)
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self.history_archive_folder.mkdir(parents=True, exist_ok=True)