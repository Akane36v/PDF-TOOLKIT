import {
  closestCenter,
  DndContext,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Eye, FileText, GripVertical, RotateCw, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { formatBytes } from "../format";
import type { InputKind } from "../tools";

export interface ToolkitFile {
  id: string;
  file: File;
  rotation: number;
}

interface ListProps {
  files: ToolkitFile[];
  kind: InputKind;
  sortable: boolean;
  rotate: boolean;
  disabled: boolean;
  active?: string;
  onPreview: (id: string) => void;
  onReorder: (from: string, to: string) => void;
  onRotate: (id: string) => void;
  onRemove: (id: string) => void;
}

function ImageThumb({ file }: { file: File }) {
  const ref = useRef<HTMLImageElement>(null);
  useEffect(() => {
    const element = ref.current;
    const url = URL.createObjectURL(file);
    if (element) element.src = url;
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return <img ref={ref} alt="" loading="lazy" />;
}

function FileRow({
  entry,
  kind,
  sortable,
  rotate,
  disabled,
  active,
  onPreview,
  onRotate,
  onRemove,
  onMove,
}: Omit<ListProps, "files" | "onReorder"> & {
  entry: ToolkitFile;
  onMove: (offset: -1 | 1) => void;
}) {
  const {
    listeners,
    attributes,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({
    id: entry.id,
    disabled: disabled || !sortable,
  });
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    zIndex: isDragging ? 1 : undefined,
  };
  return (
    <li
      ref={setNodeRef}
      style={style}
      className={`file-row${isDragging ? " file-dragging" : ""}`}
    >
      {sortable && (
        <button
          type="button"
          className="icon-button drag-handle"
          {...attributes}
          {...listeners}
          disabled={disabled}
          title="Arrastra o usa las flechas arriba y abajo"
          aria-label={`Reordenar ${entry.file.name}`}
          onKeyDown={(event) => {
            if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
            event.preventDefault();
            const handle = event.currentTarget;
            onMove(event.key === "ArrowUp" ? -1 : 1);
            requestAnimationFrame(() => handle.focus());
          }}
        >
          <GripVertical size={19} aria-hidden="true" />
        </button>
      )}
      <span className="file-icon">
        {kind === "jpeg" ? (
          <ImageThumb file={entry.file} />
        ) : (
          <FileText size={19} aria-hidden="true" />
        )}
      </span>
      <div className="file-info">
        <p className="filename" title={entry.file.name}>
          {entry.file.name}
        </p>
        <p className="file-meta">
          {formatBytes(entry.file.size)}
          {entry.rotation ? ` · ${entry.rotation}°` : ""}
        </p>
      </div>
      <div className="file-actions">
        {kind === "pdf" && (
          <button
            type="button"
            className="icon-button"
            title="Vista previa"
            aria-pressed={entry.id === active}
            aria-label={`Vista previa de ${entry.file.name}`}
            onClick={() => onPreview(entry.id)}
          >
            <Eye size={18} aria-hidden="true" />
          </button>
        )}
        {rotate && (
          <button
            type="button"
            className="icon-button"
            title="Girar 90°"
            disabled={disabled}
            aria-label={`Girar ${entry.file.name} 90 grados`}
            onClick={() => onRotate(entry.id)}
          >
            <RotateCw size={17} aria-hidden="true" />
          </button>
        )}
        <button
          type="button"
          className="icon-button remove-button"
          title="Quitar"
          disabled={disabled}
          aria-label={`Quitar ${entry.file.name}`}
          onClick={() => onRemove(entry.id)}
        >
          <X size={18} aria-hidden="true" />
        </button>
      </div>
    </li>
  );
}

export function FileList({ files, onReorder, ...rowProps }: ListProps) {
  const [announcement, setAnnouncement] = useState("");
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
  );
  function onDragEnd({ active, over }: DragEndEvent) {
    if (over && active.id !== over.id)
      onReorder(String(active.id), String(over.id));
  }

  return (
    <DndContext
      sensors={sensors}
      collisionDetection={closestCenter}
      onDragEnd={onDragEnd}
      accessibility={{
        screenReaderInstructions: {
          draggable:
            "Usa las flechas arriba y abajo para cambiar la posición de este archivo.",
        },
        announcements: {
          onDragStart: () => "Archivo seleccionado para mover.",
          onDragOver: ({ over }) =>
            over
              ? `Posición ${files.findIndex(({ id }) => id === over.id) + 1}.`
              : "Fuera de la lista.",
          onDragEnd: ({ over }) =>
            over
              ? "Orden de archivos actualizado."
              : "Orden de archivos conservado.",
          onDragCancel: () => "Movimiento cancelado.",
        },
      }}
    >
      <SortableContext
        items={files.map(({ id }) => id)}
        strategy={verticalListSortingStrategy}
      >
        <ul className="file-list" aria-label="Archivos seleccionados">
          {files.map((entry, index) => (
            <FileRow
              key={entry.id}
              entry={entry}
              {...rowProps}
              onMove={(offset) => {
                const target = files[index + offset];
                if (!target) return;
                onReorder(entry.id, target.id);
                setAnnouncement(
                  `${entry.file.name} en la posición ${index + offset + 1}.`,
                );
              }}
            />
          ))}
        </ul>
        <span className="sr-only" role="status">
          {announcement}
        </span>
      </SortableContext>
    </DndContext>
  );
}
