"""Prompt construction + LLM orchestration.

The LLM always returns structured JSON (never raw LaTeX). Python then renders
that JSON into LaTeX templates, which keeps output well-formed and avoids
injection of stray LaTeX control sequences.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .llm.base import LLMError, LLMProvider
from .schemas import Paper

# --- JSON extraction ----------------------------------------------------------

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def _parse_json_object(text: str) -> dict[str, Any]:
    data = json.loads(text)
    if not isinstance(data, dict):
        raise LLMError("Model returned valid JSON, but not a JSON object.")
    return data


def extract_json(text: str) -> dict[str, Any]:
    """Best-effort parse of a JSON object out of an LLM response."""
    text = text.strip()
    try:
        return _parse_json_object(text)
    except json.JSONDecodeError:
        pass

    m = _FENCE_RE.search(text)
    if m:
        try:
            return _parse_json_object(m.group(1))
        except json.JSONDecodeError:
            pass

    # Fall back to the first balanced-looking {...} span.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            return _parse_json_object(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise LLMError("Model did not return valid JSON.\n\n" + text[:500])


# Strip arxiv identifiers (e.g. "2606.11190", "arXiv:2606.11190v2") from prose as
# a safety net — citations are rendered from paper_ids, never raw ids in the text.
_ARXIV_ID_RE = re.compile(
    r"\(?\s*(?:arxiv[:\s]*)?\b\d{4}\.\d{4,5}(?:v\d+)?\b\s*\)?", re.IGNORECASE
)


def strip_identifiers(text: str) -> str:
    if not text:
        return text
    t = _ARXIV_ID_RE.sub(" ", text)          # space, so adjacent words don't merge
    t = re.sub(r"\(\s*\)", "", t)            # empty parens left behind
    t = re.sub(r"\s+([.,;:)])", r"\1", t)    # stray space before punctuation
    t = re.sub(r"[ \t]{2,}", " ", t)          # collapse runs of spaces
    return t.strip()


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _as_text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _text_from_mapping(value: dict[str, Any], *keys: str) -> str:
    for key in keys:
        text = _as_text(value.get(key))
        if text:
            return text
    return ""


def _paper_ids(value: Any, known: set[str]) -> list[str]:
    ids = []
    for raw in _as_list(value):
        paper_id = str(raw).strip()
        if paper_id in known and paper_id not in ids:
            ids.append(paper_id)
    return ids


def _normalize_weekly(data: dict[str, Any], papers: list[Paper]) -> dict[str, Any]:
    known = {p.arxiv_id for p in papers}
    themes = []
    for item in _as_list(data.get("themes")):
        if isinstance(item, dict):
            title = _text_from_mapping(item, "title", "theme")
            body = _text_from_mapping(item, "body", "text", "summary", "callout")
            paper_ids = _paper_ids(item.get("paper_ids"), known)
        else:
            title = ""
            body = _as_text(item)
            paper_ids = []
        if title or body:
            themes.append({"title": title, "body": body, "paper_ids": paper_ids})

    highlights = []
    for item in _as_list(data.get("highlights")):
        if isinstance(item, dict):
            text = _text_from_mapping(item, "callout", "highlight", "body", "text", "summary")
        else:
            text = _as_text(item)
        if text:
            highlights.append(text)

    return {
        "title": _as_text(data.get("title")) or "Weekly Arxiv Summary",
        "overview": _as_text(data.get("overview")),
        "themes": themes,
        "highlights": highlights,
    }


def _normalize_review(data: dict[str, Any], papers: list[Paper]) -> dict[str, Any]:
    known = {p.arxiv_id for p in papers}
    paragraphs = []
    for item in _as_list(data.get("paragraphs")):
        if isinstance(item, dict):
            body = _text_from_mapping(item, "body", "text", "summary")
            paper_ids = _paper_ids(item.get("paper_ids"), known)
        else:
            body = _as_text(item)
            paper_ids = []
        body = strip_identifiers(body)
        if body:
            paragraphs.append({"body": body, "paper_ids": paper_ids})

    return {
        "title": strip_identifiers(_as_text(data.get("title"))) or "Literature Review",
        "abstract": strip_identifiers(_as_text(data.get("abstract"))),
        "introduction": strip_identifiers(_as_text(data.get("introduction"))),
        "paragraphs": paragraphs,
        "conclusion": strip_identifiers(_as_text(data.get("conclusion"))),
    }


# --- per-paper summary --------------------------------------------------------

_PAPER_SYSTEM = (
    "You are a meticulous research assistant. You read arxiv abstracts and produce "
    "concise, technically accurate summaries. Always respond with a single JSON object."
)


def _paper_prompt(paper: Paper) -> str:
    return (
        "Summarize the following arxiv paper from its abstract.\n\n"
        f"Title: {paper.title}\n"
        f"Authors: {', '.join(paper.authors)}\n"
        f"Categories: {', '.join(paper.categories)}\n"
        f"Abstract: {paper.abstract}\n\n"
        "Return JSON with exactly these keys:\n"
        '{"summary": "2-3 sentence plain-English summary",\n'
        ' "contribution": "the key technical contribution in one sentence",\n'
        ' "why_it_matters": "why this is interesting or useful in one sentence"}'
    )


async def summarize_paper(
    provider: LLMProvider, model: str, paper: Paper
) -> dict[str, Any]:
    raw = await provider.generate(
        system=_PAPER_SYSTEM,
        prompt=_paper_prompt(paper),
        model=model,
        temperature=0.2,
        max_tokens=512,
        json_mode=True,
    )
    data = extract_json(raw)
    return {
        "summary": str(data.get("summary", "")).strip(),
        "contribution": str(data.get("contribution", "")).strip(),
        "why_it_matters": str(data.get("why_it_matters", "")).strip(),
    }


# --- aggregate: weekly summary ------------------------------------------------

_AGG_SYSTEM = (
    "You are a senior researcher writing for colleagues. You synthesize a set of "
    "paper summaries into a coherent overview. Always respond with a single JSON object. "
    "Refer to papers by their arxiv_id in any *paper_ids* arrays."
)


def _papers_digest(papers: list[Paper]) -> str:
    lines = []
    for p in papers:
        pp = p.per_paper or {}
        lines.append(
            f"- arxiv_id: {p.arxiv_id}\n"
            f"  title: {p.title}\n"
            f"  summary: {pp.get('summary', p.abstract[:300])}\n"
            f"  contribution: {pp.get('contribution', '')}"
        )
    return "\n".join(lines)


def _weekly_prompt(papers: list[Paper], topics: list[str], date_start: str, date_end: str) -> str:
    return (
        f"Write a weekly research summary covering arxiv topics {', '.join(topics)} "
        f"for papers submitted between {date_start} and {date_end}.\n\n"
        f"Here are the {len(papers)} papers with their summaries:\n"
        f"{_papers_digest(papers)}\n\n"
        "Return JSON with exactly these keys:\n"
        '{"title": "a short title for this week\'s summary",\n'
        ' "overview": "2-4 sentence high-level overview of the week",\n'
        ' "themes": [{"title": "theme name", "body": "1-2 paragraph discussion grouping related papers",'
        ' "paper_ids": ["arxiv_id", ...]}],\n'
        ' "highlights": ["1-2 sentence callout of a notable paper", ...]}'
    )


async def build_weekly_summary(
    provider: LLMProvider,
    model: str,
    papers: list[Paper],
    topics: list[str],
    date_start: str,
    date_end: str,
) -> dict[str, Any]:
    raw = await provider.generate(
        system=_AGG_SYSTEM,
        prompt=_weekly_prompt(papers, topics, date_start, date_end),
        model=model,
        temperature=0.4,
        max_tokens=3072,
        json_mode=True,
    )
    data = extract_json(raw)
    return _normalize_weekly(data, papers)


# --- aggregate: literature review ---------------------------------------------


def _review_prompt(papers: list[Paper]) -> str:
    return (
        "Write a formal academic literature review that synthesizes the following papers. "
        "Use a scholarly, third-person register throughout.\n\n"
        "Strict style rules — follow them exactly:\n"
        "- Do NOT mention any paper identifier (e.g. 2606.11190 or arXiv:2606.11190) anywhere in the prose.\n"
        "- Do NOT mention arxiv category codes (e.g. cs.AI, cs.LG) or phrases like "
        "\"the intersection of cs.AI and cs.LG\".\n"
        "- Do NOT mention submission dates, years, or any time window.\n"
        "- Refer to each work by its scientific contribution, not by identifiers. "
        "Citations are rendered separately from the paper_ids you supply.\n"
        "- Devote exactly ONE well-developed paragraph to each paper.\n\n"
        f"Papers:\n{_papers_digest(papers)}\n\n"
        "Return JSON with exactly these keys:\n"
        '{"title": "a descriptive, formal review title (no dates, no category codes)",\n'
        ' "abstract": "a formal 3-5 sentence abstract synthesizing the body of work",\n'
        ' "introduction": "one formal paragraph framing the research area and its motivation",\n'
        ' "paragraphs": [{"body": "exactly one formal paragraph summarizing a single paper and '
        'situating it within the broader area; no identifiers, categories, or dates", '
        '"paper_ids": ["arxiv_id"]}],\n'
        ' "conclusion": "one formal paragraph synthesizing the themes and outlining future directions"}'
    )


async def build_literature_review(
    provider: LLMProvider,
    model: str,
    papers: list[Paper],
) -> dict[str, Any]:
    raw = await provider.generate(
        system=_AGG_SYSTEM,
        prompt=_review_prompt(papers),
        model=model,
        temperature=0.4,
        max_tokens=4096,
        json_mode=True,
    )
    data = extract_json(raw)
    return _normalize_review(data, papers)
