import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.errors import ToolkitError
from app.core.processes import find_ghostscript, find_tesseract, run_local_process
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import OcrOptions


def ocr_pdf(context: JobContext, options: OcrOptions) -> Path:
    source = context.files[0]
    with open_pdf(source) as original:
        page_count = len(original.pages)
    settings = context.settings
    tesseract = find_tesseract(settings.tesseract)
    if tesseract is None:
        raise ToolkitError(
            "engine_unavailable",
            "Instala Tesseract o configura su ruta para ejecutar OCR.",
            503,
        )

    env = os.environ.copy()
    tool_paths = [str(tesseract.parent)]
    if ghostscript := find_ghostscript(settings.ghostscript):
        tool_paths.append(str(ghostscript.parent))
    env["PATH"] = os.pathsep.join([*tool_paths, env.get("PATH", "")])
    tessdata = tesseract.parent / "tessdata"
    if tessdata.is_dir():
        env.setdefault("TESSDATA_PREFIX", str(tessdata))

    requested = list(dict.fromkeys(options.languages.split("+")))
    available = run_local_process(
        tesseract,
        ["--list-langs"],
        directory=context.directory,
        timeout=min(20, settings.tesseract_timeout_seconds),
        name="Tesseract",
        env=env,
        capture_output=True,
    )
    missing = [
        language
        for language in requested
        if language not in {line.strip() for line in available.splitlines()}
    ]
    if missing:
        raise ToolkitError(
            "ocr_language_missing",
            f"Instala los idiomas de Tesseract: {', '.join(missing)}.",
        )

    output = context.directory / "pdf-con-ocr.pdf"
    context.report(15)
    with TemporaryDirectory(dir=context.directory, prefix="ocr-") as work:
        env.update(TMP=work, TEMP=work, TMPDIR=work)
        converted = Path(work) / "ocr-output.pdf"
        # Use the venv executable itself so Python can load the locally installed OCRmyPDF.
        run_local_process(
            Path(sys.executable),
            [
                "-m",
                "ocrmypdf",
                "--mode",
                "skip",
                "--jobs",
                "1",
                "--output-type",
                "pdf",
                "--optimize",
                "0",
                "--tesseract-timeout",
                str(settings.tesseract_timeout_seconds),
                "-l",
                "+".join(requested),
                str(source),
                str(converted),
            ],
            directory=context.directory,
            timeout=settings.ocr_timeout_seconds,
            name="OCRmyPDF",
            env=env,
        )
        if not converted.is_file():
            raise ToolkitError(
                "invalid_engine_result", "OCRmyPDF no generó un PDF válido."
            )
        with open_pdf(converted) as result:
            if len(result.pages) != page_count:
                raise ToolkitError(
                    "invalid_engine_result",
                    "El OCR cambió el número de páginas del PDF.",
                )
        converted.replace(output)
    context.report(95)
    return output
