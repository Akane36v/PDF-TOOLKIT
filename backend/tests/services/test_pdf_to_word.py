from docx import Document

from app.schemas.tools import ToolOptions
from app.services.pdf_to_word import pdf_to_word


def test_word_has_editable_text_from_all_pages(make_pdf, job_context) -> None:
    source = make_pdf("word-source.pdf", ["First paragraph", "Second paragraph"])
    progress = []
    path = pdf_to_word(job_context(source, report=progress.append), ToolOptions())

    assert path.suffix == ".docx"
    assert progress == [10, 95]
    text = [
        paragraph.text.strip()
        for paragraph in Document(path).paragraphs
        if paragraph.text.strip()
    ]
    assert text == ["First paragraph", "Second paragraph"]
