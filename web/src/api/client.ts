import type {
  RegisteredServer,
  TemplateSummary,
  Workflow,
} from "../types/workflow";

const API = ""; // same origin via Vite proxy in dev, served from FastAPI in prod

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(API + url);
  if (!r.ok) throw new Error(`${url} returned ${r.status}`);
  return r.json() as Promise<T>;
}

async function postJSON<T>(url: string, body: unknown): Promise<T> {
  const r = await fetch(API + url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) {
    const detail = await r.text();
    throw new Error(`${url} returned ${r.status}: ${detail.slice(0, 200)}`);
  }
  return r.json() as Promise<T>;
}

export async function fetchRegistry(): Promise<RegisteredServer[]> {
  const body = await getJSON<{ servers: RegisteredServer[] }>("/api/registry");
  return body.servers;
}

export async function fetchTemplateIndex(): Promise<TemplateSummary[]> {
  const body = await getJSON<{ templates: TemplateSummary[] }>("/api/templates");
  return body.templates;
}

export async function fetchTemplate(id: string): Promise<Workflow> {
  return getJSON<Workflow>(`/api/templates/${id}`);
}

export async function exportBundle(
  workflow: Workflow,
): Promise<{ docker_compose: string; mcp_configs: Record<string, string> }> {
  return postJSON("/api/export", workflow);
}

export interface RunEvent {
  event: "node.start" | "node.done" | "run.done";
  node_id?: string;
  result?: {
    status: "ok" | "error";
    output: unknown;
    latency_ms: number;
    error: string | null;
  };
}

export function streamRun(
  workflow: Workflow,
  onEvent: (ev: RunEvent) => void,
  onError: (err: string) => void,
  onClose: () => void,
): () => void {
  // EventSource doesn't support POST, so we use fetch + a manual SSE parser.
  const controller = new AbortController();
  fetch("/api/run", {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(workflow),
    signal: controller.signal,
  })
    .then(async (resp) => {
      if (!resp.ok) {
        onError(`/api/run returned ${resp.status}`);
        return;
      }
      if (!resp.body) {
        onError("response had no body");
        return;
      }
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        // SSE messages are separated by blank lines
        let idx;
        while ((idx = buf.indexOf("\n\n")) !== -1) {
          const block = buf.slice(0, idx);
          buf = buf.slice(idx + 2);
          const dataLine = block.split("\n").find((l) => l.startsWith("data:"));
          if (!dataLine) continue;
          try {
            onEvent(JSON.parse(dataLine.slice(5).trim()));
          } catch {
            /* ignore malformed event */
          }
        }
      }
      onClose();
    })
    .catch((e) => {
      if ((e as Error).name !== "AbortError") onError((e as Error).message);
    });

  return () => controller.abort();
}
