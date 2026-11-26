from app.routers.uploads import tool_router
from app.schemas.tools import CompressOptions
from app.services.compress_pdf import compress_pdf

router = tool_router("compress-pdf", CompressOptions, compress_pdf)
