import logging
import mimetypes
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from uuid import UUID

import pikepdf

from app.config import Settings
from app.core.errors import ToolkitError
from app.core.storage import JobStorage
from app.core.workers import IsolatedWorkers, JobContext
from app.schemas.jobs import JobError, JobSnapshot, JobStatus, ResultInfo

logger = logging.getLogger("pdf_toolkit.jobs")
RESULT_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".zip": "application/zip",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".md": "text/markdown; charset=utf-8",
}


@dataclass
class JobRecord:
    snapshot: JobSnapshot
    expires_at: float | None = None
    downloads: int = 0


@dataclass(frozen=True)
class Download:
    path: Path
    info: ResultInfo


class JobManager:
    def __init__(self, settings: Settings, storage: JobStorage) -> None:
        self.settings = settings
        self.storage = storage
        self._jobs: dict[UUID, JobRecord] = {}
        self._lock = Lock()
        self._pool = ThreadPoolExecutor(
            max_workers=settings.max_workers, thread_name_prefix="pdf-toolkit"
        )
        self._isolated = IsolatedWorkers(settings.max_workers)

    def submit(
        self,
        job_id: UUID,
        tool: str,
        directory: Path,
        files: tuple[Path, ...],
        process: Callable[[JobContext], Path],
        *,
        isolated: bool = False,
    ) -> None:
        with self._lock:
            active = sum(record.expires_at is None for record in self._jobs.values())
            if active >= self.settings.max_active_jobs:
                raise ToolkitError(
                    "queue_full",
                    "Hay demasiados trabajos activos. Intenta de nuevo.",
                    503,
                )
            snapshot = JobSnapshot(
                job_id=job_id, tool=tool, status=JobStatus.PENDING, progress=0
            )
            self._jobs[job_id] = JobRecord(snapshot)
            try:
                self._pool.submit(
                    self._run, job_id, directory, files, process, isolated
                )
            except RuntimeError:
                del self._jobs[job_id]
                raise
            self._log(snapshot)

    def _run(
        self,
        job_id: UUID,
        directory: Path,
        files: tuple[Path, ...],
        process: Callable[[JobContext], Path],
        isolated: bool,
    ) -> None:
        with self._lock:
            record = self._jobs[job_id]
            record.snapshot = record.snapshot.model_copy(
                update={"status": JobStatus.PROCESSING, "progress": 1}
            )
            self._log(record.snapshot)

        def report(progress: int) -> None:
            with self._lock:
                if record.snapshot.status is JobStatus.PROCESSING:
                    value = max(record.snapshot.progress, min(99, progress))
                    record.snapshot = record.snapshot.model_copy(
                        update={"progress": value}
                    )

        result = None
        error = None
        try:
            input_size = sum(path.stat().st_size for path in files)
            context = JobContext(directory, files, self.settings, report)
            output = (
                self._isolated.run(process, context) if isolated else process(context)
            )
            if (
                output.is_symlink()
                or output.resolve().parent != directory
                or not output.is_file()
            ):
                raise RuntimeError(
                    "Tool returned a result outside its job directory or no file."
                )
            media_type = RESULT_MEDIA_TYPES.get(output.suffix.lower())
            result = ResultInfo(
                filename=output.name,
                media_type=media_type
                or mimetypes.guess_type(output.name)[0]
                or "application/octet-stream",
                input_size_bytes=input_size,
                output_size_bytes=output.stat().st_size,
            )
        except ToolkitError as exc:
            error = JobError(code=exc.code, message=exc.message)
        except pikepdf.PdfError:
            error = JobError(
                code="invalid_pdf", message="El PDF está dañado o no se puede leer."
            )
        except Exception as exc:
            logger.error(
                "unexpected_job_failure",
                extra={"job_id": job_id, "exception_type": type(exc).__name__},
            )
            error = JobError(
                code="internal_error",
                message="Ocurrió un error al procesar el archivo.",
            )

        with self._lock:
            record.snapshot = record.snapshot.model_copy(
                update={
                    "status": JobStatus.DONE if result else JobStatus.ERROR,
                    "progress": 100 if result else record.snapshot.progress,
                    "result": result,
                    "error": error,
                }
            )
            record.expires_at = time.monotonic() + self.settings.ttl_seconds
            self._log(record.snapshot)

    def _lookup(self, job_id: UUID) -> JobRecord:
        record = self._jobs.get(job_id)
        if record is None or (
            record.expires_at is not None and record.expires_at <= time.monotonic()
        ):
            raise ToolkitError(
                "job_not_found", "El trabajo no existe o ya caducó.", 404
            )
        return record

    def get(self, job_id: UUID) -> JobSnapshot:
        with self._lock:
            return self._lookup(job_id).snapshot

    @contextmanager
    def download(self, job_id: UUID) -> Iterator[Download]:
        with self._lock:
            record = self._lookup(job_id)
            info = record.snapshot.result
            if info is None:
                raise ToolkitError(
                    "result_not_ready", "El resultado no está disponible.", 409
                )
            path = self.storage.root / str(job_id) / info.filename
            if (
                path.is_symlink()
                or path.resolve().parent != path.parent
                or not path.is_file()
            ):
                raise ToolkitError(
                    "result_missing", "El archivo de resultado ya no existe.", 404
                )
            record.downloads += 1
        try:
            yield Download(path, info)
        finally:
            with self._lock:
                record.downloads -= 1

    def cleanup(self) -> None:
        now = time.monotonic()
        with self._lock:
            expired = [
                job_id
                for job_id, record in self._jobs.items()
                if record.expires_at is not None
                and record.expires_at <= now
                and not record.downloads
            ]
        for job_id in expired:
            if self.storage.delete(job_id):
                with self._lock:
                    self._jobs.pop(job_id, None)
        self.storage.prune_abandoned(self.settings.ttl_seconds)

    def close(self) -> None:
        self._pool.shutdown(wait=True)
        self._isolated.close()

    @staticmethod
    def _log(snapshot: JobSnapshot) -> None:
        logger.log(
            logging.WARNING if snapshot.error else logging.INFO,
            "job_status_changed",
            extra={
                "job_id": snapshot.job_id,
                "tool": snapshot.tool,
                "status": snapshot.status,
                "error_code": snapshot.error.code if snapshot.error else None,
            },
        )
