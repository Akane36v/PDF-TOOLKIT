import json
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.mark.parametrize(
    ("tool", "options", "media_type", "filename", "member"),
    [
        (
            "word",
            {},
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "pdf-a-word.docx",
            "word/document.xml",
        ),
        (
            "powerpoint",
            {"mode": "editable"},
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pdf-a-powerpoint.pptx",
            "ppt/slides/slide1.xml",
        ),
        (
            "excel",
            {},
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "pdf-a-excel.xlsx",
            "xl/worksheets/sheet2.xml",
        ),
        (
            "jpg",
            {"mode": "pages", "dpi": 96},
            "application/zip",
            "pdf-a-jpg.zip",
            "pagina-0001.jpg",
        ),
        ("markdown", {}, "text/markdown; charset=utf-8", "pdf-a-markdown.md", None),
    ],
)
def test_pdf_conversion_routes(
    settings, structured_pdf, wait_for_job, tool, options, media_type, filename, member
) -> None:
    contents = structured_pdf.read_bytes()
    with TestClient(create_app(settings)) as client:
        created = client.post(
            f"/api/pdf-to-{tool}",
            files={"files": (structured_pdf.name, contents, "application/pdf")},
            data={"options": json.dumps(options)},
        )
        assert created.status_code == 202, created.text
        job_id = created.json()["job_id"]
        job = wait_for_job(client, job_id)
        assert job["status"] == "done", job
        assert job["progress"] == 100
        response = client.get(f"/api/jobs/{job_id}/download")
        assert response.status_code == 200
        assert response.headers["content-type"] == media_type
        assert (
            response.headers["content-disposition"]
            == f'attachment; filename="{filename}"'
        )
        assert job["result"]["input_size_bytes"] == len(contents)
        assert job["result"]["output_size_bytes"] == len(response.content)
        if member:
            with ZipFile(BytesIO(response.content)) as archive:
                assert member in archive.namelist()
        else:
            assert "Monterrey" in response.content.decode("utf-8")


def test_isolated_worker_transmits_job_errors_and_accepts_followup(
    settings, structured_pdf, wait_for_job
) -> None:
    with TestClient(create_app(settings)) as client:
        failed = client.post(
            "/api/pdf-to-jpg",
            files={
                "files": (
                    structured_pdf.name,
                    structured_pdf.read_bytes(),
                    "application/pdf",
                )
            },
            data={"options": '{"mode":"embedded"}'},
        )
        assert failed.status_code == 202
        failed_job = wait_for_job(client, failed.json()["job_id"])
        assert failed_job["status"] == "error"
        assert failed_job["error"]["code"] == "no_images"

        success = client.post(
            "/api/pdf-to-jpg",
            files={
                "files": (
                    structured_pdf.name,
                    structured_pdf.read_bytes(),
                    "application/pdf",
                )
            },
        )
        assert success.status_code == 202
        success_job = wait_for_job(client, success.json()["job_id"])
        assert success_job["status"] == "done", success_job


def test_concurrent_conversions_keep_separate_results(
    settings, illustrated_pdf, wait_for_job
) -> None:
    contents = illustrated_pdf.read_bytes()
    with TestClient(create_app(settings)) as client:
        first = client.post(
            "/api/pdf-to-powerpoint",
            files={"files": ("mixed.pdf", contents, "application/pdf")},
        )
        second = client.post(
            "/api/pdf-to-jpg",
            files={"files": ("mixed.pdf", contents, "application/pdf")},
        )
        assert first.status_code == second.status_code == 202
        slide_job = wait_for_job(client, first.json()["job_id"])
        jpg_job = wait_for_job(client, second.json()["job_id"])
        assert slide_job["status"] == jpg_job["status"] == "done", (slide_job, jpg_job)
        assert slide_job["result"]["filename"] == "pdf-a-powerpoint.pptx"
        assert jpg_job["result"]["filename"] == "pdf-a-jpg.zip"
