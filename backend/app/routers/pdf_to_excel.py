from app.routers.uploads import tool_router
from app.schemas.tools import ToolOptions
from app.services.pdf_to_excel import pdf_to_excel

router = tool_router("pdf-to-excel", ToolOptions, pdf_to_excel)
