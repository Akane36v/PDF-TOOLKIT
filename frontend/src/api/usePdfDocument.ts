import type { PDFDocumentLoadingTask, PDFDocumentProxy } from "pdfjs-dist";
import { useEffect, useState } from "react";

type Source = File | string;
type Preview =
  | { source: Source; document: PDFDocumentProxy; error?: never }
  | { source: Source; error: string; document?: never };

export function usePdfDocument(source?: Source) {
  const [preview, setPreview] = useState<Preview | null>(null);

  useEffect(() => {
    if (!source) return;
    let cancelled = false;
    let task: PDFDocumentLoadingTask | undefined;

    async function load(input: Source) {
      try {
        const [{ loadPdfDocument }, bytes] = await Promise.all([
          import("./pdfDocument"),
          typeof input === "string" ? input : input.arrayBuffer(),
        ]);
        if (cancelled) return;
        task = loadPdfDocument(bytes);
        const document = await task.promise;
        if (!cancelled) setPreview({ source: input, document });
      } catch (error) {
        if (cancelled) return;
        const message =
          error instanceof Error && error.name === "PasswordException"
            ? "El PDF está protegido con contraseña."
            : "No se pudo mostrar la vista previa del PDF.";
        setPreview({ source: input, error: message });
      }
    }

    void load(source);
    return () => {
      cancelled = true;
      void task?.destroy().catch(() => {});
    };
  }, [source]);

  const current = preview?.source === source ? preview : null;
  return {
    document: current?.document,
    error: current?.error,
    loading: !!source && !current,
  };
}
