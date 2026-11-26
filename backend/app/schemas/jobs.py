from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class JobStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"


class JobCreated(BaseModel):
    job_id: UUID
    status: JobStatus = JobStatus.PENDING


class JobError(BaseModel):
    code: str
    message: str


class ResultInfo(BaseModel):
    filename: str
    media_type: str
    input_size_bytes: int
    output_size_bytes: int


class JobSnapshot(BaseModel):
    job_id: UUID
    tool: str
    status: JobStatus
    progress: int = Field(ge=0, le=100)
    error: JobError | None = None
    result: ResultInfo | None = None
