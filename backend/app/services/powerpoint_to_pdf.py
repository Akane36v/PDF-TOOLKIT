from pathlib import Path

from app.core.libreoffice import office_workspace
from app.core.workers import JobContext
from app.schemas.tools import ToolOptions


def powerpoint_to_pdf(context: JobContext, options: ToolOptions) -> Path:
    context.report(10)
    with office_workspace(context) as office:
        output = office.to_pdf(
            context.files[0],
            "impress_pdf_Export",
            context.directory / "powerpoint-a-pdf.pdf",
        )
    context.report(95)
    return output
