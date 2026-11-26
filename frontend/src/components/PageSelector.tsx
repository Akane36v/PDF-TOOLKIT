import type { PDFDocumentProxy } from "pdfjs-dist";
import { PdfPreview } from "./PdfPreview";

export function PageSelector({
  pdf,
  pages,
  disabled,
  onChange,
}: {
  pdf: PDFDocumentProxy;
  pages: number[];
  disabled: boolean;
  onChange: (pages: number[]) => void;
}) {
  return (
    <PdfPreview
      pdf={pdf}
      selection={{
        pages,
        disabled,
        onToggle(page) {
          onChange(
            pages.includes(page)
              ? pages.filter((number) => number !== page)
              : [...pages, page].sort((a, b) => a - b),
          );
        },
      }}
    />
  );
}
