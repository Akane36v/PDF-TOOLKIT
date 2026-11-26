from app.routers.uploads import tool_router
from app.schemas.tools import ToolOptions
from app.services.pdf_to_markdown import pdf_to_markdown

router = tool_router("pdf-to-markdown", ToolOptions, pdf_to_markdown, isolated=True)
