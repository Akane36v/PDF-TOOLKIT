import { Check, ChevronLeft, ChevronRight } from "lucide-react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { useEffect, useRef, useState } from "react";

interface CanvasProps {
  pdf: PDFDocumentProxy;
  page: number;
  rotation?: number;
  maxWidth: number;
  maxHeight: number;
}

export function PdfCanvas({
  pdf,
  page,
  rotation = 0,
  maxWidth,
  maxHeight,
}: CanvasProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [rendered, setRendered] = useState<{
    pdf: PDFDocumentProxy;
    page: number;
    rotation: number;
    error: boolean;
  } | null>(null);
  const current =
    rendered?.pdf === pdf &&
    rendered.page === page &&
    rendered.rotation === rotation
      ? rendered
      : null;
  useEffect(() => {
    const element = canvas.current;
    if (!element) return;
    let stopped = false;
    let task: RenderTask | undefined;

    async function render(target: HTMLCanvasElement) {
      try {
        const source = await pdf.getPage(page);
        if (stopped) return;
        const angle = (source.rotate + rotation) % 360;
        const natural = source.getViewport({ scale: 1, rotation: angle });
        const scale = Math.min(
          maxWidth / natural.width,
          maxHeight / natural.height,
        );
        const viewport = source.getViewport({ scale, rotation: angle });
        const density = Math.min(window.devicePixelRatio || 1, 2);
        target.style.width = `${viewport.width}px`;
        target.width = Math.ceil(viewport.width * density);
        target.height = Math.ceil(viewport.height * density);
        task = source.render({
          canvas: target,
          viewport,
          transform: [density, 0, 0, density, 0, 0],
        });
        await task.promise;
        if (!stopped) setRendered({ pdf, page, rotation, error: false });
      } catch {
        if (!stopped) setRendered({ pdf, page, rotation, error: true });
      }
    }

    void render(element);
    return () => {
      stopped = true;
      task?.cancel();
    };
  }, [pdf, page, rotation, maxWidth, maxHeight]);

  return (
    <>
      <canvas
        ref={canvas}
        className={`pdf-canvas${current && !current.error ? "" : " hidden"}`}
        aria-label={`Vista previa de la página ${page}`}
      />
      {(!current || current.error) && (
        <span className="canvas-placeholder">
          {current?.error ? "Vista previa no disponible" : "Cargando…"}
        </span>
      )}
    </>
  );
}

export function PageNavigation({
  page,
  total,
  onChange,
  disabled = false,
}: {
  page: number;
  total: number;
  onChange: (page: number) => void;
  disabled?: boolean;
}) {
  return (
    <div className="page-navigation" aria-label="Navegación de páginas">
      <button
        type="button"
        className="icon-button"
        disabled={disabled || page <= 1}
        aria-label="Página anterior"
        onClick={() => onChange(page - 1)}
      >
        <ChevronLeft size={18} aria-hidden="true" />
      </button>
      <span aria-live="polite">
        {page} de {total}
      </span>
      <button
        type="button"
        className="icon-button"
        disabled={disabled || page >= total}
        aria-label="Página siguiente"
        onClick={() => onChange(page + 1)}
      >
        <ChevronRight size={18} aria-hidden="true" />
      </button>
    </div>
  );
}

const PREVIEW_SIZE = 8;

interface PreviewProps {
  pdf: PDFDocumentProxy;
  rotation?: number;
  title?: string;
  selection?: {
    pages: number[];
    onToggle: (page: number) => void;
    disabled?: boolean;
  };
}

export function PdfPreview({
  pdf,
  rotation,
  selection,
  title = "Vista previa",
}: PreviewProps) {
  const [group, setGroup] = useState(1);
  const groups = Math.ceil(pdf.numPages / PREVIEW_SIZE);
  const first = (Math.min(group, groups) - 1) * PREVIEW_SIZE + 1;
  const pages = Array.from(
    { length: Math.min(PREVIEW_SIZE, pdf.numPages - first + 1) },
    (_, index) => first + index,
  );

  return (
    <section
      className="preview-section"
      aria-label={selection ? "Selección de páginas" : "Miniaturas del PDF"}
    >
      <div className="preview-heading">
        <div>
          <h3>{selection ? "Selecciona las páginas" : title}</h3>
          <p>
            {selection
              ? `${selection.pages.length} seleccionadas de ${pdf.numPages}`
              : `${pdf.numPages} ${pdf.numPages === 1 ? "página" : "páginas"}`}
          </p>
        </div>
        {groups > 1 && (
          <PageNavigation page={group} total={groups} onChange={setGroup} />
        )}
      </div>
      <div className="thumbnail-grid">
        {pages.map((page) => {
          const selected = selection?.pages.includes(page);
          const contents = (
            <>
              <span className="thumbnail-art">
                <PdfCanvas
                  pdf={pdf}
                  page={page}
                  rotation={rotation}
                  maxWidth={116}
                  maxHeight={122}
                />
              </span>
              <span className="thumbnail-number">Página {page}</span>
              {selected && (
                <span className="thumb-check">
                  <Check size={13} aria-hidden="true" />
                </span>
              )}
            </>
          );
          return selection ? (
            <button
              type="button"
              className="thumbnail thumbnail-selectable"
              key={page}
              aria-pressed={selected}
              aria-label={`Página ${page}`}
              disabled={selection.disabled}
              onClick={() => selection.onToggle(page)}
            >
              {contents}
            </button>
          ) : (
            <div className="thumbnail" key={page}>
              {contents}
            </div>
          );
        })}
      </div>
    </section>
  );
}
