import "@fontsource-variable/inter";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CompressPdfPage } from "./pages/CompressPdfPage";
import { CropPdfPage } from "./pages/CropPdfPage";
import { DeletePagesPage } from "./pages/DeletePagesPage";
import { ExcelToPdfPage } from "./pages/ExcelToPdfPage";
import { HomePage } from "./pages/HomePage";
import { JpgToPdfPage } from "./pages/JpgToPdfPage";
import { MergePdfPage } from "./pages/MergePdfPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { OcrPdfPage } from "./pages/OcrPdfPage";
import { PdfToExcelPage } from "./pages/PdfToExcelPage";
import { PdfToJpgPage } from "./pages/PdfToJpgPage";
import { PdfToMarkdownPage } from "./pages/PdfToMarkdownPage";
import { PdfToPowerPointPage } from "./pages/PdfToPowerPointPage";
import { PdfToWordPage } from "./pages/PdfToWordPage";
import { PowerPointToPdfPage } from "./pages/PowerPointToPdfPage";
import { SplitPdfPage } from "./pages/SplitPdfPage";
import { WordToPdfPage } from "./pages/WordToPdfPage";
import { tools } from "./tools";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false } },
});

const pages = [
  [tools.merge, MergePdfPage],
  [tools.split, SplitPdfPage],
  [tools.compress, CompressPdfPage],
  [tools.pdfToWord, PdfToWordPage],
  [tools.pdfToPowerPoint, PdfToPowerPointPage],
  [tools.pdfToExcel, PdfToExcelPage],
  [tools.wordToPdf, WordToPdfPage],
  [tools.powerpointToPdf, PowerPointToPdfPage],
  [tools.excelToPdf, ExcelToPdfPage],
  [tools.pdfToJpg, PdfToJpgPage],
  [tools.jpgToPdf, JpgToPdfPage],
  [tools.ocr, OcrPdfPage],
  [tools.crop, CropPdfPage],
  [tools.pdfToMarkdown, PdfToMarkdownPage],
  [tools.delete, DeletePagesPage],
] as const;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<HomePage />} />
            {pages.map(([tool, Page]) => (
              <Route
                key={tool.slug}
                path={`herramientas/${tool.slug}`}
                element={<Page />}
              />
            ))}
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
