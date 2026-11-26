import type { JobStatus } from "../api/jobs";

export function ProgressBar({
  status,
  progress,
}: {
  status?: JobStatus;
  progress: number;
}) {
  const label = !status
    ? "Cargando archivos…"
    : status === "pending"
      ? "En cola…"
      : "Procesando…";
  return (
    <div className="job-progress" role="status" aria-live="polite">
      <div className="flex items-center justify-between gap-3">
        <span>{label}</span>
        <span>{progress}%</span>
      </div>
      <progress
        max={100}
        value={progress}
        aria-label="Progreso del procesamiento"
      />
    </div>
  );
}
