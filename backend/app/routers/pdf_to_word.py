from app.routers.uploads import tool_router
from app.schemas.tools import ToolOptions
from app.services.pdf_to_word import pdf_to_word

router = tool_router("pdf-to-word", ToolOptions, pdf_to_word, isolated=True)
