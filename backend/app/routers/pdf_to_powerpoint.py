from app.routers.uploads import tool_router
from app.schemas.tools import PdfToPowerPointOptions
from app.services.pdf_to_powerpoint import pdf_to_powerpoint

router = tool_router(
    "pdf-to-powerpoint", PdfToPowerPointOptions, pdf_to_powerpoint, isolated=True
)
