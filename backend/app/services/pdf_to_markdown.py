from pathlib import Path

from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import ToolOptions


def pdf_to_markdown(context: JobContext, options: ToolOptions) -> Path:
    import pymupdf4llm

    source = context.files[0]
    with open_pdf(source):
        pass
    context.report(10)
    try:
        markdown = pymupdf4llm.to_markdown(
            str(source), ignore_images=True, show_progress=False
        )
    except (RuntimeError, ValueError, OSError) as exc:
        raise ToolkitError(
            "markdown_conversion_failed", "No se pudo extraer el Markdown del PDF."
        ) from exc
    if not markdown.strip():
        raise ToolkitError(
            "no_text",
            "El PDF no contiene texto extraíble. Si es un escaneo, necesita OCR.",
        )
    destination = context.directory / "pdf-a-markdown.md"
    destination.write_text(markdown.rstrip() + "\n", encoding="utf-8", newline="\n")
    context.report(95)
    return destination
