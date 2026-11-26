import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

GlobalWorkerOptions.workerSrc = workerUrl;

export function loadPdfDocument(source: ArrayBuffer | string) {
  const assets = `${import.meta.env.BASE_URL}pdfjs/`;
  return getDocument({
    ...(typeof source === "string"
      ? { url: source }
      : { data: new Uint8Array(source) }),
    cMapUrl: `${assets}cmaps/`,
    cMapPacked: true,
    standardFontDataUrl: `${assets}standard_fonts/`,
    wasmUrl: `${assets}wasm/`,
    iccUrl: `${assets}iccs/`,
  });
}
