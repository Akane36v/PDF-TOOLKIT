from contextlib import ExitStack
from pathlib import Path

import pikepdf
import pymupdf
from PIL import Image, ImageOps

from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import CropArea, CropMode, CropOptions


def detect_area(page: pymupdf.Page) -> CropArea | None:
    scale = min(2.0, 1200 / max(page.rect.width, page.rect.height))
    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB, alpha=False
    )
    with Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples) as image:
        bounds = (
            ImageOps.grayscale(image)
            .point(lambda value: 255 if value < 245 else 0)
            .getbbox()
        )
    if bounds is None:
        return None
    left, top, right, bottom = bounds
    padding = max(1, round(6 * scale))
    return CropArea(
        left=max(0, left - padding) / pixmap.width,
        top=max(0, top - padding) / pixmap.height,
        right=min(pixmap.width, right + padding) / pixmap.width,
        bottom=min(pixmap.height, bottom + padding) / pixmap.height,
    )


def set_visible_area(page: pikepdf.Page, area: CropArea) -> None:
    left, top, right, bottom = area.left, area.top, area.right, area.bottom
    rotation = int(page.obj.get("/Rotate", 0)) % 360
    fractions = {
        0: (left, 1 - bottom, right, 1 - top),
        90: (top, left, bottom, right),
        180: (1 - right, top, 1 - left, bottom),
        270: (1 - bottom, 1 - right, 1 - top, 1 - left),
    }
    if rotation not in fractions:
        raise ToolkitError(
            "unsupported_page_rotation", "La página tiene una rotación PDF inválida."
        )

    # The rendered page uses the intersection of the media and crop boxes.
    crop = list(map(float, page.cropbox))
    media = list(map(float, page.mediabox))
    x0, y0 = max(crop[0], media[0]), max(crop[1], media[1])
    x1, y1 = min(crop[2], media[2]), min(crop[3], media[3])
    if x1 <= x0 or y1 <= y0:
        raise ToolkitError(
            "invalid_page_bounds", "Una página tiene dimensiones de recorte inválidas."
        )
    a, b, c, d = fractions[rotation]
    width, height = x1 - x0, y1 - y0
    page.cropbox = pikepdf.Array(
        [x0 + a * width, y0 + b * height, x0 + c * width, y0 + d * height]
    )


def crop_pdf(context: JobContext, options: CropOptions) -> Path:
    source = context.files[0]
    output = context.directory / "pdf-recortado.pdf"
    with ExitStack() as stack:
        document = stack.enter_context(open_pdf(source))
        if options.page is not None and options.page > len(document.pages):
            raise ToolkitError(
                "page_out_of_bounds", f"El PDF tiene {len(document.pages)} páginas."
            )
        indices = (
            [options.page - 1]
            if options.page is not None
            else range(len(document.pages))
        )
        rendered = (
            stack.enter_context(pymupdf.open(source))
            if options.mode is CropMode.AUTO
            else None
        )
        for step, index in enumerate(indices, start=1):
            area = (
                detect_area(rendered[index]) if rendered is not None else options.area
            )
            if area is not None:
                set_visible_area(document.pages[index], area)
            context.report(step * 90 // len(indices))
        document.save(output)
    return output
