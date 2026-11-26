import json
import shutil
from pathlib import Path

import pikepdf
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core import libreoffice
from app.core.libreoffice import office_workspace
from app.core.processes import find_libreoffice, find_tesseract, run_local_process
from app.main import create_app


def download_pdf(client, created, wait_for_job) -> bytes:
    assert created.status_code == 202, created.text
    job_id = created.json()["job_id"]
    job = wait_for_job(client, job_id)
    assert job["status"] == "done", job
    assert job["progress"] == 100
    download = client.get(f"/api/jobs/{job_id}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"
    assert len(download.content) == job["result"]["output_size_bytes"]
    return download.content


@pytest.mark.parametrize("tool", ["word", "powerpoint", "excel"])
def test_office_routers_detect_document_type_and_download(
    settings, office_sources, make_pdf, monkeypatch, wait_for_job, tool
) -> None:
    input_file = office_sources[tool]
    sample = make_pdf("exported.pdf", ["Office export"])
    monkeypatch.setattr(libreoffice, "find_libreoffice", lambda _: Path("soffice"))

    def export(_program, args, **_kwargs):
        source = Path(args[-1])
        assert source.suffix == input_file.suffix
        destination = Path(args[args.index("--outdir") + 1]) / f"{source.stem}.pdf"
        shutil.copyfile(sample, destination)

    monkeypatch.setattr(libreoffice, "run_local_process", export)
    with TestClient(create_app(settings)) as client:
        result = client.post(
            f"/api/{tool}-to-pdf",
            files={
                "files": (
                    "../../document.bin",
                    input_file.read_bytes(),
                    "application/octet-stream",
                )
            },
        )
        with pymupdf.open(
            stream=download_pdf(client, result, wait_for_job), filetype="pdf"
        ) as pdf:
            assert pdf[0].get_text().strip() == "Office export"


@pytest.mark.libreoffice
@pytest.mark.parametrize(
    ("tool", "options", "landscape", "expected_text"),
    [
        ("word", {}, False, ["Local Word conversion"]),
        ("powerpoint", {}, True, ["First slide", "Second slide"]),
        (
            "excel",
            {"orientation": "landscape", "fit_to_width": True},
            True,
            ["Last column"],
        ),
    ],
)
def test_real_libreoffice_pdf_export(
    settings, office_sources, wait_for_job, tool, options, landscape, expected_text
) -> None:
    settings.libreoffice = find_libreoffice(Settings().libreoffice)
    if settings.libreoffice is None:
        pytest.skip("LibreOffice is not installed or configured")
    source = office_sources[tool]
    with TestClient(create_app(settings)) as client:
        created = client.post(
            f"/api/{tool}-to-pdf",
            files={
                "files": (source.name, source.read_bytes(), "application/octet-stream")
            },
            data={"options": json.dumps(options)},
        )
        with pymupdf.open(
            stream=download_pdf(client, created, wait_for_job), filetype="pdf"
        ) as pdf:
            assert len(pdf) == len(expected_text)
            for page, phrase in zip(pdf, expected_text, strict=True):
                assert phrase in page.get_text()
                assert (page.rect.width > page.rect.height) == landscape


@pytest.mark.libreoffice
def test_real_legacy_excel_can_use_layout_options(
    settings, office_sources, job_context, wait_for_job
) -> None:
    executable = find_libreoffice(Settings().libreoffice)
    if executable is None:
        pytest.skip("LibreOffice is not installed or configured")
    settings.libreoffice = executable
    context = job_context(office_sources["excel"])
    with office_workspace(context) as office:
        legacy_bytes = office.convert(context.files[0], "xls:MS Excel 97").read_bytes()
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/excel-to-pdf",
            files={
                "files": (
                    "source-excel.xls",
                    legacy_bytes,
                    "application/vnd.ms-excel",
                )
            },
            data={"options": '{"orientation":"landscape","fit_to_width":true}'},
        )
        with pymupdf.open(
            stream=download_pdf(client, created, wait_for_job), filetype="pdf"
        ) as pdf:
            assert len(pdf) == 1
            assert pdf[0].rect.width > pdf[0].rect.height
            assert "Last column" in pdf[0].get_text()


