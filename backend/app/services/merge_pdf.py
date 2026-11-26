from pathlib import Path

import pikepdf

from app.core.errors import ToolkitError
from app.core.jobs import JobContext
from app.core.validation import open_pdf
from app.schemas.tools import MergeOptions


def merge_pdf(context: JobContext, options: MergeOptions) -> Path:
    file_count = len(context.files)
    if file_count < 2:
        raise ToolkitError("too_few_files", "Selecciona al menos dos PDF para unirlos.")
    rotations = options.rotations if options.rotations is not None else [0] * file_count
    if len(rotations) != file_count:
        raise ToolkitError("invalid_rotations", "Indica una rotación por cada archivo.")

    destination = context.directory / "pdf-unido.pdf"
    version = "1.3"
    with pikepdf.Pdf.new() as result:
        for index, (path, angle) in enumerate(
            zip(context.files, rotations, strict=True), start=1
        ):
            with open_pdf(path) as source:
                version = max(version, source.pdf_version)
                if angle:
                    for page in source.pages:
                        page.rotate(angle, relative=True)
                result.add_pages_from(source)
            context.report(index * 90 // file_count)
        result.save(destination, min_version=version)
    return destination
