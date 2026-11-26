export type JobStatus = "pending" | "processing" | "done" | "error";
export type RequestOptions = Record<string, unknown>;

export interface JobResult {
  filename: string;
  media_type: string;
  input_size_bytes: number;
  output_size_bytes: number;
}

export interface JobSnapshot {
  job_id: string;
  tool: string;
  status: JobStatus;
  progress: number;
  error: { code: string; message: string } | null;
  result: JobResult | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new Error(
      "No se pudo conectar con PDF Toolkit. Comprueba que el servidor local esté en marcha.",
      { cause: error },
    );
  }
  if (response.ok) return (await response.json()) as T;

  const payload: unknown = await response.json().catch(() => null);
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = payload.detail;
    if (typeof detail === "string") throw new Error(detail);
    if (
      detail &&
      typeof detail === "object" &&
      "message" in detail &&
      typeof detail.message === "string"
    ) {
      throw new Error(detail.message);
    }
  }
  throw new Error("No se pudo completar la solicitud. Intenta de nuevo.");
}

export function startJob(slug: string, files: File[], options: RequestOptions) {
  const form = new FormData();
  for (const file of files) form.append("files", file);
  form.append("options", JSON.stringify(options));
  return request<{ job_id: string; status: "pending" }>(`/${slug}`, {
    method: "POST",
    body: form,
  });
}

export function getJob(id: string, signal: AbortSignal) {
  return request<JobSnapshot>(`/jobs/${encodeURIComponent(id)}`, { signal });
}

export function downloadUrl(id: string) {
  return `/api/jobs/${encodeURIComponent(id)}/download`;
}
