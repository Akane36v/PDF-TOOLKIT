from pathlib import Path

import pikepdf

from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import DeletePagesOptions


def delete_pages(context: JobContext, options: DeletePagesOptions) -> Path:
    output = context.directory / "pdf-sin-paginas-seleccionadas.pdf"
    with open_pdf(context.files[0]) as source, pikepdf.Pdf.new() as result:
        total = len(source.pages)
        removed = set(options.pages)
        if any(page < 1 or page > total for page in removed):
            raise ToolkitError("page_out_of_bounds", f"El PDF tiene {total} páginas.")
        if len(removed) != len(options.pages):
            raise ToolkitError(
                "duplicate_pages", "Selecciona cada página una sola vez."
            )
        if len(removed) == total:
            raise ToolkitError(
                "all_pages_selected", "Conserva al menos una página del PDF."
            )

        retained = [index for index in range(total) if index + 1 not in removed]
        result.add_pages_from(source, pages=retained)
        context.report(90)
        result.save(output, min_version=source.pdf_version)
    return output
