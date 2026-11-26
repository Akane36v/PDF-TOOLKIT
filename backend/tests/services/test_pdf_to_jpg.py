from io import BytesIO
from zipfile import ZipFile

import pytest
from PIL import Image

from app.core.errors import ToolkitError
from app.schemas.tools import JpgMode, PdfToJpgOptions
from app.services.pdf_to_jpg import pdf_to_jpg


def test_renders_jpg_per_page_at_requested_resolution(make_pdf, job_context) -> None:
    source = make_pdf("pages.pdf", ["One", "Two"], rotation=90)
    output = pdf_to_jpg(job_context(source), PdfToJpgOptions(dpi=144))
    with ZipFile(output) as archive:
        assert archive.namelist() == ["pagina-0001.jpg", "pagina-0002.jpg"]
        for name in archive.namelist():
            with Image.open(BytesIO(archive.read(name))) as image:
                assert image.format == "JPEG"
                assert image.size == (360, 640)
                assert image.info["dpi"] == (144, 144)


def test_extracts_repeated_embedded_image_once_and_flattens_alpha(
    illustrated_pdf, job_context
) -> None:
    output = pdf_to_jpg(
        job_context(illustrated_pdf), PdfToJpgOptions(mode=JpgMode.EMBEDDED)
    )
    with ZipFile(output) as archive:
        assert archive.namelist() == ["imagen-0001.jpg"]
        with Image.open(BytesIO(archive.read("imagen-0001.jpg"))) as image:
            assert image.format == "JPEG"
            assert image.size == (48, 32)
            assert min(image.getpixel((2, 2))) > 245
            red, green, blue = image.getpixel((18, 14))
            assert red > 215 and green < 45 and blue < 45


def test_reports_missing_embedded_images(make_pdf, job_context) -> None:
    source = make_pdf("text-only.pdf", ["This page has text only."])
    with pytest.raises(ToolkitError) as error:
        pdf_to_jpg(job_context(source), PdfToJpgOptions(mode=JpgMode.EMBEDDED))
    assert error.value.code == "no_images"
