from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import img2pdf
from PIL import Image, ImageOps

from app.core.errors import ToolkitError
from app.core.workers import JobContext
from app.schemas.tools import JpgPaperSize, JpgToPdfOptions, PageOrientation

POINTS_PER_MM = 72 / 25.4
PAPER = {
    JpgPaperSize.A4: (210 * POINTS_PER_MM, 297 * POINTS_PER_MM),
    JpgPaperSize.LETTER: (612.0, 792.0),
}
Layout = Callable[[int, int, tuple[float, float]], tuple[float, float, float, float]]


def jpg_layout(options: JpgToPdfOptions) -> Layout:
    margin = options.margin_mm * POINTS_PER_MM

    def layout(
        width: int, height: int, dpi: tuple[float, float]
    ) -> tuple[float, float, float, float]:
        image_width = width * 72 / dpi[0]
        image_height = height * 72 / dpi[1]
        landscape = (
            options.orientation is PageOrientation.LANDSCAPE
            if options.orientation is not None
            else image_width > image_height
        )
        if options.page_size is JpgPaperSize.FIT:
            short = min(image_width, image_height) + 2 * margin
            long = max(image_width, image_height) + 2 * margin
            canvas_width, canvas_height = max(3.0, short), max(3.0, long)
        else:
            canvas_width, canvas_height = PAPER[options.page_size]
        if landscape:
            canvas_width, canvas_height = canvas_height, canvas_width
        scale = min(
            (canvas_width - 2 * margin) / image_width,
            (canvas_height - 2 * margin) / image_height,
        )
        if options.page_size is JpgPaperSize.FIT:
            scale = min(scale, 1.0)
        return canvas_width, canvas_height, image_width * scale, image_height * scale

    return layout


def prepare_jpeg(source: Path, normalized: Path) -> Path:
    try:
        with Image.open(source) as image:
            if image.format != "JPEG":
                raise ToolkitError(
                    "invalid_file_type", "Selecciona imágenes JPG válidas.", 415
                )
            image.load()
            orientation = image.getexif().get(274, 1)
            if orientation not in range(2, 9):
                return source
            with ImageOps.exif_transpose(image) as upright:
                dpi = image.info.get("dpi", (96, 96))
                if orientation in (5, 6, 7, 8):
                    dpi = dpi[::-1]
                upright.save(
                    normalized,
                    "JPEG",
                    quality=95,
                    dpi=dpi,
                    icc_profile=image.info.get("icc_profile"),
                )
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ToolkitError(
            "invalid_jpeg",
            "Una imagen JPG está dañada o supera el tamaño que se puede leer.",
        ) from exc
    return normalized


def jpg_to_pdf(context: JobContext, options: JpgToPdfOptions) -> Path:
    output = context.directory / "imagenes-a-pdf.pdf"
    with TemporaryDirectory(dir=context.directory, prefix="jpeg-") as work:
        prepared = []
        for index, path in enumerate(context.files, start=1):
            prepared.append(prepare_jpeg(path, Path(work) / f"{index:03}.jpg"))
            context.report(index * 60 // len(context.files))
        try:
            with output.open("xb") as stream:
                img2pdf.convert(
                    *(str(path) for path in prepared),
                    outputstream=stream,
                    layout_fun=jpg_layout(options),
                    rotation=img2pdf.Rotation.none,
                )
        except (
            OSError,
            ValueError,
            img2pdf.ImageOpenError,
            img2pdf.JpegColorspaceError,
            img2pdf.PdfTooLargeError,
        ) as exc:
            output.unlink(missing_ok=True)
            raise ToolkitError(
                "jpg_conversion_failed", "No se pudo crear un PDF con las imágenes JPG."
            ) from exc
    context.report(95)
    return output
