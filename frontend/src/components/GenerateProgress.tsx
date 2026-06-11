import { Loader2 } from "lucide-react";
import type { ProgressEvent } from "../types";

export default function GenerateProgress({
  progress,
  error,
}: {
  progress: ProgressEvent | null;
  error: string | null;
}) {
  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
        <span className="font-semibold">Error:</span> {error}
      </div>
    );
  }
  if (!progress) return null;

  const pct =
    progress.total && progress.total > 0
      ? Math.round(((progress.current ?? 0) / progress.total) * 100)
      : null;

  return (
    <div className="rounded-lg border border-indigo-200 bg-indigo-50 p-3">
      <div className="flex items-center gap-2 text-sm text-indigo-800">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span className="font-medium capitalize">{progress.stage}</span>
        <span className="truncate text-indigo-600">— {progress.message}</span>
      </div>
      {pct !== null && (
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-indigo-200">
          <div
            className="h-full bg-indigo-600 transition-all"
            style={{ width: `${pct}%` }}
          />
        </div>
      )}
    </div>
  );
}
