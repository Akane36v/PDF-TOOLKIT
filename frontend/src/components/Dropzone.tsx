import { Upload } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";

interface Props {
  accept: string;
  formatLabel: string;
  multiple: boolean;
  disabled: boolean;
  onFiles: (files: File[]) => void;
}

export function Dropzone({
  accept,
  formatLabel,
  multiple,
  disabled,
  onFiles,
}: Props) {
  const input = useRef<HTMLInputElement>(null);
  const dragDepth = useRef(0);
  const [dragging, setDragging] = useState(false);

  function onDragEnter(event: DragEvent<HTMLDivElement>) {
    if (!event.dataTransfer.types.includes("Files")) return;
    event.preventDefault();
    dragDepth.current++;
    if (!disabled) setDragging(true);
  }

  function onDragLeave() {
    dragDepth.current = Math.max(0, dragDepth.current - 1);
    if (!dragDepth.current) setDragging(false);
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    dragDepth.current = 0;
    setDragging(false);
    if (!disabled) onFiles(Array.from(event.dataTransfer.files));
  }

  return (
    <div
      className={`dropzone${dragging ? " dropzone-active" : ""}`}
      onDragEnter={onDragEnter}
      onDragLeave={onDragLeave}
      onDragOver={(event) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = disabled ? "none" : "copy";
      }}
      onDrop={onDrop}
    >
      <div className="upload-icon">
        <Upload size={23} strokeWidth={1.7} aria-hidden="true" />
      </div>
      <p className="dropzone-title">
        {multiple ? "Arrastra tus archivos aquí" : "Arrastra tu archivo aquí"}
      </p>
      <p className="format-hint">{formatLabel}</p>
      <input
        ref={input}
        type="file"
        className="sr-only"
        tabIndex={-1}
        aria-label={multiple ? "Cargar archivos" : "Cargar archivo"}
        accept={accept}
        multiple={multiple}
        disabled={disabled}
        onChange={(event) => {
          onFiles(Array.from(event.currentTarget.files ?? []));
          event.currentTarget.value = "";
        }}
      />
      <button
        type="button"
        className="secondary-button"
        disabled={disabled}
        onClick={() => input.current?.click()}
      >
        {multiple ? "Seleccionar archivos" : "Seleccionar archivo"}
      </button>
    </div>
  );
}
