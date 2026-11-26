from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from app.core.errors import ToolkitError


class ToolOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MergeOptions(ToolOptions):
    rotations: list[Literal[0, 90, 180, 270]] | None = None


class SplitMode(StrEnum):
    RANGES = "ranges"
    EXTRACT = "extract"
    EACH_PAGE = "each_page"


class SplitOptions(ToolOptions):
    mode: SplitMode
    ranges: str | None = Field(default=None, max_length=16_384)
    pages: list[StrictInt] | None = None

    @model_validator(mode="after")
    def validate_selection(self) -> "SplitOptions":
        if self.mode is SplitMode.RANGES and not (self.ranges and self.ranges.strip()):
            raise ToolkitError("missing_ranges", "Escribe uno o más rangos de páginas.")
        if self.mode is SplitMode.EXTRACT and not self.pages:
            raise ToolkitError("missing_pages", "Selecciona al menos una página.")
        if (self.mode is not SplitMode.RANGES and self.ranges is not None) or (
            self.mode is not SplitMode.EXTRACT and self.pages is not None
        ):
            raise ToolkitError(
                "unexpected_selection", "La selección no coincide con el modo."
            )
        return self


class CompressionLevel(StrEnum):
    LOW = "low"
    RECOMMENDED = "recommended"
    EXTREME = "extreme"


class CompressOptions(ToolOptions):
    level: CompressionLevel = CompressionLevel.RECOMMENDED


class PowerPointMode(StrEnum):
    IMAGE = "image"
    EDITABLE = "editable"


class PdfToPowerPointOptions(ToolOptions):
    mode: PowerPointMode = PowerPointMode.IMAGE


class JpgMode(StrEnum):
    PAGES = "pages"
    EMBEDDED = "embedded"


class PdfToJpgOptions(ToolOptions):
    mode: JpgMode = JpgMode.PAGES
    dpi: StrictInt = Field(default=150, ge=36, le=600)


class PageOrientation(StrEnum):
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class ExcelToPdfOptions(ToolOptions):
    orientation: PageOrientation | None = None
    fit_to_width: bool = False


class JpgPaperSize(StrEnum):
    A4 = "a4"
    LETTER = "letter"
    FIT = "fit"


class JpgToPdfOptions(ToolOptions):
    page_size: JpgPaperSize = JpgPaperSize.A4
    orientation: PageOrientation | None = None
    margin_mm: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)


class OcrOptions(ToolOptions):
    languages: str = Field(
        default="spa+eng",
        pattern=r"^[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*$",
        max_length=128,
    )


class CropMode(StrEnum):
    MANUAL = "manual"
    AUTO = "auto"


class CropArea(ToolOptions):
    left: float = Field(ge=0, lt=1)
    top: float = Field(ge=0, lt=1)
    right: float = Field(gt=0, le=1)
    bottom: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def validate_area(self) -> "CropArea":
        if self.left >= self.right or self.top >= self.bottom:
            raise ToolkitError(
                "invalid_crop_area", "Selecciona un área de recorte válida."
            )
        return self


class CropOptions(ToolOptions):
    mode: CropMode = CropMode.AUTO
    page: StrictInt | None = Field(default=None, ge=1)
    area: CropArea | None = None

    @model_validator(mode="after")
    def validate_selection(self) -> "CropOptions":
        if (self.mode is CropMode.MANUAL) != (self.area is not None):
            raise ToolkitError(
                "invalid_crop_area",
                "El recorte manual requiere el área visible seleccionada.",
            )
        return self


class DeletePagesOptions(ToolOptions):
    pages: list[StrictInt] = Field(min_length=1)
