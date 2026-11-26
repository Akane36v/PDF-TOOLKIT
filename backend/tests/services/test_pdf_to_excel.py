import pytest
from openpyxl import load_workbook

from app.core.errors import ToolkitError
from app.schemas.tools import ToolOptions
from app.services.pdf_to_excel import pdf_to_excel


def test_excel_creates_one_sheet_per_table_and_preserves_cell_text(
    structured_pdf, job_context
) -> None:
    output = pdf_to_excel(job_context(structured_pdf), ToolOptions())
    book = load_workbook(output)
    try:
        assert book.sheetnames == ["Pág 1 - Tabla 1", "Pág 1 - Tabla 2"]
        first, second = book.worksheets
        assert list(first.values) == [("Clave", "Valor"), ("0017", "=1+1")]
        assert first["B2"].data_type == "s"
        assert list(second.values) == [("Ciudad", "País"), ("Monterrey", "México")]
    finally:
        book.close()


def test_excel_reports_when_pdf_has_no_tables(make_pdf, job_context) -> None:
    source = make_pdf("plain.pdf", ["There are no tables on this page."])
    with pytest.raises(ToolkitError) as error:
        pdf_to_excel(job_context(source), ToolOptions())
    assert error.value.code == "no_tables"
