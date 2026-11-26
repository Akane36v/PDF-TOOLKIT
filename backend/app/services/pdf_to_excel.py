from pathlib import Path

import pdfplumber
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from pdfminer.pdfparser import PDFSyntaxError

from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import ToolOptions


def pdf_to_excel(context: JobContext, options: ToolOptions) -> Path:
    source = context.files[0]
    with open_pdf(source):
        pass

    workbook = Workbook()
    workbook.remove(workbook.worksheets[0])
    destination = context.directory / "pdf-a-excel.xlsx"
    try:
        with pdfplumber.open(source) as document:
            total = len(document.pages)
            for page in document.pages:
                for index, rows in enumerate(page.extract_tables(), start=1):
                    if not any(
                        value and value.strip() for row in rows for value in row
                    ):
                        continue
                    sheet = workbook.create_sheet(
                        f"Pág {page.page_number} - Tabla {index}"
                    )
                    for row_number, row in enumerate(rows, start=1):
                        for column_number, value in enumerate(row, start=1):
                            if value is not None:
                                cell = sheet.cell(
                                    row_number,
                                    column_number,
                                    ILLEGAL_CHARACTERS_RE.sub("", value),
                                )
                                # PDF cell text is data, including text that starts with '='.
                                cell.data_type = "s"
                page.close()
                context.report(page.page_number * 90 // total)

        if not workbook.worksheets:
            raise ToolkitError(
                "no_tables", "No se detectaron tablas con texto en el PDF."
            )
        workbook.save(destination)
        context.report(95)
        return destination
    except (PDFSyntaxError, ValueError, OSError) as exc:
        destination.unlink(missing_ok=True)
        raise ToolkitError(
            "excel_conversion_failed", "No se pudieron extraer las tablas del PDF."
        ) from exc
    finally:
        workbook.close()
