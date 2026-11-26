from fastapi.testclient import TestClient

from app.main import create_app


def test_checks_file_signature_instead_of_user_mime(settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/compress-pdf",
            files={"files": ("looks-like.pdf", b"not a PDF", "application/pdf")},
        )
        assert response.status_code == 415
        assert response.json()["detail"]["code"] == "invalid_file_type"
        assert list(settings.temp_dir.glob("*/")) == []


def test_content_limit_is_aggregate_and_failed_upload_is_removed(
    settings, make_pdf
) -> None:
    source = make_pdf("source.pdf", ["One"]).read_bytes()
    settings.max_upload_bytes = len(source) + 10
    with TestClient(create_app(settings)) as client:
        result = client.post(
            "/api/merge-pdf",
            files=[
                ("files", ("one.pdf", source, "application/pdf")),
                ("files", ("two.pdf", source, "application/pdf")),
            ],
        )
        assert result.status_code == 413
        assert not any(path.is_dir() for path in settings.temp_dir.iterdir())


def test_streaming_limit_is_enforced_without_content_length(settings) -> None:
    settings.max_upload_bytes = 500
    settings.max_files = 2

    def body():
        yield b'--test\r\nContent-Disposition: form-data; name="files"; filename="huge.pdf"\r\n\r\n'
        for _ in range(20):
            yield b"x" * 5000
        yield b"\r\n--test--\r\n"

    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/compress-pdf",
            content=body(),
            headers={"Content-Type": "multipart/form-data; boundary=test"},
        )
        assert response.status_code == 413
        assert response.json()["detail"]["code"] == "upload_too_large"
        assert not any(path.is_dir() for path in settings.temp_dir.iterdir())


def test_split_rejects_missing_options(settings, make_pdf) -> None:
    source = make_pdf("source.pdf", ["One"])
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/split-pdf",
            files={"files": (source.name, source.read_bytes(), "application/pdf")},
            data={"options": '{"mode":"extract"}'},
        )
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "missing_pages"
