from app.routers.uploads import tool_router
from app.schemas.tools import DeletePagesOptions
from app.services.delete_pages import delete_pages

router = tool_router("delete-pages", DeletePagesOptions, delete_pages)
