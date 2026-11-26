import type { PDFDocumentProxy } from "pdfjs-dist";
import { useRef, useState, type PointerEvent } from "react";
import { PageNavigation, PdfCanvas } from "./PdfPreview";

export interface CropArea {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

type Point = { x: number; y: number };

function pointAt(event: PointerEvent<HTMLDivElement>): Point {
  const bounds = event.currentTarget.getBoundingClientRect();
  return {
    x: Math.max(0, Math.min(1, (event.clientX - bounds.left) / bounds.width)),
    y: Math.max(0, Math.min(1, (event.clientY - bounds.top) / bounds.height)),
  };
}

function rectangle(start: Point, end: Point): CropArea {
  return {
    left: Math.min(start.x, end.x),
    top: Math.min(start.y, end.y),
    right: Math.max(start.x, end.x),
    bottom: Math.max(start.y, end.y),
  };
}

export function CropCanvas({
  pdf,
  page,
  onPage,
  area,
  onArea,
  disabled,
}: {
  pdf: PDFDocumentProxy;
  page: number;
  onPage: (page: number) => void;
  area?: CropArea;
  onArea: (value: CropArea) => void;
  disabled: boolean;
}) {
  const anchor = useRef<{ point: Point; pointerId: number }>();
  const [draft, setDraft] = useState<CropArea>();
  const visible = draft ?? area;

  function end(event: PointerEvent<HTMLDivElement>, commit: boolean) {
    if (anchor.current?.pointerId !== event.pointerId) return;
    const next = rectangle(anchor.current.point, pointAt(event));
    anchor.current = undefined;
    setDraft(undefined);
    if (commit && next.right > next.left && next.bottom > next.top)
      onArea(next);
  }

  return (
    <section className="preview-section" aria-label="Vista previa de recorte">
      <div className="preview-heading">
        <div>
          <h3>Vista previa</h3>
          {area && <p>Arrastra sobre la página para marcar el área visible.</p>}
        </div>
        <PageNavigation
          page={page}
          total={pdf.numPages}
          onChange={onPage}
          disabled={disabled}
        />
      </div>
      <div className="crop-stage">
        <div className="crop-frame">
          <PdfCanvas
            key={page}
            pdf={pdf}
            page={page}
            maxWidth={570}
            maxHeight={620}
          />
          {area && visible && (
            <div
              className={`crop-overlay${disabled ? " crop-overlay-disabled" : ""}`}
              aria-hidden="true"
              onPointerDown={(event) => {
                if (disabled || event.button !== 0) return;
                const point = pointAt(event);
                anchor.current = { point, pointerId: event.pointerId };
                event.currentTarget.setPointerCapture(event.pointerId);
                setDraft(rectangle(point, point));
              }}
              onPointerMove={(event) => {
                if (anchor.current?.pointerId === event.pointerId)
                  setDraft(rectangle(anchor.current.point, pointAt(event)));
              }}
              onPointerUp={(event) => end(event, !disabled)}
              onPointerCancel={(event) => end(event, false)}
            >
              <div
                className="crop-selection"
                style={{
                  left: `${visible.left * 100}%`,
                  top: `${visible.top * 100}%`,
                  width: `${Math.max(0, visible.right - visible.left) * 100}%`,
                  height: `${Math.max(0, visible.bottom - visible.top) * 100}%`,
                }}
              >
                <i />
                <i />
                <i />
                <i />
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
