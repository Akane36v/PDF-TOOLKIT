import { useState } from "react";
import { Choices } from "../components/Choices";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

type Mode = "image" | "editable";

export function PdfToPowerPointPage() {
  const [mode, setMode] = useState<Mode>("image");
  return (
    <ToolPage
      tool={tools.pdfToPowerPoint}
      getOptions={() => ({ mode })}
      options={() => (
        <Choices<Mode>
          title="Modo de conversión"
          selected={mode}
          onChange={setMode}
          options={[
            {
              value: "image",
              label: "Imagen por diapositiva",
              description: "Conserva la apariencia de la página.",
            },
            {
              value: "editable",
              label: "Texto editable",
              description: "Reconstruye el texto cuando el PDF lo permite.",
            },
          ]}
        />
      )}
    />
  );
}
