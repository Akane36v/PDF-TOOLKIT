import {
  BookOpen,
  Crop,
  FileDown,
  FileImage,
  Files,
  FileText,
  FileX,
  ImagePlus,
  Presentation,
  ScanText,
  Scissors,
  Shrink,
  Table2,
  type LucideIcon,
} from "lucide-react";

export type Category = "organize" | "convert" | "optimize";
export type InputKind = "pdf" | "word" | "powerpoint" | "excel" | "jpeg";

export interface ToolDefinition {
  slug: string;
  name: string;
  description: string;
  category: Category;
  icon: LucideIcon;
  tone: "indigo" | "violet" | "teal" | "blue" | "amber" | "rose";
  input: InputKind;
  action: string;
  multiple?: boolean;
  minFiles?: number;
  sortable?: boolean;
  rotate?: boolean;
}

export const categories: { id: Category | "all"; label: string }[] = [
  { id: "all", label: "Todas" },
  { id: "organize", label: "Organizar" },
  { id: "convert", label: "Convertir" },
  { id: "optimize", label: "Optimizar" },
];

export const formats: Record<
  InputKind,
  { label: string; extensions: string[]; mime: string[] }
> = {
  pdf: { label: "PDF", extensions: [".pdf"], mime: ["application/pdf"] },
  word: {
    label: "DOC, DOCX",
    extensions: [".doc", ".docx"],
    mime: [
      "application/msword",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ],
  },
  powerpoint: {
    label: "PPT, PPTX",
    extensions: [".ppt", ".pptx"],
    mime: [
      "application/vnd.ms-powerpoint",
      "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ],
  },
  excel: {
    label: "XLS, XLSX",
    extensions: [".xls", ".xlsx"],
    mime: [
      "application/vnd.ms-excel",
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ],
  },
  jpeg: {
    label: "JPG, JPEG",
    extensions: [".jpg", ".jpeg"],
    mime: ["image/jpeg"],
  },
};

export const tools = {
  merge: {
    slug: "merge-pdf",
    name: "Unir PDF",
    description: "Une PDFs y ponlos en el orden que prefieras.",
    category: "organize",
    icon: Files,
    tone: "indigo",
    input: "pdf",
    action: "Unir PDF",
    multiple: true,
    minFiles: 2,
    sortable: true,
    rotate: true,
  },
  split: {
    slug: "split-pdf",
    name: "Dividir PDF",
    description:
      "Extrae una o varias páginas o convierte cada página en un PDF independiente.",
    category: "organize",
    icon: Scissors,
    tone: "violet",
    input: "pdf",
    action: "Dividir PDF",
  },
  compress: {
    slug: "compress-pdf",
    name: "Comprimir PDF",
    description:
      "Reduce el peso de tu PDF manteniendo la máxima calidad posible.",
    category: "optimize",
    icon: Shrink,
    tone: "teal",
    input: "pdf",
    action: "Comprimir PDF",
  },
  pdfToWord: {
    slug: "pdf-to-word",
    name: "PDF a Word",
    description: "Convierte tu PDF en un documento de Word editable.",
    category: "convert",
    icon: FileText,
    tone: "blue",
    input: "pdf",
    action: "Convertir a Word",
  },
  pdfToPowerPoint: {
    slug: "pdf-to-powerpoint",
    name: "PDF a PowerPoint",
    description: "Convierte cada página en una diapositiva de PowerPoint.",
    category: "convert",
    icon: Presentation,
    tone: "amber",
    input: "pdf",
    action: "Convertir a PowerPoint",
  },
  pdfToExcel: {
    slug: "pdf-to-excel",
    name: "PDF a Excel",
    description: "Extrae las tablas de tu PDF a hojas de cálculo de Excel.",
    category: "convert",
    icon: Table2,
    tone: "teal",
    input: "pdf",
    action: "Convertir a Excel",
  },
  wordToPdf: {
    slug: "word-to-pdf",
    name: "Word a PDF",
    description: "Guarda un documento de Word en formato PDF.",
    category: "convert",
    icon: FileDown,
    tone: "blue",
    input: "word",
    action: "Convertir a PDF",
  },
  powerpointToPdf: {
    slug: "powerpoint-to-pdf",
    name: "PowerPoint a PDF",
    description: "Convierte las diapositivas de tu presentación en un PDF.",
    category: "convert",
    icon: Presentation,
    tone: "amber",
    input: "powerpoint",
    action: "Convertir a PDF",
  },
  excelToPdf: {
    slug: "excel-to-pdf",
    name: "Excel a PDF",
    description:
      "Exporta tus hojas de Excel con el ajuste de página que necesites.",
    category: "convert",
    icon: Table2,
    tone: "teal",
    input: "excel",
    action: "Convertir a PDF",
  },
  pdfToJpg: {
    slug: "pdf-to-jpg",
    name: "PDF a JPG",
    description: "Convierte páginas a JPG o extrae sus imágenes incrustadas.",
    category: "convert",
    icon: FileImage,
    tone: "violet",
    input: "pdf",
    action: "Convertir a JPG",
  },
  jpgToPdf: {
    slug: "jpg-to-pdf",
    name: "JPG a PDF",
    description:
      "Combina tus imágenes JPG en un PDF con el formato que elijas.",
    category: "convert",
    icon: ImagePlus,
    tone: "violet",
    input: "jpeg",
    action: "Convertir a PDF",
    multiple: true,
    sortable: true,
  },
  ocr: {
    slug: "ocr-pdf",
    name: "OCR PDF",
    description:
      "Haz que el texto de un PDF escaneado se pueda buscar y seleccionar.",
    category: "optimize",
    icon: ScanText,
    tone: "indigo",
    input: "pdf",
    action: "Ejecutar OCR",
  },
  crop: {
    slug: "crop-pdf",
    name: "Recortar PDF",
    description:
      "Selecciona el área visible de tus páginas o elimina sus márgenes.",
    category: "organize",
    icon: Crop,
    tone: "amber",
    input: "pdf",
    action: "Recortar PDF",
  },
  pdfToMarkdown: {
    slug: "pdf-to-markdown",
    name: "PDF a Markdown",
    description:
      "Exporta texto, encabezados, listas, tablas y enlaces a Markdown.",
    category: "convert",
    icon: BookOpen,
    tone: "indigo",
    input: "pdf",
    action: "Convertir a Markdown",
  },
  delete: {
    slug: "delete-pages",
    name: "Eliminar páginas de un PDF",
    description: "Quita las páginas que elijas y conserva el orden del resto.",
    category: "organize",
    icon: FileX,
    tone: "rose",
    input: "pdf",
    action: "Eliminar páginas",
  },
} satisfies Record<string, ToolDefinition>;

export const toolList: ToolDefinition[] = Object.values(tools);
