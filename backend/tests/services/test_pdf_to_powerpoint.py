from io import BytesIO

import pytest
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from app.schemas.tools import PdfToPowerPointOptions, PowerPointMode
from app.services.pdf_to_powerpoint import pdf_to_powerpoint


def test_image_slides_keep_mixed_page_aspect_ratios(
    illustrated_pdf, job_context
) -> None:
    output = pdf_to_powerpoint(job_context(illustrated_pdf), PdfToPowerPointOptions())
    deck = Presentation(output)

    assert len(deck.slides) == 3
    for slide in deck.slides:
        assert len(slide.shapes) == 1
        assert slide.shapes[0].shape_type is MSO_SHAPE_TYPE.PICTURE
    portrait = deck.slides[1].shapes[0]
    assert portrait.width / portrait.height == pytest.approx(180 / 320)
    assert portrait.left + portrait.width / 2 == pytest.approx(
        deck.slide_width / 2, abs=1
    )


def test_editable_slide_keeps_graphics_and_falls_back_for_image_pages(
    illustrated_pdf, job_context
) -> None:
    output = pdf_to_powerpoint(
        job_context(illustrated_pdf),
        PdfToPowerPointOptions(mode=PowerPointMode.EDITABLE),
    )
    deck = Presentation(output)
    cover = deck.slides[0]
    assert [shape.text for shape in cover.shapes if shape.has_text_frame] == [
        "Editable heading"
    ]
    with Image.open(BytesIO(cover.shapes[0].image.blob)) as image:
        assert image.getpixel((520, 66)) == (255, 0, 0)
        assert image.crop((45, 105, 430, 167)).getextrema() == ((255, 255),) * 3
    assert deck.slides[1].shapes[0].shape_type is MSO_SHAPE_TYPE.PICTURE
    assert len(deck.slides[1].shapes) == 1
