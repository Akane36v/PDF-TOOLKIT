from zipfile import ZipFile

import pymupdf
import pytest

from app.core.errors import ToolkitError
from app.schemas.tools import SplitMode, SplitOptions
from app.services.split_pdf import split_pdf


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        (
            SplitOptions(mode=SplitMode.RANGES, ranges="1 - 2, 4"),
            [["One", "Two"], ["Four"]],
        ),
        (SplitOptions(mode=SplitMode.EXTRACT, pages=[3, 1]), [["Three", "One"]]),
        (
            SplitOptions(mode=SplitMode.EACH_PAGE),
            [["One"], ["Two"], ["Three"], ["Four"]],
        ),
        (SplitOptions(mode=SplitMode.RANGES, ranges="2-3"), [["Two", "Three"]]),
    ],
)
def test_split_modes(make_pdf, job_context, options, expected) -> None:
    original = make_pdf("source.pdf", ["One", "Two", "Three", "Four"])
    output = split_pdf(job_context(original), options)
    assert output.suffix == (".zip" if len(expected) > 1 else ".pdf")
    if output.suffix == ".zip":
        with ZipFile(output) as archive:
            assert archive.namelist() == [
                f"parte-{n:04d}.pdf" for n in range(1, len(expected) + 1)
            ]
            documents = [archive.read(entry) for entry in archive.namelist()]
    else:
        documents = [output.read_bytes()]

    actual = []
    for data in documents:
        with pymupdf.open(stream=data, filetype="pdf") as result:
            actual.append([page.get_text().strip() for page in result])
    assert actual == expected


def test_each_page_returns_zip_even_with_one_page(make_pdf, job_context) -> None:
    original = make_pdf("source.pdf", ["One"])
    result = split_pdf(job_context(original), SplitOptions(mode=SplitMode.EACH_PAGE))
    with ZipFile(result) as archive:
        assert archive.namelist() == ["parte-0001.pdf"]


@pytest.mark.parametrize(
    ("ranges", "code"),
    [
        ("2-1", "page_out_of_bounds"),
        ("0", "page_out_of_bounds"),
        ("1-3", "page_out_of_bounds"),
        ("1,", "invalid_page_range"),
    ],
)
def test_invalid_ranges(make_pdf, job_context, ranges, code) -> None:
    source = make_pdf("source.pdf", ["One", "Two"])
    with pytest.raises(ToolkitError) as error:
        split_pdf(
            job_context(source), SplitOptions(mode=SplitMode.RANGES, ranges=ranges)
        )
    assert error.value.code == code
