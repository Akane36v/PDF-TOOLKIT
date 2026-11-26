import { useState } from "react";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

export function ExcelToPdfPage() {
  const [orientation, setOrientation] = useState("");
  const [fit, setFit] = useState(false);
  return (
    <ToolPage
      tool={tools.excelToPdf}
      getOptions={() => ({
        orientation: orientation || null,
        fit_to_width: fit,
      })}
      options={() => (
        <>
          <label className="field">
            Orientación
            <select
              value={orientation}
              onChange={(event) => setOrientation(event.target.value)}
            >
              <option value="">La del documento</option>
              <option value="portrait">Vertical</option>
              <option value="landscape">Horizontal</option>
            </select>
          </label>
          <label className="check-field">
            <input
              type="checkbox"
              checked={fit}
              onChange={(event) => setFit(event.target.checked)}
            />
            Ajustar todas las columnas al ancho de página
          </label>
        </>
      )}
    />
  );
}
