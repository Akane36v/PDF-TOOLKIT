import { useState } from "react";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

export function JpgToPdfPage() {
  const [size, setSize] = useState("a4");
  const [orientation, setOrientation] = useState("");
  const [margin, setMargin] = useState("0");
  const millimeters = Number(margin);
  return (
    <ToolPage
      tool={tools.jpgToPdf}
      getOptions={() => ({
        page_size: size,
        orientation: orientation || null,
        margin_mm: millimeters,
      })}
      validate={() =>
        !margin ||
        !Number.isFinite(millimeters) ||
        millimeters < 0 ||
        millimeters > 100
          ? "Escribe un margen entre 0 y 100 mm."
          : undefined
      }
      options={() => (
        <>
          <label className="field">
            Tamaño de página
            <select
              value={size}
              onChange={(event) => setSize(event.target.value)}
            >
              <option value="a4">A4</option>
              <option value="letter">Carta</option>
              <option value="fit">Ajustar a la imagen</option>
            </select>
          </label>
          <label className="field">
            Orientación
            <select
              value={orientation}
              onChange={(event) => setOrientation(event.target.value)}
            >
              <option value="">Automática</option>
              <option value="portrait">Vertical</option>
              <option value="landscape">Horizontal</option>
            </select>
          </label>
          <label className="field">
            Margen (mm)
            <input
              type="number"
              min={0}
              max={100}
              step="any"
              value={margin}
              onChange={(event) => setMargin(event.target.value)}
            />
          </label>
        </>
      )}
    />
  );
}
