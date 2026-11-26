from collections.abc import AsyncGenerator, Callable
from functools import partial
from pathlib import Path
from typing import TypeVar

from fastapi import APIRouter, Request
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.core.errors import ToolkitError
from app.core.jobs import JobContext, JobManager
from app.core.validation import UploadKind, save_uploads
from app.schemas.jobs import JobCreated
from app.schemas.tools import ToolOptions

Options = TypeVar("Options", bound=ToolOptions)
MAX_OPTIONS_BYTES = 64 * 1024


def get_jobs(request: Request) -> JobManager:
    manager: JobManager = request.app.state.jobs
    return manager


async def limited_body(request: Request, limit: int) -> AsyncGenerator[bytes, None]:
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise ToolkitError(
                "upload_too_large", "Se excedió el límite de carga.", 413
            )
        yield chunk


def tool_router(
    slug: str,
    options_type: type[Options],
    process: Callable[[JobContext, Options], Path],
    *,
    min_files: int = 1,
    max_files: int | None = 1,
    isolated: bool = False,
    kind: UploadKind = UploadKind.PDF,
) -> APIRouter:
    router = APIRouter(prefix=f"/{slug}", tags=[slug])

    @router.post(
        "",
        status_code=202,
        response_model=JobCreated,
        operation_id=f"start_{slug.replace('-', '_')}",
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "required": ["files"],
                            "properties": {
                                "files": {
                                    "type": "array",
                                    "minItems": min_files,
                                    "items": {"type": "string", "format": "binary"},
                                },
                                "options": {
                                    "type": "string",
                                    "description": "Opciones en JSON.",
                                },
                            },
                        }
                    }
                },
            }
        },
    )
    async def start(request: Request) -> JobCreated:
        manager = get_jobs(request)
        settings = manager.settings
        media_type = (
            request.headers.get("content-type", "").partition(";")[0].strip().lower()
        )
        if media_type != "multipart/form-data":
            raise ToolkitError(
                "invalid_upload", "Envía los archivos como multipart/form-data.", 415
            )

        # The extra budget covers form boundaries, filenames and the options field.
        request_limit = (
            settings.max_upload_bytes + MAX_OPTIONS_BYTES + settings.max_files * 8192
        )
        length = request.headers.get("content-length")
        if length is not None:
            try:
                content_length = int(length)
            except ValueError as exc:
                raise ToolkitError(
                    "invalid_upload", "La longitud de la carga es inválida.", 400
                ) from exc
            if content_length > request_limit:
                raise ToolkitError(
                    "upload_too_large", "Se excedió el límite de carga.", 413
                )

        parser = MultiPartParser(
            request.headers,
            limited_body(request, request_limit),
            max_files=settings.max_files,
            max_fields=1,
            max_part_size=MAX_OPTIONS_BYTES,
        )
        try:
            form = await parser.parse()
        except MultiPartException as exc:
            raise ToolkitError(
                "invalid_upload", "La carga está incompleta o es inválida.", 400
            ) from exc

        try:
            uploads = []
            raw_options = "{}"
            for key, value in form.multi_items():
                if key == "files" and isinstance(value, UploadFile):
                    uploads.append(value)
                elif key == "options" and isinstance(value, str):
                    raw_options = value
                else:
                    raise ToolkitError(
                        "invalid_upload", "Usa los campos files y options.", 400
                    )
            if len(uploads) < min_files or (
                max_files is not None and len(uploads) > max_files
            ):
                message = (
                    f"Selecciona un solo archivo de tipo {kind}."
                    if max_files == 1
                    else f"Selecciona al menos {min_files} archivos de tipo {kind}."
                )
                raise ToolkitError("invalid_file_count", message)
            try:
                options = options_type.model_validate_json(raw_options)
            except ValidationError as exc:
                field = ".".join(str(part) for part in exc.errors()[0]["loc"])
                message = "Revisa las opciones enviadas."
                if field:
                    message = f"Revisa la opción {field}."
                raise ToolkitError("invalid_options", message) from exc

            job_id, directory = manager.storage.create()
            accepted = False
            try:
                files = await run_in_threadpool(
                    save_uploads, uploads, directory, settings.max_upload_bytes, kind
                )
                manager.submit(
                    job_id,
                    slug,
                    directory,
                    files,
                    partial(process, options=options),
                    isolated=isolated,
                )
                accepted = True
            finally:
                if not accepted:
                    await run_in_threadpool(manager.storage.delete, job_id)
            return JobCreated(job_id=job_id)
        finally:
            await form.close()

    return router
