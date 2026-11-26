import pymupdf
import pytest

from app.schemas.tools import JpgPaperSize, JpgToPdfOptions, PageOrientation
from app.services.jpg_to_pdf import POINTS_PER_MM, jpg_to_pdf


def test_jpeg_order_and_exif_with_pages_fitted_to_images(
    jpeg_sources, job_context
) -> None:
    red, blue = jpeg_sources
    output = jpg_to_pdf(
        job_context(blue, red),
        JpgToPdfOptions(page_size=JpgPaperSize.FIT, margin_mm=10),
    )
    border = 10 * POINTS_PER_MM * 2
    with pymupdf.open(output) as document:
        assert len(document) == 2
        assert (document[0].rect.width, document[0].rect.height) == pytest.approx(
            (72 + border, 144 + border), abs=0.01
        )
        assert (document[1].rect.width, document[1].rect.height) == pytest.approx(
            (144 + border, 72 + border), abs=0.01
        )
        blue_render = document[0].get_pixmap()
        red_render = document[1].get_pixmap()
        assert blue_render.pixel(60, 80)[2] > 245
        assert red_render.pixel(80, 60)[0] > 245
        assert blue_render.pixel(2, 2) == (255, 255, 255)


@pytest.mark.parametrize(
    ("size", "orientation", "width", "height"),
    [
        (JpgPaperSize.LETTER, PageOrientation.PORTRAIT, 612, 792),
        (
            JpgPaperSize.A4,
            PageOrientation.LANDSCAPE,
            297 * POINTS_PER_MM,
            210 * POINTS_PER_MM,
        ),
    ],
)
def test_jpeg_fixed_paper_orientation(
    jpeg_sources, job_context, size, orientation, width, height
) -> None:
    result = jpg_to_pdf(
        job_context(jpeg_sources[0]),
        JpgToPdfOptions(page_size=size, orientation=orientation, margin_mm=12),
    )
    with pymupdf.open(result) as document:
        assert (document[0].rect.width, document[0].rect.height) == pytest.approx(
            (width, height), abs=0.01
        )
