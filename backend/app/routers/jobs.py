from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from fastapi.responses import FileResponse

from app.core.jobs import Download, JobManager
from app.routers.uploads import get_jobs
from app.schemas.jobs import JobSnapshot

router = APIRouter(prefix="/jobs", tags=["jobs"])
Manager = Annotated[JobManager, Depends(get_jobs)]


@router.get("/{job_id}", response_model=JobSnapshot)
def job_status(job_id: UUID, response: Response, manager: Manager) -> JobSnapshot:
    response.headers["Cache-Control"] = "no-store"
    return manager.get(job_id)


def lease_result(job_id: UUID, manager: Manager) -> Iterator[Download]:
    with manager.download(job_id) as result:
        yield result


@router.get("/{job_id}/download", response_class=FileResponse)
def download_job(result: Annotated[Download, Depends(lease_result)]) -> FileResponse:
    return FileResponse(
        result.path,
        filename=result.info.filename,
        media_type=result.info.media_type,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
