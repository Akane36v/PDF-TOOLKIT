from dataclasses import dataclass
from io import BytesIO
from math import sqrt
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.slide import Slide
from pptx.util import Pt

from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import PdfToPowerPointOptions, PowerPointMode

SLIDE_LONG_EDGE = 960.0
PIC_MAX_PIXELS = 8_000_000


@dataclass(frozen=True)
class SlideRun:
    bounds: pymupdf.Rect
    text: str
    font: str
    size: float
    flags: int
    color: int


def get_editable_runs(page: pymupdf.Page) -> list[SlideRun]:
    if page.rotation or page.first_annot or page.first_widget:
        return []
    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    runs = []
    for block in page.get_text("dict", flags=flags)["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                value = span["text"]
                if not value.strip():
                    continue
                bounds = pymupdf.Rect(span["bbox"])
                if (
                    line["wmode"] != 0
                    or abs(line["dir"][1]) > 0.001
                    or line["dir"][0] < 0.999
                    or span.get("alpha", 255) != 255
                    or bounds.is_empty
                    or not page.rect.contains(bounds)
                ):
                    return []
                runs.append(
                    SlideRun(
                        bounds,
                        value,
                        span["font"],
                        span["size"],
                        span["flags"],
                        span["color"],
                    )
                )

    # Do not overlay extracted OCR text that is already visually present in an image.
    if runs and any(
        span["type"] == 3 or span["opacity"] < 1 for span in page.get_texttrace()
    ):
        return []
    return runs


def page_image(page: pymupdf.Page) -> BytesIO:
    rect = page.rect
    scale = min(2.0, sqrt(PIC_MAX_PIXELS / (rect.width * rect.height)))
    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False
    )
    return BytesIO(pixmap.tobytes("png"))


def editable_background(
    document: pymupdf.Document, index: int, runs: list[SlideRun]
) -> BytesIO | None:
    try:
        with pymupdf.open() as copy:
            copy.insert_pdf(
                document, from_page=index, to_page=index, links=False, annots=False
            )
            page = copy[0]
            for run in runs:
                page.add_redact_annot(run.bounds, fill=False, cross_out=False)
            changed = page.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_NONE,
                graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                text=pymupdf.PDF_REDACT_TEXT_REMOVE,
            )
            if changed and not page.get_text().strip():
                return page_image(page)
    except (RuntimeError, ValueError):
        # A page that cannot be cleanly converted still gets a slide in image mode.
        return None
    return None


def add_text(
    slide: Slide, span: SlideRun, left: float, top: float, scale: float
) -> None:
    bounds = span.bounds
    box = slide.shapes.add_textbox(
        Pt(left + bounds.x0 * scale),
        Pt(top + bounds.y0 * scale),
        Pt(max(1, bounds.width * scale + 2)),
        Pt(max(1, bounds.height * scale)),
    )
    frame = box.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    paragraph = frame.paragraphs[0]
    paragraph.space_before = paragraph.space_after = Pt(0)
    run = paragraph.add_run()
    run.text = span.text
    run.font.name = span.font
    run.font.size = Pt(max(1.0, min(400.0, span.size * scale)))
    run.font.bold = bool(span.flags & pymupdf.TEXT_FONT_BOLD)
    run.font.italic = bool(span.flags & pymupdf.TEXT_FONT_ITALIC)
    run.font.color.rgb = RGBColor(*span.color.to_bytes(3, "big"))


def pdf_to_powerpoint(context: JobContext, options: PdfToPowerPointOptions) -> Path:
    source = context.files[0]
    with open_pdf(source):
        pass

    destination = context.directory / "pdf-a-powerpoint.pptx"
    presentation = Presentation()
    with pymupdf.open(source) as document:
        first = document[0].rect
        ratio = SLIDE_LONG_EDGE / max(first.width, first.height)
        width = max(72.0, first.width * ratio)
        height = max(72.0, first.height * ratio)
        presentation.slide_width = Pt(width)
        presentation.slide_height = Pt(height)
        blank = presentation.slide_layouts[6]
        for page in document:
            rect = page.rect
            scale = min(width / rect.width, height / rect.height)
            left = (width - rect.width * scale) / 2
            top = (height - rect.height * scale) / 2
            slide = presentation.slides.add_slide(blank)
            runs = (
                get_editable_runs(page)
                if options.mode is PowerPointMode.EDITABLE
                else []
            )
            background = (
                editable_background(document, page.number, runs) if runs else None
            )
            slide.shapes.add_picture(
                background or page_image(page),
                Pt(left),
                Pt(top),
                Pt(rect.width * scale),
                Pt(rect.height * scale),
            )
            if background is not None:
                for span in runs:
                    add_text(slide, span, left, top, scale)
            context.report((page.number + 1) * 90 // len(document))

    presentation.save(destination)
    context.report(95)
    return destination
