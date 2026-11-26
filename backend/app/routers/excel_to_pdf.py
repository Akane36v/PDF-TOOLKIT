from app.core.validation import UploadKind
from app.routers.uploads import tool_router
from app.schemas.tools import ExcelToPdfOptions
from app.services.excel_to_pdf import excel_to_pdf

router = tool_router(
    "excel-to-pdf", ExcelToPdfOptions, excel_to_pdf, kind=UploadKind.EXCEL
)
