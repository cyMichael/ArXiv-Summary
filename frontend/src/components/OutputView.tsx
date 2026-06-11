import { useEffect, useState } from "react";
import { FileText, FileCode, FileDown, AlertTriangle } from "lucide-react";
import { api } from "../api";
import type { OutputRecord } from "../types";
import SummaryView from "./SummaryView";

type Tab = "reading" | "latex" | "pdf";

const KIND_LABEL: Record<string, string> = {
  summary: "Weekly Summary",
  review: "Literature Review",
};

export default function OutputView({ output }: { output: OutputRecord }) {
  const [tab, setTab] = useState<Tab>("reading");
  const [tex, setTex] = useState<string>("");

  useEffect(() => {
    if (tab === "latex" && output.has_tex && !tex) {
      fetch(api.texUrl(output.id))
        .then((r) => r.text())
        .then(setTex)
        .catch(() => setTex("(failed to load .tex source)"));
    }
  }, [tab, output, tex]);

  const statusBadge =
    output.status === "done"
      ? { text: "PDF ready", cls: "bg-green-100 text-green-700" }
      : output.status === "tex_only"
        ? { text: "LaTeX only", cls: "bg-amber-100 text-amber-700" }
        : output.status === "error"
          ? { text: "Failed", cls: "bg-red-100 text-red-700" }
          : { text: output.status, cls: "bg-slate-100 text-slate-600" };

  return (
    <div className="rounded-lg border border-slate-200 bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 p-3">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-bold text-slate-800">
            {KIND_LABEL[output.kind] ?? output.kind}
          </h2>
          <span className={`rounded px-2 py-0.5 text-xs font-medium ${statusBadge.cls}`}>
            {statusBadge.text}
          </span>
          <span className="text-xs text-slate-400">
            {output.provider}/{output.model}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {output.has_tex && (
            <a
              href={api.fileUrl(output.id, "tex")}
              className="flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-50"
            >
              <FileCode className="h-3.5 w-3.5" /> .tex
            </a>
          )}
          {output.has_bib && (
            <a
              href={api.fileUrl(output.id, "bib")}
              className="flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-50"
            >
              <FileText className="h-3.5 w-3.5" /> .bib
            </a>
          )}
          {output.has_pdf && (
            <a
              href={api.fileUrl(output.id, "pdf")}
              className="flex items-center gap-1 rounded bg-indigo-600 px-2 py-1 text-xs font-medium text-white hover:bg-indigo-700"
            >
              <FileDown className="h-3.5 w-3.5" /> PDF
            </a>
          )}
        </div>
      </div>

      {output.status === "tex_only" && output.error && (
        <div className="flex items-start gap-2 border-b border-amber-100 bg-amber-50 p-2 text-xs text-amber-700">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>PDF compile failed; .tex is still available. {output.error.slice(0, 300)}</span>
        </div>
      )}
      {output.status === "error" && (
        <div className="flex items-start gap-2 border-b border-red-100 bg-red-50 p-2 text-xs text-red-700">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <span>{output.error}</span>
        </div>
      )}

      <div className="flex gap-1 border-b border-slate-100 px-3 pt-2">
        {(
          [
            ["reading", "Reading view"],
            ["latex", "LaTeX source"],
            ["pdf", "PDF"],
          ] as [Tab, string][]
        ).map(([t, label]) => {
          const disabled =
            (t === "latex" && !output.has_tex) || (t === "pdf" && !output.has_pdf);
          return (
            <button
              key={t}
              disabled={disabled}
              onClick={() => setTab(t)}
              className={`rounded-t px-3 py-1.5 text-xs font-medium transition ${
                tab === t
                  ? "border-b-2 border-indigo-600 text-indigo-700"
                  : "text-slate-500 hover:text-slate-700"
              } ${disabled ? "cursor-not-allowed opacity-40" : ""}`}
            >
              {label}
            </button>
          );
        })}
      </div>

      <div className="p-4">
        {tab === "reading" && <SummaryView output={output} />}
        {tab === "latex" && (
          <pre className="max-h-[70vh] overflow-auto rounded bg-slate-900 p-3 text-xs leading-relaxed text-slate-100">
            {tex || "Loading…"}
          </pre>
        )}
        {tab === "pdf" &&
          (output.has_pdf ? (
            <iframe
              src={api.fileUrl(output.id, "pdf")}
              title="PDF preview"
              className="h-[75vh] w-full rounded border border-slate-200"
            />
          ) : (
            <p className="text-sm text-slate-400">No PDF available.</p>
          ))}
      </div>
    </div>
  );
}
