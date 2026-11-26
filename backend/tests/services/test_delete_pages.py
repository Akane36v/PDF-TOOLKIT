import pymupdf
import pytest

from app.core.errors import ToolkitError
from app.schemas.tools import DeletePagesOptions
from app.services.delete_pages import delete_pages


def test_delete_pages_keeps_remaining_order(make_pdf, job_context) -> None:
    source = make_pdf("original.pdf", ["One", "Two", "Three", "Four"])
    original = source.read_bytes()
    output = delete_pages(job_context(source), DeletePagesOptions(pages=[4, 2]))
    with pymupdf.open(output) as document:
        assert [page.get_text().strip() for page in document] == ["One", "Three"]
    assert source.read_bytes() == original


@pytest.mark.parametrize(
    ("pages", "code"),
    [
        ([1, 1], "duplicate_pages"),
        ([3], "page_out_of_bounds"),
        ([1, 2], "all_pages_selected"),
    ],
)
def test_delete_pages_invalid_selection(make_pdf, job_context, pages, code) -> None:
    source = make_pdf("original.pdf", ["One", "Two"])
    with pytest.raises(ToolkitError) as error:
        delete_pages(job_context(source), DeletePagesOptions(pages=pages))
    assert error.value.code == code
