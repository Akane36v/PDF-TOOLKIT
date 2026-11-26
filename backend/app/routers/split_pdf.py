from app.routers.uploads import tool_router
from app.schemas.tools import SplitOptions
from app.services.split_pdf import split_pdf

router = tool_router("split-pdf", SplitOptions, split_pdf)
