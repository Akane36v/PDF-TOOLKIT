import { useState } from "react";
import { Choices } from "../components/Choices";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

type Level = "low" | "recommended" | "extreme";

export function CompressPdfPage() {
  const [level, setLevel] = useState<Level>("recommended");
  return (
    <ToolPage
      tool={tools.compress}
      compression
      getOptions={() => ({ level })}
      options={() => (
        <Choices<Level>
          title="Nivel de compresión"
          selected={level}
          onChange={setLevel}
          options={[
            {
              value: "low",
              label: "Baja",
              description: "Mayor calidad de imagen.",
            },
            {
              value: "recommended",
              label: "Recomendada",
              description: "Equilibrio entre peso y calidad.",
            },
            {
              value: "extreme",
              label: "Extrema",
              description: "Menor tamaño, con más pérdida de calidad.",
            },
          ]}
        />
      )}
    />
  );
}
