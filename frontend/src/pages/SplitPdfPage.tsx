import { useState } from "react";
import { Choices } from "../components/Choices";
import { PageSelector } from "../components/PageSelector";
import { PdfPreview } from "../components/PdfPreview";
import { ToolPage, type ToolView } from "../components/ToolPage";
import { tools } from "../tools";

type Mode = "ranges" | "extract" | "each_page";
const interval = /^([0-9]{1,9})(?:\s*-\s*([0-9]{1,9}))?$/;

function validateRanges(ranges: string, pageCount?: number) {
  if (!ranges.trim()) return "Escribe al menos un rango de páginas.";
  for (const range of ranges.split(",")) {
    const match = interval.exec(range.trim());
    if (!match)
      return "Usa números y rangos separados por comas, por ejemplo 1-3,5.";
    const first = Number(match[1]);
    const last = Number(match[2] ?? match[1]);
    if (first < 1 || last < first)
      return "Los rangos deben empezar en una página válida y estar en orden.";
    if (pageCount && last > pageCount)
      return `El PDF tiene ${pageCount} páginas.`;
  }
}

export function SplitPdfPage() {
  const [mode, setMode] = useState<Mode>("ranges");
  const [ranges, setRanges] = useState("");
  const [selection, setSelection] = useState<{ id: string; pages: number[] }>();
  const selected = (view: ToolView) =>
    view.active?.id === selection?.id ? (selection?.pages ?? []) : [];

  return (
    <ToolPage
      tool={tools.split}
      getOptions={(view) =>
        mode === "ranges"
          ? { mode, ranges }
          : mode === "extract"
            ? { mode, pages: selected(view) }
            : { mode }
      }
      validate={(view) =>
        mode === "ranges"
          ? validateRanges(ranges, view.pdf?.numPages)
          : mode === "extract" && selected(view).length === 0
            ? "Selecciona al menos una página en las miniaturas."
            : undefined
      }
      workspace={(view) =>
        view.pdf &&
        (mode === "extract" ? (
          <PageSelector
            key={view.active?.id}
            pdf={view.pdf}
            pages={selected(view)}
            disabled={view.busy}
            onChange={(pages) => {
              if (view.active) setSelection({ id: view.active.id, pages });
            }}
          />
        ) : (
          <PdfPreview key={view.active?.id} pdf={view.pdf} />
        ))
      }
      options={() => (
        <>
          <Choices<Mode>
            title="Modo de división"
            selected={mode}
            onChange={setMode}
            options={[
              {
                value: "ranges",
                label: "Por rangos",
                description: "Genera un PDF por rango.",
              },
              {
                value: "extract",
                label: "Extraer páginas",
                description: "Reúne las páginas seleccionadas en un PDF.",
              },
              {
                value: "each_page",
                label: "Una página por archivo",
                description: "Descarga todos los PDF en un ZIP.",
              },
            ]}
          />
          {mode === "ranges" && (
            <label className="field">
              Rangos de páginas
              <input
                type="text"
                placeholder="1-3,5,8-10"
                value={ranges}
                maxLength={16384}
                onChange={(event) => setRanges(event.target.value)}
              />
            </label>
          )}
        </>
      )}
    />
  );
}
