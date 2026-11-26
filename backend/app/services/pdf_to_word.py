from pathlib import Path

from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import ToolOptions


def pdf_to_word(context: JobContext, options: ToolOptions) -> Path:
    from pdf2docx import Converter
    from pdf2docx.converter import ConversionException

    source = context.files[0]
    with open_pdf(source):
        pass
    destination = context.directory / "pdf-a-word.docx"
    context.report(10)
    try:
        converter = Converter(str(source))
        try:
            converter.convert(
                str(destination), multi_processing=False, ignore_page_error=False
            )
        finally:
            converter.close()
    except (ConversionException, RuntimeError, ValueError, OSError) as exc:
        destination.unlink(missing_ok=True)
        raise ToolkitError(
            "word_conversion_failed", "No se pudo convertir el PDF a Word."
        ) from exc
    if not destination.is_file():
        raise ToolkitError(
            "word_conversion_failed", "No se pudo generar el documento de Word."
        )
    context.report(95)
    return destination
