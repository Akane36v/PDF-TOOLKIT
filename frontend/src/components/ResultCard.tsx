import { CircleCheck, Download } from "lucide-react";
import { downloadUrl, type JobResult } from "../api/jobs";
import { formatBytes } from "../format";

export function ResultCard({
  id,
  result,
  compression,
}: {
  id: string;
  result: JobResult;
  compression: boolean;
}) {
  return (
    <section className="result-card" aria-label="Resultado">
      <div className="result-heading" role="status">
        <CircleCheck size={20} aria-hidden="true" /> Resultado listo
      </div>
      <p className="result-file" title={result.filename}>
        {result.filename}
      </p>
      {compression ? (
        <dl className="result-sizes">
          <div>
            <dt>Antes</dt>
            <dd>{formatBytes(result.input_size_bytes)}</dd>
          </div>
          <div>
            <dt>Después</dt>
            <dd>{formatBytes(result.output_size_bytes)}</dd>
          </div>
        </dl>
      ) : (
        <p className="file-meta">{formatBytes(result.output_size_bytes)}</p>
      )}
      <a
        className="primary-button"
        href={downloadUrl(id)}
        download={result.filename}
      >
        <Download size={18} aria-hidden="true" /> Descargar{" "}
        {result.media_type === "application/zip" ? "ZIP" : "archivo"}
      </a>
    </section>
  );
}
