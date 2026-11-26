import { useState } from "react";
import { Choices } from "../components/Choices";
import { CropCanvas, type CropArea } from "../components/CropCanvas";
import { ToolPage, type ToolView } from "../components/ToolPage";
import { tools } from "../tools";

type Mode = "auto" | "manual";
const defaultArea: CropArea = {
  left: 0.06,
  top: 0.06,
  right: 0.94,
  bottom: 0.94,
};
const bounds = [
  ["left", "Izquierda"],
  ["top", "Arriba"],
  ["right", "Derecha"],
  ["bottom", "Abajo"],
] as const;

export function CropPdfPage() {
  const [mode, setMode] = useState<Mode>("auto");
  const [scope, setScope] = useState("all");
  const [position, setPosition] = useState<{ id?: string; page: number }>();
  const [selection, setSelection] = useState<{ id?: string; area: CropArea }>();
  const page = (view: ToolView) =>
    position?.id === view.active?.id ? (position?.page ?? 1) : 1;
  const area = (view: ToolView) =>
    selection?.id === view.active?.id
      ? (selection?.area ?? defaultArea)
      : defaultArea;

  return (
    <ToolPage
      tool={tools.crop}
      getOptions={(view) => ({
        mode,
        page: scope === "one" ? page(view) : null,
        ...(mode === "manual" ? { area: area(view) } : {}),
      })}
      validate={(view) => {
        const { left, top, right, bottom } = area(view);
        if (
          mode === "manual" &&
          (left < 0 ||
            top < 0 ||
            right > 1 ||
            bottom > 1 ||
            left >= right ||
            top >= bottom)
        ) {
          return "El área de recorte debe estar dentro de la página y tener ancho y alto.";
        }
      }}
      options={(view) => (
        <>
          <Choices<Mode>
            title="Modo de recorte"
            selected={mode}
            onChange={setMode}
            options={[
              {
                value: "auto",
                label: "Automático",
                description: "Detecta los márgenes de cada página.",
              },
              {
                value: "manual",
                label: "Manual",
                description: "Elige el área visible en la vista previa.",
              },
            ]}
          />
          <label className="field">
            Aplicar a
            <select
              value={scope}
              onChange={(event) => setScope(event.target.value)}
            >
              <option value="all">Todas las páginas</option>
              <option value="one">Página visible ({page(view)})</option>
            </select>
          </label>
          {mode === "manual" && (
            <fieldset className="crop-controls">
              <legend>Área visible (%)</legend>
              <div className="grid grid-cols-2 gap-3">
                {bounds.map(([key, label]) => (
                  <label className="field" key={key}>
                    {label}
                    <input
                      type="number"
                      min={0}
                      max={100}
                      step="any"
                      value={Math.round(area(view)[key] * 1000) / 10}
                      onChange={(event) =>
                        setSelection({
                          id: view.active?.id,
                          area: {
                            ...area(view),
                            [key]: Number(event.target.value) / 100,
                          },
                        })
                      }
                    />
                  </label>
                ))}
              </div>
              <button
                type="button"
                className="text-button"
                onClick={() =>
                  setSelection({ id: view.active?.id, area: defaultArea })
                }
              >
                Restablecer área
              </button>
            </fieldset>
          )}
        </>
      )}
      workspace={(view) =>
        view.pdf && (
          <CropCanvas
            key={view.active?.id}
            pdf={view.pdf}
            page={page(view)}
            disabled={view.busy}
            onPage={(number) =>
              setPosition({ id: view.active?.id, page: number })
            }
            area={mode === "manual" ? area(view) : undefined}
            onArea={(value) =>
              setSelection({ id: view.active?.id, area: value })
            }
          />
        )
      }
    />
  );
}
