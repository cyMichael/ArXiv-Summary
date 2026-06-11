import { useState } from "react";
import { ExternalLink, ChevronDown, ChevronRight } from "lucide-react";
import type { Paper } from "../types";

export default function PaperList({ papers }: { papers: Paper[] }) {
  if (!papers.length) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-400">
        No papers yet. Pick topics and a date range, then{" "}
        <span className="font-medium">Fetch papers</span>.
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-2">
      <h2 className="text-sm font-semibold text-slate-500">
        {papers.length} papers
      </h2>
      {papers.map((p) => (
        <PaperRow key={p.arxiv_id} paper={p} />
      ))}
    </div>
  );
}

function PaperRow({ paper }: { paper: Paper }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3">
      <div className="flex items-start gap-2">
        <button
          onClick={() => setOpen(!open)}
          className="mt-0.5 text-slate-400 hover:text-slate-600"
        >
          {open ? (
            <ChevronDown className="h-4 w-4" />
          ) : (
            <ChevronRight className="h-4 w-4" />
          )}
        </button>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-2">
            <h3 className="text-sm font-medium leading-snug text-slate-800">
              {paper.title}
            </h3>
            <a
              href={paper.abs_url}
              target="_blank"
              rel="noreferrer"
              className="shrink-0 text-indigo-500 hover:text-indigo-700"
              title="Open on arXiv"
            >
              <ExternalLink className="h-4 w-4" />
            </a>
          </div>
          <p className="mt-0.5 truncate text-xs text-slate-500">
            {paper.authors.join(", ")}
          </p>
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <span className="text-xs text-slate-400">{paper.published}</span>
            {paper.categories.map((c) => (
              <span
                key={c}
                className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500"
              >
                {c}
              </span>
            ))}
          </div>
          {open && (
            <div className="mt-2 space-y-2 border-t border-slate-100 pt-2">
              {paper.per_paper?.summary && (
                <div className="rounded bg-indigo-50 p-2 text-xs text-slate-700">
                  <p>
                    <span className="font-semibold">Summary:</span>{" "}
                    {paper.per_paper.summary}
                  </p>
                  {paper.per_paper.contribution && (
                    <p className="mt-1">
                      <span className="font-semibold">Contribution:</span>{" "}
                      {paper.per_paper.contribution}
                    </p>
                  )}
                </div>
              )}
              <p className="text-xs leading-relaxed text-slate-600">
                {paper.abstract}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
