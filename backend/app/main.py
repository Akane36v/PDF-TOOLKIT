import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse

from app.config import Settings
from app.core.cleanup import clean_periodically
from app.core.errors import ToolkitError
from app.core.jobs import JobManager
from app.core.logging import configure_logging
from app.core.storage import JobStorage
from app.routers import (
    compress_pdf,
    crop_pdf,
    delete_pages,
    excel_to_pdf,
    jobs,
    jpg_to_pdf,
    merge_pdf,
    ocr_pdf,
    pdf_to_excel,
    pdf_to_jpg,
    pdf_to_markdown,
    pdf_to_powerpoint,
    pdf_to_word,
    powerpoint_to_pdf,
    split_pdf,
    word_to_pdf,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        storage = JobStorage(config.temp_dir)
        with storage.own_root():
            manager = JobManager(config, storage)
            application.state.jobs = manager
            stop = asyncio.Event()
            await asyncio.to_thread(manager.cleanup)
            cleanup = asyncio.create_task(clean_periodically(manager, stop))
            try:
                yield
            finally:
                stop.set()
                try:
                    await cleanup
                finally:
                    await asyncio.to_thread(manager.close)

    # The stock interactive docs load assets from a CDN. Keep the schema available locally.
    application = FastAPI(
        title="PDF Toolkit",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    @application.exception_handler(ToolkitError)
    async def toolkit_error(_request: Request, error: ToolkitError) -> JSONResponse:
        return JSONResponse(
            {"detail": {"code": error.code, "message": error.message}},
            status_code=error.status_code,
            headers={"Cache-Control": "no-store"},
        )

    api = APIRouter(prefix="/api")

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in (
        jobs,
        merge_pdf,
        split_pdf,
        compress_pdf,
        pdf_to_word,
        pdf_to_powerpoint,
        pdf_to_excel,
        pdf_to_jpg,
        pdf_to_markdown,
        word_to_pdf,
        powerpoint_to_pdf,
        excel_to_pdf,
        jpg_to_pdf,
        ocr_pdf,
        crop_pdf,
        delete_pages,
    ):
        api.include_router(module.router)
    application.include_router(api)

    @application.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> Response:
        if path == "api" or path.startswith("api/"):
            return JSONResponse({"detail": "Ruta de API inexistente."}, status_code=404)
        dist = config.frontend_dist.resolve()
        try:
            requested = (dist / path).resolve()
        except (OSError, ValueError):
            return JSONResponse({"detail": "Ruta inexistente."}, status_code=404)
        if not requested.is_relative_to(dist):
            return JSONResponse({"detail": "Ruta inexistente."}, status_code=404)
        if requested.is_file():
            return FileResponse(requested)
        index = dist / "index.html"
        if not requested.suffix and index.is_file():
            return FileResponse(index)
        return JSONResponse({"detail": "Recurso no disponible."}, status_code=404)

    return application


app = create_app()
