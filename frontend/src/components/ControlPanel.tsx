import { useMemo, useState } from "react";
import { Search, Download, Sparkles, Loader2 } from "lucide-react";
import type { CategoryGroup, OutputKind, ProviderInfo } from "../types";

interface Props {
  categories: CategoryGroup[];
  providers: ProviderInfo[];
  selectedCats: string[];
  setSelectedCats: (v: string[]) => void;
  dateStart: string;
  setDateStart: (v: string) => void;
  dateEnd: string;
  setDateEnd: (v: string) => void;
  maxResults: number;
  setMaxResults: (v: number) => void;
  provider: string;
  setProvider: (v: string) => void;
  model: string;
  setModel: (v: string) => void;
  modes: OutputKind[];
  setModes: (v: OutputKind[]) => void;
  onFetch: () => void;
  onGenerate: () => void;
  fetching: boolean;
  generating: boolean;
  canGenerate: boolean;
}

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

export default function ControlPanel(p: Props) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return p.categories;
    return p.categories
      .map((g) => ({
        ...g,
        categories: g.categories.filter(
          (c) =>
            c.code.toLowerCase().includes(q) || c.name.toLowerCase().includes(q),
        ),
      }))
      .filter((g) => g.categories.length > 0);
  }, [p.categories, query]);

  const toggleCat = (code: string) => {
    p.setSelectedCats(
      p.selectedCats.includes(code)
        ? p.selectedCats.filter((c) => c !== code)
        : [...p.selectedCats, code],
    );
  };

  const toggleMode = (m: OutputKind) => {
    p.setModes(
      p.modes.includes(m) ? p.modes.filter((x) => x !== m) : [...p.modes, m],
    );
  };

  const activeProvider = p.providers.find((x) => x.name === p.provider);
  const presets: [string, number][] = [
    ["7 days", 7],
    ["14 days", 14],
    ["30 days", 30],
  ];

  return (
    <div className="flex flex-col gap-5 p-4">
      {/* Topics */}
      <section>
        <label className="mb-2 block text-sm font-semibold text-slate-700">
          Topics ({p.selectedCats.length} selected)
        </label>
        <div className="relative mb-2">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search arxiv categories…"
            className="w-full rounded-md border border-slate-300 bg-white py-2 pl-8 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <div className="max-h-64 overflow-y-auto rounded-md border border-slate-200 bg-white p-2">
          {filtered.map((g) => (
            <div key={g.group} className="mb-2">
              <div className="px-1 py-1 text-xs font-semibold uppercase tracking-wide text-slate-400">
                {g.group}
              </div>
              <div className="flex flex-wrap gap-1">
                {g.categories.map((c) => {
                  const on = p.selectedCats.includes(c.code);
                  return (
                    <button
                      key={c.code}
                      onClick={() => toggleCat(c.code)}
                      title={c.name}
                      className={`rounded-full px-2.5 py-1 text-xs transition ${
                        on
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                      }`}
                    >
                      {c.code}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Date range */}
      <section>
        <label className="mb-2 block text-sm font-semibold text-slate-700">
          Submitted date range
        </label>
        <div className="flex items-center gap-2">
          <input
            type="date"
            value={p.dateStart}
            onChange={(e) => p.setDateStart(e.target.value)}
            className="flex-1 rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm"
          />
          <span className="text-slate-400">→</span>
          <input
            type="date"
            value={p.dateEnd}
            onChange={(e) => p.setDateEnd(e.target.value)}
            className="flex-1 rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm"
          />
        </div>
        <div className="mt-2 flex gap-2">
          {presets.map(([label, days]) => (
            <button
              key={days}
              onClick={() => {
                p.setDateStart(isoDaysAgo(days));
                p.setDateEnd(isoDaysAgo(0));
              }}
              className="rounded-md border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
            >
              Last {label}
            </button>
          ))}
        </div>
      </section>

      {/* Max results */}
      <section>
        <label className="mb-1 block text-sm font-semibold text-slate-700">
          Max papers: <span className="text-indigo-600">{p.maxResults}</span>
        </label>
        <input
          type="range"
          min={1}
          max={100}
          value={p.maxResults}
          onChange={(e) => p.setMaxResults(Number(e.target.value))}
          className="w-full accent-indigo-600"
        />
      </section>

      <button
        onClick={p.onFetch}
        disabled={p.fetching || p.selectedCats.length === 0}
        className="flex items-center justify-center gap-2 rounded-md bg-slate-800 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-900 disabled:opacity-40"
      >
        {p.fetching ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Download className="h-4 w-4" />
        )}
        Fetch papers
      </button>

      <hr className="border-slate-200" />

      {/* LLM backend */}
      <section>
        <label className="mb-2 block text-sm font-semibold text-slate-700">
          LLM backend
        </label>
        <select
          value={p.provider}
          onChange={(e) => p.setProvider(e.target.value)}
          className="mb-2 w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm"
        >
          {p.providers.map((pr) => (
            <option key={pr.name} value={pr.name} disabled={!pr.available}>
              {pr.label}
              {pr.default ? " — default" : ""}
              {pr.available ? "" : " (unavailable)"}
            </option>
          ))}
        </select>
        <select
          value={p.model}
          onChange={(e) => p.setModel(e.target.value)}
          disabled={!activeProvider?.models.length}
          className="w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm disabled:bg-slate-50"
        >
          {activeProvider?.models.length ? (
            activeProvider.models.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))
          ) : (
            <option value="">No models available</option>
          )}
        </select>
        {activeProvider?.note && (
          <p className="mt-1 text-xs text-amber-600">{activeProvider.note}</p>
        )}
      </section>

      {/* Output modes */}
      <section>
        <label className="mb-2 block text-sm font-semibold text-slate-700">
          Output (LaTeX + PDF)
        </label>
        <div className="flex flex-col gap-1.5">
          {(
            [
              ["summary", "Weekly Summary"],
              ["review", "Literature Review"],
            ] as [OutputKind, string][]
          ).map(([k, label]) => (
            <label key={k} className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={p.modes.includes(k)}
                onChange={() => toggleMode(k)}
                className="h-4 w-4 accent-indigo-600"
              />
              {label}
            </label>
          ))}
        </div>
      </section>

      <button
        onClick={p.onGenerate}
        disabled={
          p.generating ||
          !p.canGenerate ||
          p.modes.length === 0 ||
          !p.model ||
          !activeProvider?.available
        }
        className="flex items-center justify-center gap-2 rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-40"
      >
        {p.generating ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Sparkles className="h-4 w-4" />
        )}
        Generate
      </button>
    </div>
  );
}
