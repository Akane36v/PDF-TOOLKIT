import { arrayMove } from "@dnd-kit/sortable";
import { useMutation, useQuery } from "@tanstack/react-query";
import { CircleAlert, LayoutGrid, Play, ShieldCheck } from "lucide-react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  downloadUrl,
  getJob,
  startJob,
  type RequestOptions,
} from "../api/jobs";
import { usePdfDocument } from "../api/usePdfDocument";
import { formats, type ToolDefinition } from "../tools";
import { Dropzone } from "./Dropzone";
import { FileList, type ToolkitFile } from "./FileList";
import { PdfPreview } from "./PdfPreview";
import { ProgressBar } from "./ProgressBar";
import { ResultCard } from "./ResultCard";

export interface ToolView {
  files: ToolkitFile[];
  active?: ToolkitFile;
  pdf?: PDFDocumentProxy;
  busy: boolean;
}

interface Props {
  tool: ToolDefinition;
  options?: (view: ToolView) => ReactNode;
  workspace?: (view: ToolView) => ReactNode;
  getOptions?: (view: ToolView) => RequestOptions;
  validate?: (view: ToolView) => string | undefined;
  compression?: boolean;
}

function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="error-notice" role="alert">
      <CircleAlert size={18} aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}

export function ToolPage({
  tool,
  options,
  workspace,
  getOptions,
  validate,
  compression = false,
}: Props) {
  const [files, setFiles] = useState<ToolkitFile[]>([]);
  const [previewId, setPreviewId] = useState<string>();
  const [fileError, setFileError] = useState<string>();
  const [jobId, setJobId] = useState<string>();
  const active = files.find((entry) => entry.id === previewId) ?? files[0];
  const mutation = useMutation({
    mutationFn: (payload: { files: File[]; options: RequestOptions }) =>
      startJob(tool.slug, payload.files, payload.options),
    onSuccess: (job) => setJobId(job.job_id),
  });
  const poll = useQuery({
    queryKey: ["jobs", jobId],
    queryFn: ({ signal }) => getJob(jobId!, signal),
    enabled: !!jobId,
    retry: 1,
    refetchInterval: ({ state }) =>
      state.status === "error" ||
      !state.data ||
      state.data.status === "done" ||
      state.data.status === "error"
        ? false
        : 650,
  });
  const job = poll.data;
  const resultPreview =
    tool.input !== "pdf" &&
    tool.input !== "jpeg" &&
    job?.result?.media_type === "application/pdf";
  const preview = usePdfDocument(
    tool.input === "pdf"
      ? active?.file
      : resultPreview
        ? downloadUrl(job.job_id)
        : undefined,
  );
  const busy =
    mutation.isPending ||
    (!!jobId &&
      !poll.isError &&
      (!job || job.status === "pending" || job.status === "processing"));
  const view = { files, active, pdf: preview.document, busy };
  const count = tool.minFiles ?? 1;
  const reason = files.length < count ? undefined : validate?.(view);
  const format = formats[tool.input];
  const Icon = tool.icon;

  useEffect(() => {
    document.title = `${tool.name} · PDF Toolkit`;
    return () => {
      document.title = "PDF Toolkit";
    };
  }, [tool.name]);

  function addFiles(incoming: File[]) {
    if (!incoming.length || busy) return;
    if (!tool.multiple && incoming.length > 1) {
      setFileError("Selecciona un solo archivo para esta herramienta.");
      return;
    }
    const invalid = incoming.find(
      (file) =>
        !file.size ||
        !(
          format.extensions.some((extension) =>
            file.name.toLowerCase().endsWith(extension),
          ) || format.mime.includes(file.type)
        ),
    );
    if (invalid) {
      setFileError(
        `${invalid.name} no se puede cargar. Formato admitido: ${format.label}.`,
      );
      return;
    }
    const next = incoming.map((file) => ({
      id: crypto.randomUUID(),
      file,
      rotation: 0,
    }));
    setFileError(undefined);
    setJobId(undefined);
    mutation.reset();
    setFiles((current) => (tool.multiple ? [...current, ...next] : next));
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || files.length < count || reason) return;
    setFileError(undefined);
    setJobId(undefined);
    mutation.mutate({
      files: files.map((entry) => entry.file),
      options: getOptions?.(view) ?? {},
    });
  }

  const error =
    mutation.error?.message ?? poll.error?.message ?? job?.error?.message;

  return (
    <div className="tool-page">
      <Link className="back-link" to="/#herramientas">
        <LayoutGrid size={16} aria-hidden="true" /> Todas las herramientas
      </Link>
      <header className="tool-heading">
        <span className={`tool-icon tool-icon-large tone-${tool.tone}`}>
          <Icon size={29} strokeWidth={1.75} aria-hidden="true" />
        </span>
        <div>
          <h1>{tool.name}</h1>
          <p>{tool.description}</p>
        </div>
      </header>
      <form className="tool-layout" onSubmit={submit}>
        <section className="panel upload-panel" aria-labelledby="files-title">
          <div className="panel-heading">
            <h2 id="files-title">{tool.multiple ? "Archivos" : "Archivo"}</h2>
            {files.length > 0 && (
              <span className="file-count">{files.length}</span>
            )}
          </div>
          <Dropzone
            accept={[...format.extensions, ...format.mime].join(",")}
            formatLabel={format.label}
            multiple={!!tool.multiple}
            disabled={busy}
            onFiles={addFiles}
          />
          {fileError && <Notice>{fileError}</Notice>}
          {!!files.length && (
            <FileList
              files={files}
              kind={tool.input}
              sortable={!!tool.sortable}
              rotate={!!tool.rotate}
              disabled={busy}
              active={active?.id}
              onPreview={setPreviewId}
              onReorder={(from, to) => {
                setFiles((current) =>
                  arrayMove(
                    current,
                    current.findIndex((entry) => entry.id === from),
                    current.findIndex((entry) => entry.id === to),
                  ),
                );
              }}
              onRotate={(id) => {
                setFiles((current) =>
                  current.map((entry) =>
                    entry.id === id
                      ? { ...entry, rotation: (entry.rotation + 90) % 360 }
                      : entry,
                  ),
                );
              }}
              onRemove={(id) => {
                setFiles((current) =>
                  current.filter((entry) => entry.id !== id),
                );
                setFileError(undefined);
                setJobId(undefined);
                mutation.reset();
              }}
            />
          )}
          {preview.loading && (
            <p className="preview-feedback preview-loading" role="status">
              Cargando vista previa…
            </p>
          )}
          {preview.error && (
            <p className="preview-feedback" role="status">
              {preview.error}
            </p>
          )}
          {preview.document &&
            (workspace ? (
              workspace(view)
            ) : (
              <PdfPreview
                key={resultPreview ? job.job_id : active?.id}
                pdf={preview.document}
                rotation={active?.rotation}
                title={resultPreview ? "Vista previa del resultado" : undefined}
              />
            ))}
        </section>
        <aside className="panel options-panel" aria-label="Procesamiento">
          <div className="panel-heading">
            <h2>
              {options
                ? "Opciones"
                : tool.multiple
                  ? "Procesar archivos"
                  : "Procesar archivo"}
            </h2>
          </div>
          {options && (
            <fieldset className="options-fields" disabled={busy}>
              {options(view)}
            </fieldset>
          )}
          {!options && (
            <p className="field-help">
              El resultado estará disponible para descargar cuando termine el
              proceso.
            </p>
          )}
          {files.length > 0 && files.length < count && (
            <p className="field-help">Selecciona al menos {count} archivos.</p>
          )}
          {reason && (
            <p className="field-help" aria-live="polite">
              {reason}
            </p>
          )}
          <button
            type="submit"
            className="primary-button process-button"
            disabled={busy || files.length < count || !!reason}
          >
            <Play size={17} aria-hidden="true" /> {tool.action}
          </button>
          {busy && (
            <ProgressBar status={job?.status} progress={job?.progress ?? 0} />
          )}
          {error && (
            <Notice>
              {error}
              {poll.isError && (
                <button
                  type="button"
                  className="retry-button"
                  onClick={() => void poll.refetch()}
                >
                  Reintentar consulta
                </button>
              )}
            </Notice>
          )}
          {job?.status === "done" && job.result && (
            <ResultCard
              id={job.job_id}
              result={job.result}
              compression={compression}
            />
          )}
          <p className="local-note">
            <ShieldCheck size={16} aria-hidden="true" /> Procesamiento en tu
            equipo
          </p>
        </aside>
      </form>
    </div>
  );
}
