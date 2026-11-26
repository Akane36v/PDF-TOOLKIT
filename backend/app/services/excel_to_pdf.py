from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from zipfile import BadZipFile, ZipFile

from lxml import etree

from app.core.errors import ToolkitError
from app.core.libreoffice import office_workspace
from app.core.workers import JobContext
from app.schemas.tools import ExcelToPdfOptions

AFTER_PAGE_SETUP = frozenset(
    {
        "headerFooter",
        "rowBreaks",
        "colBreaks",
        "customProperties",
        "cellWatches",
        "ignoredErrors",
        "smartTags",
        "drawing",
        "legacyDrawing",
        "legacyDrawingHF",
        "picture",
        "oleObjects",
        "controls",
        "webPublishItems",
        "tableParts",
        "extLst",
    }
)


def set_sheet_layout(xml: bytes, options: ExcelToPdfOptions) -> bytes:
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    sheet = etree.fromstring(xml, parser)
    tag = etree.QName(sheet)
    if tag.localname != "worksheet" or tag.namespace is None:
        return xml
    prefix = f"{{{tag.namespace}}}"
    setup = sheet.find(f"{prefix}pageSetup")
    if setup is None:
        setup = etree.Element(f"{prefix}pageSetup")
        index = next(
            (
                index
                for index, element in enumerate(sheet)
                if isinstance(element.tag, str)
                and etree.QName(element).localname in AFTER_PAGE_SETUP
            ),
            len(sheet),
        )
        sheet.insert(index, setup)
    if options.orientation is not None:
        setup.set("orientation", options.orientation.value)

    if options.fit_to_width:
        properties = sheet.find(f"{prefix}sheetPr")
        if properties is None:
            properties = etree.Element(f"{prefix}sheetPr")
            sheet.insert(0, properties)
        page_properties = properties.find(f"{prefix}pageSetUpPr")
        if page_properties is None:
            page_properties = etree.SubElement(properties, f"{prefix}pageSetUpPr")
        page_properties.set("fitToPage", "1")
        setup.set("fitToWidth", "1")
        setup.set("fitToHeight", "0")
        setup.attrib.pop("scale", None)
    return etree.tostring(sheet, encoding="UTF-8", xml_declaration=True)


def copy_with_layout(
    source: Path, destination: Path, options: ExcelToPdfOptions
) -> None:
    try:
        with ZipFile(source) as workbook, ZipFile(destination, "x") as updated:
            for entry in workbook.infolist():
                member = PurePosixPath(entry.filename)
                if (
                    member.parent.as_posix() == "xl/worksheets"
                    and member.suffix == ".xml"
                ):
                    updated.writestr(
                        entry, set_sheet_layout(workbook.read(entry), options)
                    )
                else:
                    with (
                        workbook.open(entry) as contents,
                        updated.open(entry, "w") as target,
                    ):
                        copyfileobj(contents, target)
    except (OSError, BadZipFile, etree.XMLSyntaxError) as exc:
        raise ToolkitError(
            "invalid_workbook",
            "No se pudo ajustar la configuración de impresión de Excel.",
        ) from exc


def excel_to_pdf(context: JobContext, options: ExcelToPdfOptions) -> Path:
    context.report(10)
    with office_workspace(context) as office:
        source = context.files[0]
        if options.orientation is not None or options.fit_to_width:
            if source.suffix == ".xls":
                source = office.convert(source, "xlsx:Calc MS Excel 2007 XML")
            adjusted = office.workspace / "print-layout.xlsx"
            copy_with_layout(source, adjusted, options)
            source = adjusted
            context.report(45)
        output = office.to_pdf(
            source, "calc_pdf_Export", context.directory / "excel-a-pdf.pdf"
        )
    context.report(95)
    return output
