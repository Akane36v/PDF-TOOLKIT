import shutil
import sys
from pathlib import Path

import pytest

from app.core.errors import ToolkitError
from app.schemas.tools import OcrOptions
from app.services import ocr_pdf


def test_ocr_uses_requested_languages_and_timeouts(
    make_pdf, job_context, monkeypatch
) -> None:
    source = make_pdf("source.pdf", ["Original"])
    context = job_context(source)
    executable = Path(sys.executable)
    monkeypatch.setattr(ocr_pdf, "find_tesseract", lambda _path: executable)

    def engine(program, args, *, directory, timeout, name, env, capture_output=False):
        assert program == executable
        assert str(executable.parent) in env["PATH"]
        if name == "Tesseract":
            assert args == ["--list-langs"] and capture_output
            return "List of available languages (3):\neng\nfra\nspa\n"
        assert args[:2] == ["-m", "ocrmypdf"]
        assert args[args.index("--mode") + 1] == "skip"
        assert args[args.index("-l") + 1] == "spa+eng+fra"
        assert args[args.index("--tesseract-timeout") + 1] == str(
            context.settings.tesseract_timeout_seconds
        )
        assert timeout == context.settings.ocr_timeout_seconds
        assert env["TMPDIR"].startswith(str(context.directory))
        shutil.copyfile(args[-2], args[-1])
        return ""

    monkeypatch.setattr(ocr_pdf, "run_local_process", engine)
    result = ocr_pdf.ocr_pdf(context, OcrOptions(languages="spa+eng+fra+spa"))
    assert result.read_bytes() == source.read_bytes()


def test_ocr_reports_missing_language_before_conversion(
    make_pdf, job_context, monkeypatch
) -> None:
    source = make_pdf("source.pdf", ["Text"])
    monkeypatch.setattr(ocr_pdf, "find_tesseract", lambda _path: Path(sys.executable))
    monkeypatch.setattr(ocr_pdf, "run_local_process", lambda *_args, **_kwargs: "eng\n")
    with pytest.raises(ToolkitError, match="spa") as error:
        ocr_pdf.ocr_pdf(job_context(source), OcrOptions())
    assert error.value.code == "ocr_language_missing"
