from app.routers.uploads import tool_router
from app.schemas.tools import OcrOptions
from app.services.ocr_pdf import ocr_pdf

router = tool_router("ocr-pdf", OcrOptions, ocr_pdf)