def test_wrong_file_type_rejected_even_with_office_extension(
    settings, office_sources
) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/word-to-pdf",
            files={
                "files": (
                    "document.docx",
                    office_sources["excel"].read_bytes(),
                    "application/msword",
                )
            },
        )
        assert response.status_code == 415
        assert response.json()["detail"]["code"] == "invalid_file_type"


def test_jpg_route_accepts_multiple_files(settings, jpeg_sources, wait_for_job) -> None:
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/jpg-to-pdf",
            files=[
                ("files", (path.name, path.read_bytes(), "image/jpeg"))
                for path in jpeg_sources
            ],
        )
        with pymupdf.open(
            stream=download_pdf(client, created, wait_for_job), filetype="pdf"
        ) as pdf:
            assert len(pdf) == 2


def test_crop_and_delete_routes(settings, make_pdf, wait_for_job) -> None:
    source = make_pdf("pages.pdf", ["One", "Two", "Three"])
    files = {"files": (source.name, source.read_bytes(), "application/pdf")}
    with TestClient(create_app(settings)) as client:
        cropped = client.post(
            "/api/crop-pdf",
            files=files,
            data={
                "options": '{"mode":"manual","area":{"left":0.1,"top":0.2,"right":0.9,"bottom":0.8}}'
            },
        )
        with pymupdf.open(
            stream=download_pdf(client, cropped, wait_for_job), filetype="pdf"
        ) as pdf:
            assert len(pdf) == 3
            assert pdf[0].rect.width == pytest.approx(256)
            assert pdf[1].rect.height == pytest.approx(108)

        deleted = client.post(
            "/api/delete-pages", files=files, data={"options": '{"pages":[2]}'}
        )
        with pymupdf.open(
            stream=download_pdf(client, deleted, wait_for_job), filetype="pdf"
        ) as pdf:
            assert [page.get_text().strip() for page in pdf] == ["One", "Three"]


def test_ocr_router_reports_missing_engine(settings, scan_pdf, wait_for_job) -> None:
    settings.tesseract = settings.temp_dir / "missing-tesseract.exe"
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/ocr-pdf",
            files={"files": (scan_pdf.name, scan_pdf.read_bytes(), "application/pdf")},
        )
        assert created.status_code == 202
        job = wait_for_job(client, created.json()["job_id"])
        assert job["error"]["code"] == "engine_unavailable"


@pytest.mark.tesseract
def test_real_ocr_adds_text_to_scan_and_keeps_existing_text(
    settings, scan_pdf, wait_for_job, tmp_path
) -> None:
    system = Settings()
    settings.tesseract = find_tesseract(system.tesseract)
    settings.ghostscript = system.ghostscript
    if settings.tesseract is None:
        pytest.skip("Tesseract is not installed or configured")
    installed = run_local_process(
        settings.tesseract,
        ["--list-langs"],
        directory=tmp_path,
        timeout=10,
        name="Tesseract",
        capture_output=True,
    )
    if not {"eng", "spa"}.issubset(set(installed.splitlines())):
        pytest.skip("Tesseract languages eng and spa are required")
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/ocr-pdf",
            files={"files": (scan_pdf.name, scan_pdf.read_bytes(), "application/pdf")},
        )
        contents = download_pdf(client, created, wait_for_job)
        with pymupdf.open(stream=contents, filetype="pdf") as pdf:
            assert len(pdf) == 2
            assert "Local OCR sample" in pdf[0].get_text()
            assert "Texto de prueba" in pdf[0].get_text()
            assert "Existing selectable text" in pdf[1].get_text()
        result_path = tmp_path / "verified-ocr.pdf"
        result_path.write_bytes(contents)
        with pikepdf.Pdf.open(result_path) as pdf:
            assert len(pdf.pages) == 2
