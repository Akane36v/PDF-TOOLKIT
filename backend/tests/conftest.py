import time
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any, Protocol

import pikepdf
import pymupdf
import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.util import Inches

from app.config import Settings
from app.core.jobs import JobContext


class PdfFactory(Protocol):
    def __call__(
        self,
        name: str,
        pages: list[str],
        *,
        rotation: int = 0,
        padding: int = 0,
        encrypted: bool = False,
    ) -> Path: ...


@pytest.fixture
def make_pdf(tmp_path: Path) -> PdfFactory:
    def create(
        name: str,
        pages: list[str],
        *,
        rotation: int = 0,
        padding: int = 0,
        encrypted: bool = False,
    ) -> Path:
        path = tmp_path / name
        with pikepdf.Pdf.new() as pdf:
            font = pdf.make_indirect(
                pikepdf.Dictionary(
                    Type=pikepdf.Name.Font,
                    Subtype=pikepdf.Name.Type1,
                    BaseFont=pikepdf.Name.Helvetica,
                )
            )
            for label in pages:
                page = pdf.add_blank_page(page_size=(320, 180))
                page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
                content = f"BT /F1 26 Tf 36 90 Td ({label}) Tj ET\n".encode("ascii")
                page.Contents = pdf.make_stream(content + b"%" + b" " * padding + b"\n")
                if rotation:
                    page.rotate(rotation, relative=True)
            encryption = (
                pikepdf.Encryption(owner="owner", user="secret", R=6)
                if encrypted
                else None
            )
            pdf.save(path, compress_streams=not padding, encryption=encryption)
        return path

    return create


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        temp_dir=tmp_path / "jobs",
        frontend_dist=tmp_path / "dist",
        ghostscript=None,
    )


@pytest.fixture
def job_context(tmp_path: Path, settings: Settings) -> Callable[..., JobContext]:
    directory = tmp_path / "output"
    directory.mkdir()

    def create(
        *files: Path, report: Callable[[int], None] = lambda _value: None
    ) -> JobContext:
        staged = []
        for path in files:
            copy = directory / path.name
            copy.write_bytes(path.read_bytes())
            staged.append(copy)
        return JobContext(directory, tuple(staged), settings, report)

    return create


@pytest.fixture
def wait_for_job() -> Callable[[TestClient, str], dict[str, Any]]:
    def wait(client: TestClient, job_id: str) -> dict[str, Any]:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            result = client.get(f"/api/jobs/{job_id}")
            assert result.status_code == 200, result.text
            body = result.json()
            if body["status"] in {"done", "error"}:
                return body
            time.sleep(0.02)
        pytest.fail(f"Job {job_id} did not reach a terminal state")

    return wait


@pytest.fixture
def structured_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "structured.pdf"
    with pymupdf.open() as document:
        page = document.new_page(width=370, height=500)
        page.insert_text((36, 48), "Resumen", fontsize=26, fontname="hebo")
        page.insert_text(
            (36, 78), "Este documento presenta dos tablas de ejemplo.", fontsize=12
        )
        page.insert_text((36, 100), "Consulta", fontsize=12)
        link = page.search_for("Consulta")[0]
        page.insert_link(
            {
                "kind": pymupdf.LINK_URI,
                "from": link,
                "uri": "https://example.com/reference",
            }
        )
        page.insert_text((36, 125), "- Primera tarea", fontsize=12)
        page.insert_text((36, 145), "- Segunda tarea", fontsize=12)
        for table_top, rows in (
            (185, (("Clave", "Valor"), ("0017", "=1+1"))),
            (300, (("Ciudad", "País"), ("Monterrey", "México"))),
        ):
            for y in (table_top, table_top + 28, table_top + 56):
                page.draw_line((36, y), (332, y), width=1)
            for x in (36, 184, 332):
                page.draw_line((x, table_top), (x, table_top + 56), width=1)
            for row, values in enumerate(rows):
                for column, value in enumerate(values):
                    page.insert_text(
                        (44 + column * 148, table_top + 18 + row * 28),
                        value,
                        fontsize=12,
                    )
        document.save(path)
    return path


@pytest.fixture
def illustrated_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "illustrated.pdf"
    image_data = BytesIO()
    with Image.new("RGBA", (48, 32)) as image:
        ImageDraw.Draw(image).rectangle((8, 8, 39, 23), fill=(230, 25, 25, 255))
        image.save(image_data, format="PNG")

    with pymupdf.open() as document:
        cover = document.new_page(width=320, height=180)
        cover.insert_text((30, 80), "Editable heading", fontsize=21, fontname="hebo")
        cover.draw_rect((240, 20, 280, 50), color=None, fill=(1, 0, 0))
        scan = document.new_page(width=180, height=320)
        xref = scan.insert_image(
            pymupdf.Rect(30, 50, 150, 130), stream=image_data.getvalue()
        )
        repeated = document.new_page(width=320, height=180)
        repeated.insert_image(pymupdf.Rect(30, 40, 150, 120), xref=xref)
        document.save(path)
    return path


@pytest.fixture
def office_sources(tmp_path: Path) -> dict[str, Path]:
    docx = tmp_path / "source-word.docx"
    word = Document()
    word.add_paragraph("Local Word conversion")
    word.save(docx)

    pptx = tmp_path / "source-powerpoint.pptx"
    deck = Presentation()
    for text in ("First slide", "Second slide"):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
        box.text_frame.text = text
    deck.save(pptx)

    xlsx = tmp_path / "source-excel.xlsx"
    book = Workbook()
    sheet = book.active
    sheet.append([f"Column {index:02d}" for index in range(1, 25)])
    sheet["X2"] = "Last column"
    book.save(xlsx)
    book.close()
    return {"word": docx, "powerpoint": pptx, "excel": xlsx}


@pytest.fixture
def jpeg_sources(tmp_path: Path) -> tuple[Path, Path]:
    red = tmp_path / "red.jpg"
    blue = tmp_path / "blue.jpg"
    with Image.new("RGB", (240, 120), "red") as image:
        image.save(red, dpi=(120, 120))
    with Image.new("RGB", (180, 90), "blue") as image:
        exif = image.getexif()
        exif[274] = 6
        image.save(blue, dpi=(90, 90), exif=exif)
    return red, blue


@pytest.fixture
def scan_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "scan.pdf"
    with pymupdf.open() as original, pymupdf.open() as scan:
        text = original.new_page(width=410, height=270)
        text.insert_text((36, 90), "Local OCR sample", fontsize=32, fontname="hebo")
        text.insert_text((36, 155), "Texto de prueba", fontsize=32, fontname="hebo")
        bitmap = text.get_pixmap(dpi=200)
        page = scan.new_page(width=410, height=270)
        page.insert_image(page.rect, pixmap=bitmap)
        selectable = scan.new_page(width=410, height=270)
        selectable.insert_text((36, 90), "Existing selectable text", fontsize=24)
        scan.save(path)
    return path
