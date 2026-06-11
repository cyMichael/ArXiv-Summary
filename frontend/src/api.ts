import type {
  CategoryGroup,
  FetchResponse,
  OutputRecord,
  ProgressEvent,
  ProviderInfo,
  RunDetail,
  RunSummary,
} from "./types";

async function getJSON<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

async function postJSON<T>(url: string, body: unknown): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  categories: () => getJSON<CategoryGroup[]>("/api/categories"),
  providers: () => getJSON<ProviderInfo[]>("/api/providers"),
  runs: () => getJSON<RunSummary[]>("/api/runs"),
  run: (id: number) => getJSON<RunDetail>(`/api/runs/${id}`),
  fetchPapers: (body: {
    categories: string[];
    date_start: string;
    date_end: string;
    max_results: number;
  }) => postJSON<FetchResponse>("/api/fetch", body),
  texUrl: (outputId: number) => `/api/outputs/${outputId}/tex`,
  fileUrl: (outputId: number, kind: "pdf" | "tex" | "bib") =>
    `/api/outputs/${outputId}/file?kind=${kind}`,
};

export interface GenerateHandlers {
  onProgress?: (e: ProgressEvent) => void;
  onOutput?: (o: OutputRecord) => void;
  onDone?: (runId: number) => void;
  onError?: (message: string) => void;
}

export interface GenerateStream {
  close: () => void;
}

/**
 * Open a POST-backed SSE stream for generation. Fetch does not auto-retry the
 * request, which matters because generation has server-side side effects.
 */
export function streamGenerate(
  params: { run_id: number; modes: string[]; provider: string; model: string },
  handlers: GenerateHandlers,
): GenerateStream {
  const controller = new AbortController();
  const decoder = new TextDecoder();
  let closed = false;

  const close = () => {
    closed = true;
    controller.abort();
  };

  const dispatch = (block: string): boolean => {
    if (!block.trim()) return false;

    let event = "message";
    const dataLines: string[] = [];
    for (const rawLine of block.split(/\r?\n/)) {
      if (!rawLine || rawLine.startsWith(":")) continue;
      const sep = rawLine.indexOf(":");
      const field = sep === -1 ? rawLine : rawLine.slice(0, sep);
      const value = sep === -1 ? "" : rawLine.slice(sep + 1).replace(/^ /, "");
      if (field === "event") event = value;
      if (field === "data") dataLines.push(value);
    }

    const data = dataLines.join("\n");
    try {
      if (event === "progress") {
        handlers.onProgress?.(JSON.parse(data));
      } else if (event === "output") {
        handlers.onOutput?.(JSON.parse(data).output);
      } else if (event === "done") {
        handlers.onDone?.(JSON.parse(data).run_id);
        return true;
      } else if (event === "error") {
        handlers.onError?.(JSON.parse(data).message ?? data);
        return true;
      }
    } catch (e) {
      handlers.onError?.(e instanceof Error ? e.message : String(e));
      return true;
    }
    return false;
  };

  const run = async () => {
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(params),
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
      if (!res.body) throw new Error("Server did not provide a response stream.");

      const reader = res.body.getReader();
      let buffer = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        let boundary = /\r?\n\r?\n/.exec(buffer);
        while (boundary) {
          const block = buffer.slice(0, boundary.index);
          buffer = buffer.slice(boundary.index + boundary[0].length);
          if (dispatch(block)) {
            close();
            return;
          }
          boundary = /\r?\n\r?\n/.exec(buffer);
        }
      }

      buffer += decoder.decode();
      if (buffer.trim() && dispatch(buffer)) close();
    } catch (e) {
      if (!closed && !(e instanceof DOMException && e.name === "AbortError")) {
        handlers.onError?.(e instanceof Error ? e.message : String(e));
      }
    }
  };

  void run();
  return { close };
}
