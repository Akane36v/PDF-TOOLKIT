from app.core.validation import UploadKind
from app.routers.uploads import tool_router
from app.schemas.tools import ToolOptions
from app.services.word_to_pdf import word_to_pdf

router = tool_router("word-to-pdf", ToolOptions, word_to_pdf, kind=UploadKind.WORD)
