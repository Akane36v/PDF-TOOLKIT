import os
import shutil
import sys
from pathlib import Path

import pikepdf
import pytest

from app.core.errors import ToolkitError
from app.core.processes import run_local_process
from app.schemas.tools import CompressionLevel, CompressOptions
from app.services import compress_pdf


@pytest.mark.parametrize(
    ("level", "preset"),
    [
        (CompressionLevel.LOW, "/prepress"),
        (CompressionLevel.RECOMMENDED, "/ebook"),
        (CompressionLevel.EXTREME, "/screen"),
    ],
)
def test_ghostscript_presets_and_optimization(
    make_pdf, job_context, monkeypatch, level, preset
) -> None:
    original = make_pdf("source.pdf", ["One", "Two"], padding=20000)
    engine_output = make_pdf("gs-result.pdf", ["One", "Two"], padding=5000)
    context = job_context(original)
    monkeypatch.setattr(
        compress_pdf, "find_ghostscript", lambda _path: Path(sys.executable)
    )

    def engine(executable, args, *, directory, timeout, name, env):
        assert executable == Path(sys.executable)
        assert f"-dPDFSETTINGS={preset}" in args
        assert "-dSAFER" in args
        assert args[-2:] == ["-f", "source.pdf"]
        assert timeout == context.settings.ghostscript_timeout_seconds
        assert name == "Ghostscript"
        assert "GS_OPTIONS" not in env
        shutil.copyfile(engine_output, directory / "ghostscript.pdf")

    monkeypatch.setattr(compress_pdf, "run_local_process", engine)
    monkeypatch.setenv("GS_OPTIONS", "-dQUIET")
    output = compress_pdf.compress_pdf(context, CompressOptions(level=level))
    assert (
        output.stat().st_size < engine_output.stat().st_size < original.stat().st_size
    )
    with pikepdf.Pdf.open(output) as pdf:
        assert len(pdf.pages) == 2
    assert set(os.listdir(context.directory)) == {"source.pdf", "pdf-comprimido.pdf"}


def test_returns_original_if_rewrite_would_grow(
    make_pdf, job_context, monkeypatch
) -> None:
    original = make_pdf("original.pdf", ["One"])
    alternate = make_pdf("alternate.pdf", ["One"], padding=5000)

    def engine(_executable, _args, *, directory, **_kwargs):
        with pikepdf.Pdf.open(alternate) as pdf:
            pdf.docinfo["/Category"] = "Z" * 2000
            pdf.save(directory / "ghostscript.pdf", compress_streams=False)

    monkeypatch.setattr(
        compress_pdf, "find_ghostscript", lambda _path: Path(sys.executable)
    )
    monkeypatch.setattr(compress_pdf, "run_local_process", engine)
    output = compress_pdf.compress_pdf(job_context(original), CompressOptions())
    assert output.read_bytes() == original.read_bytes()


def test_subprocess_timeout(tmp_path: Path) -> None:
    with pytest.raises(ToolkitError) as error:
        run_local_process(
            Path(sys.executable),
            ["-c", "import time; time.sleep(5)"],
            directory=tmp_path,
            timeout=0.1,
            name="Test engine",
        )
    assert error.value.code == "process_timeout"
