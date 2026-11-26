from app.routers.uploads import tool_router
from app.schemas.tools import CropOptions
from app.services.crop_pdf import crop_pdf

router = tool_router("crop-pdf", CropOptions, crop_pdf, isolated=True)
