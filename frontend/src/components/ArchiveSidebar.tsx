import { History, RefreshCw } from "lucide-react";
import type { RunSummary } from "../types";

export default function ArchiveSidebar({
  runs,
  activeRunId,
  onSelect,
  onRefresh,
}: {
  runs: RunSummary[];
  activeRunId: number | null;
  onSelect: (id: number) => void;
  onRefresh: () => void;
}) {
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-700">
          <History className="h-4 w-4" /> Archive
        </div>
        <button
          onClick={onRefresh}
          className="text-slate-400 hover:text-slate-600"
          title="Refresh"
        >
          <RefreshCw className="h-4 w-4" />
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-2 pb-4">
        {runs.length === 0 ? (
          <p className="px-2 text-xs text-slate-400">No past runs yet.</p>
        ) : (
          <ul className="flex flex-col gap-1">
            {runs.map((r) => (
              <li key={r.id}>
                <button
                  onClick={() => onSelect(r.id)}
                  className={`w-full rounded-md px-2 py-2 text-left text-xs transition ${
                    activeRunId === r.id
                      ? "bg-indigo-50 ring-1 ring-indigo-200"
                      : "hover:bg-slate-50"
                  }`}
                >
                  <div className="font-medium text-slate-700">
                    {r.categories.slice(0, 3).join(", ")}
                    {r.categories.length > 3 ? "…" : ""}
                  </div>
                  <div className="mt-0.5 text-slate-400">
                    {r.date_start} → {r.date_end} · {r.paper_count} papers
                    {r.status !== "fetched" ? ` · ${r.status}` : ""}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
