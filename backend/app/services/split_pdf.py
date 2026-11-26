import re
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

import pikepdf

from app.core.archives import write_zip
from app.core.errors import ToolkitError
from app.core.jobs import JobContext
from app.core.validation import open_pdf
from app.schemas.tools import SplitMode, SplitOptions

INTERVAL = re.compile(r"([0-9]{1,9})(?:\s*-\s*([0-9]{1,9}))?")


def page_groups(options: SplitOptions, page_count: int) -> list[Sequence[int]]:
    if options.mode is SplitMode.EACH_PAGE:
        return [range(index, index + 1) for index in range(page_count)]
    if options.mode is SplitMode.EXTRACT:
        pages = options.pages or []
        if any(page < 1 or page > page_count for page in pages):
            raise ToolkitError(
                "page_out_of_bounds", f"El PDF tiene {page_count} páginas."
            )
        if len(set(pages)) != len(pages):
            raise ToolkitError(
                "duplicate_pages", "Selecciona cada página una sola vez."
            )
        return [[page - 1 for page in pages]]

    groups: list[Sequence[int]] = []
    for token in (options.ranges or "").split(","):
        match = INTERVAL.fullmatch(token.strip())
        if not match:
            raise ToolkitError("invalid_page_range", "Usa rangos como 1-3,5,8-10.")
        first = int(match[1])
        last = int(match[2]) if match[2] else first
        if not 1 <= first <= last <= page_count:
            raise ToolkitError(
                "page_out_of_bounds", f"El PDF tiene {page_count} páginas."
            )
        groups.append(range(first - 1, last))
    return groups


def write_selection(
    source: pikepdf.Pdf, pages: Sequence[int], destination: Path
) -> None:
    with pikepdf.Pdf.new() as result:
        result.add_pages_from(source, pages=pages)
        result.save(destination, min_version=source.pdf_version)


def split_pdf(context: JobContext, options: SplitOptions) -> Path:
    with open_pdf(context.files[0]) as source:
        groups = page_groups(options, len(source.pages))
        if options.mode is not SplitMode.EACH_PAGE and len(groups) == 1:
            destination = context.directory / "paginas-extraidas.pdf"
            write_selection(source, groups[0], destination)
            context.report(95)
            return destination

        destination = context.directory / "pdf-dividido.zip"
        with TemporaryDirectory(prefix="pages-", dir=context.directory) as work:
            parts: list[Path] = []
            width = max(4, len(str(len(groups))))
            for index, pages in enumerate(groups, start=1):
                part = Path(work) / f"parte-{index:0{width}d}.pdf"
                write_selection(source, pages, part)
                parts.append(part)
                context.report(index * 90 // len(groups))
            write_zip(destination, parts)
    return destination
