import pymupdf
import pytest

from app.core.errors import ToolkitError
from app.schemas.tools import MergeOptions
from app.services.merge_pdf import merge_pdf


def test_merge_keeps_file_order_and_rotates_relative_to_original(
    make_pdf, job_context
) -> None:
    first = make_pdf("first.pdf", ["One", "Two"], rotation=90)
    second = make_pdf("second.pdf", ["Three"])
    progress = []
    output = merge_pdf(
        job_context(second, first, report=progress.append),
        MergeOptions(rotations=[0, 90]),
    )

    with pymupdf.open(output) as result:
        assert [page.get_text().strip() for page in result] == ["Three", "One", "Two"]
        assert [page.rotation for page in result] == [0, 180, 180]
    assert progress == [45, 90]


def test_rotations_must_match_file_count(make_pdf, job_context) -> None:
    first = make_pdf("first.pdf", ["One"])
    second = make_pdf("second.pdf", ["Two"])
    with pytest.raises(ToolkitError, match="rotación") as error:
        merge_pdf(job_context(first, second), MergeOptions(rotations=[90]))
    assert error.value.code == "invalid_rotations"
