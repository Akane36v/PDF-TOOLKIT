import { useState } from "react";
import { Choices } from "../components/Choices";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

type Mode = "pages" | "embedded";

export function PdfToJpgPage() {
  const [mode, setMode] = useState<Mode>("pages");
  const [dpi, setDpi] = useState("150");
  const resolution = Number(dpi);
  return (
    <ToolPage
      tool={tools.pdfToJpg}
      getOptions={() =>
        mode === "embedded" ? { mode } : { mode, dpi: resolution }
      }
      validate={() =>
        mode === "pages" &&
        (!Number.isInteger(resolution) || resolution < 36 || resolution > 600)
          ? "Escribe un valor entero entre 36 y 600 DPI."
          : undefined
      }
      options={() => (
        <>
          <Choices<Mode>
            title="Modo de conversión"
            selected={mode}
            onChange={setMode}
            options={[
              {
                value: "pages",
                label: "Páginas a JPG",
                description: "Genera una imagen por página.",
              },
              {
                value: "embedded",
                label: "Imágenes incrustadas",
                description: "Extrae las imágenes guardadas dentro del PDF.",
              },
            ]}
          />
          {mode === "pages" && (
            <label className="field">
              Resolución (DPI)
              <input
                type="number"
                min={36}
                max={600}
                step={1}
                value={dpi}
                onChange={(event) => setDpi(event.target.value)}
              />
            </label>
          )}
        </>
      )}
    />
  );
}
