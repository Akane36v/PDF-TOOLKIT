import os
import shutil
from pathlib import Path

import pikepdf

from app.core.errors import ToolkitError
from app.core.jobs import JobContext
from app.core.processes import find_ghostscript, run_local_process
from app.core.validation import open_pdf
from app.schemas.tools import CompressionLevel, CompressOptions

PRESETS = {
    CompressionLevel.LOW: "/prepress",
    CompressionLevel.RECOMMENDED: "/ebook",
    CompressionLevel.EXTREME: "/screen",
}


def compress_pdf(context: JobContext, options: CompressOptions) -> Path:
    source = context.files[0]
    with open_pdf(source) as document:
        page_count = len(document.pages)

    executable = find_ghostscript(context.settings.ghostscript)
    if executable is None:
        raise ToolkitError(
            "engine_unavailable",
            "Instala Ghostscript o configura su ruta para comprimir PDFs.",
            503,
        )

    raw = context.directory / "ghostscript.pdf"
    optimized = context.directory / "optimized.pdf"
    destination = context.directory / "pdf-comprimido.pdf"
    env = os.environ.copy()
    env.pop("GS_OPTIONS", None)
    context.report(10)
    try:
        run_local_process(
            executable,
            [
                "-dSAFER",
                "-dBATCH",
                "-dNOPAUSE",
                "-dQUIET",
                "-dPDFSTOPONERROR",
                "-sDEVICE=pdfwrite",
                f"-dPDFSETTINGS={PRESETS[options.level]}",
                "-dAutoRotatePages=/None",
                f"-sOutputFile={raw.name}",
                "-f",
                source.name,
            ],
            directory=context.directory,
            timeout=context.settings.ghostscript_timeout_seconds,
            name="Ghostscript",
            env=env,
        )
        if not raw.is_file():
            raise ToolkitError("invalid_engine_result", "Ghostscript no generó un PDF.")
        context.report(75)
        with open_pdf(raw) as document:
            if len(document.pages) != page_count:
                raise ToolkitError(
                    "invalid_engine_result",
                    "La compresión cambió el número de páginas del PDF.",
                )
            document.remove_unreferenced_resources()
            document.save(
                optimized,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
                recompress_flate=True,
            )
        smallest = min((source, optimized, raw), key=lambda path: path.stat().st_size)
        if smallest == source:
            shutil.copyfile(source, destination)
        else:
            smallest.rename(destination)
        context.report(95)
        return destination
    finally:
        raw.unlink(missing_ok=True)
        optimized.unlink(missing_ok=True)
