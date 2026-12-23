"""Environment-driven configuration for CloudPDF Studio."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    app_name: str = "CloudPDF Studio"
    env: str = field(default_factory=lambda: os.getenv("CLOUDPDF_ENV", "development"))
    host: str = field(default_factory=lambda: os.getenv("CLOUDPDF_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("CLOUDPDF_PORT", "5050")))
    secret_key: str = field(
        default_factory=lambda: os.getenv("CLOUDPDF_SECRET_KEY", "cloudpdf-studio-dev-secret-change-in-prod")
    )
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("CLOUDPDF_DATA_DIR", str(BASE_DIR / "data"))))
    bucket_name: str = field(default_factory=lambda: os.getenv("CLOUDPDF_BUCKET", "cloudpdf-artifacts"))
    signed_url_ttl_seconds: int = field(default_factory=lambda: int(os.getenv("CLOUDPDF_SIGNED_URL_TTL", "900")))
    worker_concurrency: int = field(default_factory=lambda: int(os.getenv("CLOUDPDF_WORKERS", "3")))
    max_job_retries: int = field(default_factory=lambda: int(os.getenv("CLOUDPDF_MAX_RETRIES", "3")))
    rate_limit_rpm: int = field(default_factory=lambda: int(os.getenv("CLOUDPDF_RATE_LIMIT_RPM", "120")))
    debug: bool = field(default_factory=lambda: os.getenv("CLOUDPDF_DEBUG", "false").lower() == "true")

    @property
    def db_path(self) -> Path:
        return self.data_dir / "cloudpdf_studio.db"

    @property
    def storage_dir(self) -> Path:
        return self.data_dir / "object_storage"

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.storage_dir / self.bucket_name).mkdir(parents=True, exist_ok=True)
