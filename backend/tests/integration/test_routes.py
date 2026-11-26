import json
from io import BytesIO
from zipfile import ZipFile

import pikepdf
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.core.processes import find_ghostscript
from app.main import create_app


def test_merge_router(settings, make_pdf, wait_for_job) -> None:
    first = make_pdf("first.pdf", ["One"])
    second = make_pdf("second.pdf", ["Two"])
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/merge-pdf",
            files=[
                (
                    "files",
                    (
                        "../../second.dat",
                        second.read_bytes(),
                        "application/octet-stream",
                    ),
                ),
                ("files", ("first.pdf", first.read_bytes(), "application/pdf")),
            ],
            data={"options": json.dumps({"rotations": [90, 0]})},
        )
        assert created.status_code == 202, created.text
        job_id = created.json()["job_id"]
        job = wait_for_job(client, job_id)
        assert job["status"] == "done", job
        assert job["progress"] == 100
        assert (
            job["result"]["input_size_bytes"]
            == first.stat().st_size + second.stat().st_size
        )

        download = client.get(f"/api/jobs/{job_id}/download")
        assert download.status_code == 200
        assert download.headers["content-type"] == "application/pdf"
        assert (
            download.headers["content-disposition"]
            == 'attachment; filename="pdf-unido.pdf"'
        )
        assert download.headers["cache-control"] == "no-store"
        assert job["result"]["output_size_bytes"] == len(download.content)
        assert (settings.temp_dir / job_id / "001-second.pdf").is_file()
        with pymupdf.open(stream=download.content, filetype="pdf") as pdf:
            assert [page.get_text().strip() for page in pdf] == ["Two", "One"]
            assert pdf[0].rotation == 90


def test_split_router_downloads_zip(settings, make_pdf, wait_for_job) -> None:
    source = make_pdf("source.pdf", ["One", "Two", "Three"])
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/split-pdf",
            files={"files": (source.name, source.read_bytes(), "application/pdf")},
            data={"options": json.dumps({"mode": "ranges", "ranges": "1-2,3"})},
        )
        assert created.status_code == 202, created.text
        job_id = created.json()["job_id"]
        job = wait_for_job(client, job_id)
        assert job["status"] == "done", job
        downloaded = client.get(f"/api/jobs/{job_id}/download")
        assert downloaded.headers["content-type"] == "application/zip"
        with ZipFile(BytesIO(downloaded.content)) as archive:
            assert archive.namelist() == ["parte-0001.pdf", "parte-0002.pdf"]
            with pikepdf.Pdf.open(BytesIO(archive.read("parte-0001.pdf"))) as pdf:
                assert len(pdf.pages) == 2


def test_compress_router_reports_missing_ghostscript(
    settings, make_pdf, wait_for_job
) -> None:
    settings.ghostscript = settings.temp_dir / "missing-ghostscript.exe"
    source = make_pdf("source.pdf", ["One"])
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/compress-pdf",
            files={"files": (source.name, source.read_bytes(), "application/pdf")},
        )
        assert created.status_code == 202, created.text
        job_id = created.json()["job_id"]
        job = wait_for_job(client, job_id)
        assert job["status"] == "error"
        assert job["error"]["code"] == "engine_unavailable"
        assert client.get(f"/api/jobs/{job_id}/download").status_code == 409


@pytest.mark.ghostscript
def test_compress_router_with_ghostscript(settings, make_pdf, wait_for_job) -> None:
    executable = find_ghostscript(Settings().ghostscript)
    if executable is None:
        pytest.skip("Ghostscript is not installed or configured")
    settings.ghostscript = executable
    source = make_pdf("source.pdf", ["One", "Two"], padding=60000)
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/compress-pdf",
            files={"files": (source.name, source.read_bytes(), "application/pdf")},
            data={"options": json.dumps({"level": "extreme"})},
        )
        assert created.status_code == 202, created.text
        job_id = created.json()["job_id"]
        job = wait_for_job(client, job_id)
        assert job["status"] == "done", job
        assert job["result"]["output_size_bytes"] < job["result"]["input_size_bytes"]
        downloaded = client.get(f"/api/jobs/{job_id}/download")
        with pymupdf.open(stream=downloaded.content, filetype="pdf") as pdf:
            assert [page.get_text().strip() for page in pdf] == ["One", "Two"]


@pytest.mark.parametrize(
    ("kind", "code"),
    [("locked", "password_protected"), ("corrupt", "invalid_pdf")],
)
def test_invalid_pdf_has_a_clear_job_error(
    settings, make_pdf, wait_for_job, kind, code
) -> None:
    contents = (
        make_pdf("locked.pdf", ["One"], encrypted=True).read_bytes()
        if kind == "locked"
        else b"%PDF-1.7\nnot a valid document\n"
    )
    with TestClient(create_app(settings)) as client:
        created = client.post(
            "/api/compress-pdf",
            files={"files": ("source.pdf", contents, "application/pdf")},
        )
        assert created.status_code == 202, created.text
        job = wait_for_job(client, created.json()["job_id"])
        assert job["status"] == "error"
        assert job["error"]["code"] == code


def test_spa_routes_and_local_openapi(settings) -> None:
    settings.frontend_dist.mkdir()
    (settings.frontend_dist / "index.html").write_text(
        "<h1>PDF Toolkit</h1>", encoding="utf-8"
    )
    (settings.frontend_dist / "app.js").write_text(
        "console.info('ready')", encoding="utf-8"
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/").text == "<h1>PDF Toolkit</h1>"
        assert client.get("/unir-pdf").text == "<h1>PDF Toolkit</h1>"
        assert client.get("/app.js").text == "console.info('ready')"
        assert client.get("/missing.js").status_code == 404
        assert client.get("/api/unknown").status_code == 404
        assert client.get("/api/health").json() == {"status": "ok"}
        schema = client.get("/api/openapi.json").json()
        assert (
            "multipart/form-data"
            in schema["paths"]["/api/merge-pdf"]["post"]["requestBody"]["content"]
        )
