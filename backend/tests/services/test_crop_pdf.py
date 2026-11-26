import pikepdf
import pymupdf
import pytest

from app.schemas.tools import CropArea, CropMode, CropOptions
from app.services.crop_pdf import crop_pdf


@pytest.mark.parametrize(
    ("rotation", "expected"),
    [
        (0, (32, 72, 256, 144)),
        (90, (64, 18, 192, 144)),
        (180, (64, 36, 288, 108)),
        (270, (128, 36, 256, 162)),
    ],
)
def test_manual_crop_uses_display_coordinates_and_one_selected_page(
    make_pdf, job_context, rotation, expected
) -> None:
    source = make_pdf("pages.pdf", ["One", "Two"], rotation=rotation)
    options = CropOptions(
        mode=CropMode.MANUAL,
        page=2,
        area=CropArea(left=0.1, top=0.2, right=0.8, bottom=0.6),
    )
    result = crop_pdf(job_context(source), options)
    with pikepdf.Pdf.open(result) as pdf:
        assert list(pdf.pages[0].cropbox) == [0, 0, 320, 180]
        assert tuple(map(float, pdf.pages[1].cropbox)) == pytest.approx(expected)
        assert pdf.pages[1].obj.get("/Rotate", 0) == rotation


def test_automatic_crop_trims_white_margins_and_ignores_blank_page(
    make_pdf, job_context
) -> None:
    source = make_pdf("margins.pdf", ["Visible text", ""])
    result = crop_pdf(job_context(source), CropOptions())
    with pymupdf.open(result) as pdf:
        assert pdf[0].rect.width < 200
        assert pdf[0].rect.height < 60
        assert pdf[0].get_text().strip() == "Visible text"
        assert pdf[1].rect == pymupdf.Rect(0, 0, 320, 180)
