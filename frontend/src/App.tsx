import { useEffect, useRef, useState } from "react";
import { BookOpen } from "lucide-react";
import { api, streamGenerate, type GenerateStream } from "./api";
import type {
  CategoryGroup,
  OutputKind,
  OutputRecord,
  Paper,
  ProgressEvent,
  ProviderInfo,
  RunSummary,
} from "./types";
import ControlPanel from "./components/ControlPanel";
import PaperList from "./components/PaperList";
import GenerateProgress from "./components/GenerateProgress";
import OutputView from "./components/OutputView";
import ArchiveSidebar from "./components/ArchiveSidebar";

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

export default function App() {
  const [categories, setCategories] = useState<CategoryGroup[]>([]);
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);

  const [selectedCats, setSelectedCats] = useState<string[]>(["cs.AI", "cs.LG"]);
  const [dateStart, setDateStart] = useState(isoDaysAgo(7));
  const [dateEnd, setDateEnd] = useState(isoDaysAgo(0));
  const [maxResults, setMaxResults] = useState(20);
  const [provider, setProvider] = useState("ollama");
  const [model, setModel] = useState("");
  const [modes, setModes] = useState<OutputKind[]>(["summary"]);

  const [papers, setPapers] = useState<Paper[]>([]);
  const [runId, setRunId] = useState<number | null>(null);
  const [outputs, setOutputs] = useState<OutputRecord[]>([]);

  const [fetching, setFetching] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [progress, setProgress] = useState<ProgressEvent | null>(null);
  const [error, setError] = useState<string | null>(null);

  const streamRef = useRef<GenerateStream | null>(null);
  const activeRunIdRef = useRef<number | null>(null);

  const refreshRuns = () => api.runs().then(setRuns).catch(() => {});

  const closeGeneration = () => {
    streamRef.current?.close();
    streamRef.current = null;
    setGenerating(false);
    setProgress(null);
  };

  useEffect(() => {
    api.categories().then(setCategories).catch(() => {});
    api.providers().then(setProviders).catch(() => {});
    refreshRuns();
    return () => streamRef.current?.close();
  }, []);

  useEffect(() => {
    activeRunIdRef.current = runId;
  }, [runId]);

  // Pick a working backend + keep the model valid for it. If the selected
  // provider is unavailable (e.g. no local Ollama on a hosted instance), fall
  // back to the first available provider that has models.
  useEffect(() => {
    if (!providers.length) return;
    const active = providers.find((p) => p.name === provider);
    if (!active || !active.available || !active.models.length) {
      const firstAvail = providers.find((p) => p.available && p.models.length);
      if (firstAvail && firstAvail.name !== provider) {
        setProvider(firstAvail.name);
        return; // re-runs with the new provider
      }
    }
    if (active && active.models.length && !active.models.includes(model)) {
      setModel(active.models[0]);
    }
  }, [providers, provider]); // eslint-disable-line react-hooks/exhaustive-deps

  const onFetch = async () => {
    closeGeneration();
    setFetching(true);
    setError(null);
    setOutputs([]);
    try {
      const res = await api.fetchPapers({
        categories: selectedCats,
        date_start: dateStart,
        date_end: dateEnd,
        max_results: maxResults,
      });
      setPapers(res.papers);
      setRunId(res.run.id);
      refreshRuns();
    } catch (e: any) {
      setError(e.message ?? String(e));
    } finally {
      setFetching(false);
    }
  };

  const onGenerate = () => {
    if (runId == null) return;
    const generationRunId = runId;
    closeGeneration();
    setGenerating(true);
    setError(null);
    setProgress(null);
    setOutputs([]);
    streamRef.current = streamGenerate(
      { run_id: generationRunId, modes, provider, model },
      {
        onProgress: (p) => {
          if (activeRunIdRef.current === generationRunId) setProgress(p);
        },
        onOutput: (o) => {
          if (activeRunIdRef.current === generationRunId) {
            setOutputs((prev) => [...prev, o]);
          }
        },
        onDone: () => {
          if (activeRunIdRef.current !== generationRunId) return;
          streamRef.current = null;
          setGenerating(false);
          setProgress(null);
          refreshRuns();
          api.run(generationRunId).then((d) => setPapers(d.papers));
        },
        onError: (msg) => {
          if (activeRunIdRef.current !== generationRunId) return;
          streamRef.current = null;
          setError(msg);
          setGenerating(false);
          setProgress(null);
        },
      },
    );
  };

  const onSelectRun = async (id: number) => {
    closeGeneration();
    try {
      const detail = await api.run(id);
      setRunId(id);
      setPapers(detail.papers);
      setOutputs(detail.outputs);
      setSelectedCats(detail.run.categories);
      setDateStart(detail.run.date_start);
      setDateEnd(detail.run.date_end);
      setMaxResults(detail.run.max_results);
      setError(null);
      setProgress(null);
    } catch (e: any) {
      setError(e.message ?? String(e));
    }
  };

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Left: controls */}
      <aside className="w-80 shrink-0 overflow-y-auto border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2 border-b border-slate-200 px-4 py-4">
          <BookOpen className="h-5 w-5 text-indigo-600" />
          <h1 className="text-base font-bold text-slate-800">
            Weekly Arxiv Summary
          </h1>
        </div>
        <ControlPanel
          categories={categories}
          providers={providers}
          selectedCats={selectedCats}
          setSelectedCats={setSelectedCats}
          dateStart={dateStart}
          setDateStart={setDateStart}
          dateEnd={dateEnd}
          setDateEnd={setDateEnd}
          maxResults={maxResults}
          setMaxResults={setMaxResults}
          provider={provider}
          setProvider={setProvider}
          model={model}
          setModel={setModel}
          modes={modes}
          setModes={setModes}
          onFetch={onFetch}
          onGenerate={onGenerate}
          fetching={fetching}
          generating={generating}
          canGenerate={papers.length > 0}
        />
      </aside>

      {/* Center: papers + outputs */}
      <main className="flex-1 overflow-y-auto p-6">
        <div className="mx-auto flex max-w-3xl flex-col gap-4">
          <GenerateProgress progress={progress} error={error} />
          {outputs.map((o) => (
            <OutputView key={o.id} output={o} />
          ))}
          <PaperList papers={papers} />
        </div>
      </main>

      {/* Right: archive */}
      <aside className="w-64 shrink-0 overflow-hidden border-l border-slate-200 bg-white">
        <ArchiveSidebar
          runs={runs}
          activeRunId={runId}
          onSelect={onSelectRun}
          onRefresh={refreshRuns}
        />
      </aside>
    </div>
  );
}
