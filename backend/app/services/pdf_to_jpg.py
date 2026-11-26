from hashlib import sha256
from io import BytesIO
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf
from PIL import Image, ImageChops

from app.core.archives import write_zip
from app.core.errors import ToolkitError
from app.core.validation import open_pdf
from app.core.workers import JobContext
from app.schemas.tools import JpgMode, PdfToJpgOptions

MAX_PIXELS = 50_000_000


def render_page(page: pymupdf.Page, dpi: int, path: Path) -> None:
    width = ceil(page.rect.width * dpi / 72)
    height = ceil(page.rect.height * dpi / 72)
    if width * height > MAX_PIXELS:
        raise ToolkitError(
            "page_render_too_large",
            f"Reduce la resolución para convertir la página {page.number + 1}.",
        )
    pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False)
    pixmap.save(path, output="jpeg", jpg_quality=90)


def save_embedded_image(data: bytes, mask: bytes | None, path: Path) -> None:
    with Image.open(BytesIO(data)) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ToolkitError(
                "image_too_large", "Una imagen incrustada es demasiado grande."
            )
        if image.format == "JPEG" and image.mode in {"L", "RGB"} and not mask:
            path.write_bytes(data)
            return

        with (
            image.convert("RGBA") as rgba,
            Image.new("RGB", image.size, "white") as background,
        ):
            alpha = rgba.getchannel("A")
            if mask:
                with Image.open(BytesIO(mask)) as mask_image:
                    coverage = mask_image.convert("L").resize(
                        rgba.size, Image.Resampling.BILINEAR
                    )
                    alpha = ImageChops.multiply(alpha, coverage)
            background.paste(rgba, mask=alpha)
            background.save(path, format="JPEG", quality=90)


def pdf_to_jpg(context: JobContext, options: PdfToJpgOptions) -> Path:
    source = context.files[0]
    with open_pdf(source):
        pass

    destination = context.directory / "pdf-a-jpg.zip"
    with (
        pymupdf.open(source) as document,
        TemporaryDirectory(prefix="jpg-", dir=context.directory) as folder,
    ):
        directory = Path(folder)
        files: list[Path] = []
        seen: set[tuple[bytes, bytes | None]] = set()
        for page in document:
            if options.mode is JpgMode.PAGES:
                path = directory / f"pagina-{page.number + 1:04d}.jpg"
                render_page(page, options.dpi, path)
                files.append(path)
            else:
                contents = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_IMAGES)
                for block in contents["blocks"]:
                    if block["type"] != 1:
                        continue
                    raw = block["image"]
                    mask = block.get("mask")
                    key = (
                        sha256(raw).digest(),
                        sha256(mask).digest() if mask else None,
                    )
                    if key in seen:
                        continue
                    seen.add(key)
                    path = directory / f"imagen-{len(files) + 1:04d}.jpg"
                    try:
                        save_embedded_image(raw, mask, path)
                    except (OSError, ValueError, Image.DecompressionBombError) as exc:
                        raise ToolkitError(
                            "invalid_embedded_image",
                            f"No se pudo leer una imagen incrustada de la página {page.number + 1}.",
                        ) from exc
                    files.append(path)
            context.report((page.number + 1) * 90 // len(document))

        if not files:
            raise ToolkitError("no_images", "El PDF no contiene imágenes incrustadas.")
        write_zip(destination, files)
    context.report(95)
    return destination
