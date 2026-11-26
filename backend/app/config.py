from pathlib import Path
from tempfile import gettempdir

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PDF_TOOLKIT_", env_file=PROJECT_ROOT / ".env", extra="ignore"
    )

    temp_dir: Path = Path(gettempdir()) / "pdf-toolkit"
    frontend_dist: Path = PROJECT_ROOT / "frontend" / "dist"
    max_upload_bytes: int = Field(default=100_000_000, gt=0)
    max_files: int = Field(default=50, ge=2, le=1000)
    max_workers: int = Field(default=2, ge=1)
    max_active_jobs: int = Field(default=16, ge=1)
    ttl_seconds: int = Field(default=3600, ge=1)
    cleanup_interval_seconds: int = Field(default=30, ge=1)
    ghostscript: Path | None = None
    ghostscript_timeout_seconds: float = Field(default=180, gt=0)
    libreoffice: Path | None = None
    libreoffice_timeout_seconds: float = Field(default=180, gt=0)
    tesseract: Path | None = None
    tesseract_timeout_seconds: float = Field(default=120, gt=0)
    ocr_timeout_seconds: float = Field(default=900, gt=0)

    @field_validator(
        "temp_dir", "frontend_dist", "ghostscript", "libreoffice", "tesseract"
    )
    @classmethod
    def resolve_project_path(cls, value: Path | None) -> Path | None:
        return (
            (PROJECT_ROOT / value.expanduser()).resolve() if value is not None else None
        )
