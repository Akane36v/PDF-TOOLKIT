from app.routers.uploads import tool_router
from app.schemas.tools import MergeOptions
from app.services.merge_pdf import merge_pdf

router = tool_router("merge-pdf", MergeOptions, merge_pdf, min_files=2, max_files=None)
