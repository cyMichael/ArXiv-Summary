import type { OutputRecord } from "../types";

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function asList(value: unknown): unknown[] {
  if (value == null) return [];
  return Array.isArray(value) ? value : [value];
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asText(value: unknown): string {
  return value == null ? "" : String(value);
}

function textFromValue(value: unknown, keys: string[]): string {
  const record = asRecord(value);
  if (Object.keys(record).length) {
    for (const key of keys) {
      const text = asText(record[key]).trim();
      if (text) return text;
    }
    return "";
  }
  return asText(value).trim();
}

function paperIds(value: unknown): string[] {
  return asList(value).map((id) => asText(id).trim()).filter(Boolean);
}

function arxivUrl(id: string): string {
  return `https://arxiv.org/abs/${encodeURI(id)}`;
}

function RelatedLinks({ ids }: { ids: string[] }) {
  if (!ids.length) return null;
  return (
    <p className="mt-1 text-xs text-slate-400">
      Related:{" "}
      {ids.map((id, i) => (
        <span key={id}>
          {i > 0 ? ", " : ""}
          <a
            href={arxivUrl(id)}
            target="_blank"
            rel="noreferrer"
            className="text-indigo-600 hover:text-indigo-800 hover:underline"
          >
            arXiv:{id}
          </a>
        </span>
      ))}
    </p>
  );
}

/** Renders the structured JSON content of an output in a readable layout. */
export default function SummaryView({ output }: { output: OutputRecord }) {
  const c = output.content;
  if (!c) {
    return (
      <p className="text-sm text-slate-400">No rendered content available.</p>
    );
  }

  if (output.kind === "summary") {
    const themes = asArray(c.themes);
    const highlights = asList(c.highlights)
      .map((h) => textFromValue(h, ["callout", "highlight", "body", "text", "summary"]))
      .filter(Boolean);

    return (
      <article className="prose-sm max-w-none text-slate-700">
        <h2 className="text-lg font-bold text-slate-900">
          {c.title ?? "Weekly Summary"}
        </h2>
        {c.overview && <p className="mt-2 leading-relaxed">{c.overview}</p>}
        {themes.map((rawTheme, i) => {
          const t = asRecord(rawTheme);
          const body =
            typeof rawTheme === "string"
              ? rawTheme
              : textFromValue(t, ["body", "text", "summary", "callout"]);
          const relatedIds = paperIds(t.paper_ids);
          return (
            <div key={i} className="mt-4">
              {asText(t.title) && (
                <h3 className="font-semibold text-slate-800">{asText(t.title)}</h3>
              )}
              {body && <p className="mt-1 whitespace-pre-wrap leading-relaxed">{body}</p>}
              <RelatedLinks ids={relatedIds} />
            </div>
          );
        })}
        {highlights.length > 0 && (
          <div className="mt-4">
            <h3 className="font-semibold text-slate-800">Highlights</h3>
            <ul className="mt-1 list-disc pl-5">
              {highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          </div>
        )}
      </article>
    );
  }

  // review
  const paragraphs = asArray(c.paragraphs)
    .map((rawParagraph) => {
      const p = asRecord(rawParagraph);
      const body =
        typeof rawParagraph === "string"
          ? rawParagraph
          : textFromValue(p, ["body", "text", "summary"]);
      return { body, relatedIds: paperIds(p.paper_ids) };
    })
    .filter((p) => p.body);

  return (
    <article className="prose-sm max-w-none text-slate-700">
      <h2 className="text-lg font-bold text-slate-900">
        {c.title ?? "Literature Review"}
      </h2>
      {c.abstract && (
        <p className="mt-2 italic leading-relaxed text-slate-600">{c.abstract}</p>
      )}
      {c.introduction && (
        <div className="mt-4">
          <h3 className="font-semibold text-slate-800">Introduction</h3>
          <p className="mt-1 whitespace-pre-wrap leading-relaxed">
            {c.introduction}
          </p>
        </div>
      )}
      {paragraphs.length > 0 && (
        <div className="mt-4">
          <h3 className="font-semibold text-slate-800">Review of the Literature</h3>
          {paragraphs.map((paragraph, i) => (
            <div key={i} className="mt-2">
              <p className="whitespace-pre-wrap leading-relaxed">{paragraph.body}</p>
              <RelatedLinks ids={paragraph.relatedIds} />
            </div>
          ))}
        </div>
      )}
      {c.conclusion && (
        <div className="mt-4">
          <h3 className="font-semibold text-slate-800">
            Conclusion and Future Directions
          </h3>
          <p className="mt-1 whitespace-pre-wrap leading-relaxed">
            {c.conclusion}
          </p>
        </div>
      )}
    </article>
  );
}
