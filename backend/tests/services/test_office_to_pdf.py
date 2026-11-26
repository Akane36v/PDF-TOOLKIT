import shutil
from pathlib import Path

import pymupdf
import pytest
from openpyxl import load_workbook

from app.core import libreoffice
from app.core.errors import ToolkitError
from app.schemas.tools import ExcelToPdfOptions, PageOrientation, ToolOptions
from app.services.excel_to_pdf import copy_with_layout, excel_to_pdf
from app.services.powerpoint_to_pdf import powerpoint_to_pdf
from app.services.word_to_pdf import word_to_pdf


@pytest.mark.parametrize(
    ("tool", "service", "filter_name", "options"),
    [
        ("word", word_to_pdf, "writer_pdf_Export", ToolOptions()),
        ("powerpoint", powerpoint_to_pdf, "impress_pdf_Export", ToolOptions()),
        (
            "excel",
            excel_to_pdf,
            "calc_pdf_Export",
            ExcelToPdfOptions(orientation=PageOrientation.LANDSCAPE, fit_to_width=True),
        ),
    ],
)
def test_office_services_use_headless_export_and_private_profile(
    office_sources,
    make_pdf,
    job_context,
    monkeypatch,
    tool,
    service,
    filter_name,
    options,
) -> None:
    output_pdf = make_pdf("engine.pdf", ["Engine result"])
    executable = Path("soffice")
    monkeypatch.setattr(libreoffice, "find_libreoffice", lambda _path: executable)
    context = job_context(office_sources[tool])
    workspaces = []

    def engine(program, args, *, directory, timeout, name):
        workspaces.append(directory)
        assert program == executable and name == "LibreOffice"
        assert timeout == context.settings.libreoffice_timeout_seconds
        assert "--headless" in args
        assert args[0] == f"-env:UserInstallation={(directory / 'profile').as_uri()}"
        config = (directory / "profile/user/registrymodifications.xcu").read_text(
            encoding="utf-8"
        )
        assert (
            "DisableMacrosExecution" in config
            and "BlockUntrustedRefererLinks" in config
        )
        assert args[args.index("--convert-to") + 1] == f"pdf:{filter_name}"
        source = Path(args[-1])
        if tool == "excel":
            book = load_workbook(source)
            try:
                assert book.active.page_setup.orientation == "landscape"
                assert book.active.sheet_properties.pageSetUpPr.fitToPage is True
            finally:
                book.close()
        outbox = Path(args[args.index("--outdir") + 1])
        shutil.copyfile(output_pdf, outbox / f"{source.stem}.pdf")

    monkeypatch.setattr(libreoffice, "run_local_process", engine)
    output = service(context, options)
    with pymupdf.open(output) as document:
        assert document[0].get_text().strip() == "Engine result"
    assert len(workspaces) == 1 and not workspaces[0].exists()


def test_excel_layout_preserves_workbook_cells_and_source(
    office_sources, tmp_path
) -> None:
    original = office_sources["excel"]
    original_bytes = original.read_bytes()
    modified = tmp_path / "modified.xlsx"
    copy_with_layout(
        original,
        modified,
        ExcelToPdfOptions(orientation=PageOrientation.LANDSCAPE, fit_to_width=True),
    )
    book = load_workbook(modified)
    try:
        assert book.active["X2"].value == "Last column"
        assert book.active.page_setup.orientation == "landscape"
        assert book.active.page_setup.fitToWidth == 1
        assert book.active.page_setup.fitToHeight == 0
        assert book.active.sheet_properties.pageSetUpPr.fitToPage is True
    finally:
        book.close()
    assert original.read_bytes() == original_bytes


def test_word_reports_unavailable_engine(
    office_sources, job_context, monkeypatch
) -> None:
    monkeypatch.setattr(libreoffice, "find_libreoffice", lambda _path: None)
    with pytest.raises(ToolkitError) as error:
        word_to_pdf(job_context(office_sources["word"]), ToolOptions())
    assert error.value.code == "engine_unavailable"
