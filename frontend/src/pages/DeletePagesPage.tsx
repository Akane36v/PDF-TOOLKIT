import { useState } from "react";
import { PageSelector } from "../components/PageSelector";
import { ToolPage, type ToolView } from "../components/ToolPage";
import { tools } from "../tools";

export function DeletePagesPage() {
  const [selection, setSelection] = useState<{ id: string; pages: number[] }>();
  const selected = (view: ToolView) =>
    view.active?.id === selection?.id ? (selection?.pages ?? []) : [];

  return (
    <ToolPage
      tool={tools.delete}
      getOptions={(view) => ({ pages: selected(view) })}
      validate={(view) => {
        const pages = selected(view);
        if (!pages.length) return "Marca las páginas que quieres eliminar.";
        if (pages.length === view.pdf?.numPages)
          return "Conserva al menos una página en el PDF.";
      }}
      options={() => (
        <p className="field-help">
          Marca las páginas que quieres quitar en la vista previa.
        </p>
      )}
      workspace={(view) =>
        view.pdf && (
          <PageSelector
            key={view.active?.id}
            pdf={view.pdf}
            pages={selected(view)}
            disabled={view.busy}
            onChange={(pages) => {
              if (view.active) setSelection({ id: view.active.id, pages });
            }}
          />
        )
      }
    />
  );
}
