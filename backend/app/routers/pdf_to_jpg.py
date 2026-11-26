from app.routers.uploads import tool_router
from app.schemas.tools import PdfToJpgOptions
from app.services.pdf_to_jpg import pdf_to_jpg

router = tool_router("pdf-to-jpg", PdfToJpgOptions, pdf_to_jpg, isolated=True)
