import ntpath
import re
import unicodedata
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from enum import StrEnum
from pathlib import Path
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

import olefile
import pikepdf
from starlette.datastructures import UploadFile

from app.core.errors import ToolkitError

PDF_HEADER = re.compile(rb"%PDF-\d\.\d(?:\r|\n)")
CHUNK_BYTES = 1024 * 1024
OLE_HEADER = bytes.fromhex("d0 cf 11 e0 a1 b1 1a e1")


class UploadKind(StrEnum):
    PDF = "PDF"
    JPEG = "JPEG"
    WORD = "Word (.doc o .docx)"
    POWERPOINT = "PowerPoint (.ppt o .pptx)"
    EXCEL = "Excel (.xls o .xlsx)"


OFFICE_FORMATS = {
    UploadKind.WORD: (
        ".doc",
        ("WordDocument",),
        "word/document.xml",
        "wordprocessingml.document",
    ),
    UploadKind.POWERPOINT: (
        ".ppt",
        ("PowerPoint Document",),
        "ppt/presentation.xml",
        "presentationml.presentation",
    ),
    UploadKind.EXCEL: (
        ".xls",
        ("Workbook", "Book"),
        "xl/workbook.xml",
        "spreadsheetml.sheet",
    ),
}


def safe_stem(filename: str | None) -> str:
    stem = Path(ntpath.basename(filename or "document")).stem
    ascii_stem = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", ascii_stem).strip("-_")[:80] or "document"


def office_extension(path: Path, header: bytes, kind: UploadKind) -> str | None:
    legacy_ext, streams, main_part, subtype = OFFICE_FORMATS[kind]
    try:
        if header.startswith(OLE_HEADER):
            with olefile.OleFileIO(path) as container:
                if container.exists("EncryptedPackage") and container.exists(
                    "EncryptionInfo"
                ):
                    raise ToolkitError(
                        "password_protected",
                        "El archivo de Office está protegido con contraseña.",
                    )
                if any(container.exists(stream) for stream in streams):
                    return legacy_ext
        elif header.startswith(b"PK\x03\x04"):
            with ZipFile(path) as container:
                info = container.getinfo("[Content_Types].xml")
                if info.file_size > CHUNK_BYTES:
                    raise ToolkitError(
                        "invalid_office_file",
                        "Los metadatos del archivo de Office son inválidos.",
                    )
                if info.flag_bits & 1:
                    raise ToolkitError(
                        "password_protected",
                        "El archivo de Office está protegido con contraseña.",
                    )
                root = ElementTree.fromstring(container.read(info))
                expected = (
                    f"application/vnd.openxmlformats-officedocument.{subtype}.main+xml"
                )
                for entry in root.findall(
                    "{http://schemas.openxmlformats.org/package/2006/content-types}Override"
                ):
                    if (
                        entry.get("PartName") == f"/{main_part}"
                        and entry.get("ContentType") == expected
                    ):
                        if main_part in container.namelist():
                            return legacy_ext + "x"
    except (OSError, ValueError, BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise ToolkitError(
            "invalid_office_file",
            "El archivo de Office está dañado o no se puede leer.",
        ) from exc
    return None


def has_expected_header(header: bytes, kind: UploadKind) -> bool:
    if kind is UploadKind.PDF:
        return PDF_HEADER.match(header) is not None
    if kind is UploadKind.JPEG:
        return header.startswith(b"\xff\xd8\xff")
    return header.startswith((OLE_HEADER, b"PK\x03\x04"))


def save_uploads(
    uploads: Sequence[UploadFile], directory: Path, max_bytes: int, kind: UploadKind
) -> tuple[Path, ...]:
    total = 0
    paths = []
    for index, upload in enumerate(uploads, start=1):
        upload.file.seek(0)
        header = upload.file.read(32)
        if not has_expected_header(header, kind):
            raise ToolkitError(
                "invalid_file_type", f"Selecciona un archivo de tipo {kind}.", 415
            )
        upload.file.seek(0)
        ext = {UploadKind.PDF: ".pdf", UploadKind.JPEG: ".jpg"}.get(kind)
        path = directory / f"{index:03d}-{safe_stem(upload.filename)}{ext or '.upload'}"
        with path.open("xb") as destination:
            while chunk := upload.file.read(CHUNK_BYTES):
                total += len(chunk)
                if total > max_bytes:
                    raise ToolkitError(
                        "upload_too_large", "Se excedió el límite de carga.", 413
                    )
                destination.write(chunk)
        if ext is None:
            ext = office_extension(path, header, kind)
            if ext is None:
                raise ToolkitError(
                    "invalid_file_type", f"Selecciona un archivo de tipo {kind}.", 415
                )
            path = path.rename(path.with_suffix(ext))
        paths.append(path)
    return tuple(paths)


@contextmanager
def open_pdf(path: Path) -> Iterator[pikepdf.Pdf]:
    try:
        document = pikepdf.Pdf.open(path)
    except pikepdf.PasswordError as exc:
        raise ToolkitError(
            "password_protected", "El PDF está protegido con contraseña."
        ) from exc
    except pikepdf.PdfError as exc:
        raise ToolkitError(
            "invalid_pdf", "El PDF está dañado o no se puede leer."
        ) from exc

    with document:
        if document.is_encrypted:
            raise ToolkitError(
                "password_protected", "El PDF está protegido con contraseña."
            )
        try:
            page_count = len(document.pages)
        except pikepdf.PdfError as exc:
            raise ToolkitError(
                "invalid_pdf", "El PDF está dañado o no se puede leer."
            ) from exc
        if not page_count:
            raise ToolkitError("empty_pdf", "El PDF no contiene páginas.")
        yield document
