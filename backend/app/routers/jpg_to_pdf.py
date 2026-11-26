from app.core.validation import UploadKind
from app.routers.uploads import tool_router
from app.schemas.tools import JpgToPdfOptions
from app.services.jpg_to_pdf import jpg_to_pdf

router = tool_router(
    "jpg-to-pdf",
    JpgToPdfOptions,
    jpg_to_pdf,
    kind=UploadKind.JPEG,
    min_files=1,
    max_files=None,
)
