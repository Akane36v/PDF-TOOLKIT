import { useState } from "react";
import { ToolPage } from "../components/ToolPage";
import { tools } from "../tools";

export function OcrPdfPage() {
  const [language, setLanguage] = useState("spa+eng");
  const [custom, setCustom] = useState("");
  const languages = language === "custom" ? custom.trim() : language;
  return (
    <ToolPage
      tool={tools.ocr}
      getOptions={() => ({ languages })}
      validate={() =>
        !/^[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*$/.test(languages)
          ? "Escribe uno o más códigos de idioma separados por +."
          : undefined
      }
      options={() => (
        <>
          <label className="field">
            Idiomas del documento
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
            >
              <option value="spa+eng">Español e inglés</option>
              <option value="spa">Español</option>
              <option value="eng">Inglés</option>
              <option value="custom">Otros idiomas</option>
            </select>
          </label>
          {language === "custom" && (
            <label className="field">
              Códigos de idioma
              <input
                type="text"
                value={custom}
                maxLength={128}
                placeholder="spa+eng+fra"
                onChange={(event) => setCustom(event.target.value)}
              />
              <span className="field-help">
                Usa los códigos de los idiomas instalados en Tesseract.
              </span>
            </label>
          )}
          <p className="field-help">
            Las páginas con texto seleccionable se conservan.
          </p>
        </>
      )}
    />
  );
}
