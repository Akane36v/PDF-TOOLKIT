from app.core.validation import UploadKind
from app.routers.uploads import tool_router
from app.schemas.tools import ToolOptions
from app.services.powerpoint_to_pdf import powerpoint_to_pdf

router = tool_router(
    "powerpoint-to-pdf", ToolOptions, powerpoint_to_pdf, kind=UploadKind.POWERPOINT
)
