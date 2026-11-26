import re

import pytest

from app.core.errors import ToolkitError
from app.schemas.tools import ToolOptions
from app.services.pdf_to_markdown import pdf_to_markdown


def test_markdown_preserves_document_structure_and_utf8(
    structured_pdf, job_context
) -> None:
    result = pdf_to_markdown(job_context(structured_pdf), ToolOptions())
    content = result.read_text(encoding="utf-8")
    assert re.search(r"(?m)^#{1,6}\s+.*Resumen", content)
    assert re.search(r"(?m)^\s*[-*+]\s+Primera tarea", content)
    assert "[Consulta](https://example.com/reference)" in content
    assert re.search(r"(?m)^\|.*Clave.*\|.*Valor.*\|", content)
    assert "México" in content


def test_markdown_reports_missing_text(make_pdf, job_context) -> None:
    source = make_pdf("blank.pdf", [""])
    with pytest.raises(ToolkitError) as error:
        pdf_to_markdown(job_context(source), ToolOptions())
    assert error.value.code == "no_text"
