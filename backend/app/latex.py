"""Render structured LLM output into LaTeX, build a .bib, and compile with Tectonic."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import jinja2

from .config import OUTPUTS_DIR, TEMPLATES_DIR, settings
from .schemas import Paper


class CompileError(RuntimeError):
    pass


# --- LaTeX-safe Jinja environment ---------------------------------------------

_LATEX_SUBS = [
    (re.compile(r"\\"), r"\\textbackslash{}"),
    (re.compile(r"([&%$#_{}])"), r"\\\1"),
    (re.compile(r"~"), r"\\textasciitilde{}"),
    (re.compile(r"\^"), r"\\textasciicircum{}"),
]


def latex_escape(value: Any) -> str:
    text = "" if value is None else str(value)
    for pattern, repl in _LATEX_SUBS:
        text = pattern.sub(repl, text)
    return text


_env = jinja2.Environment(
    block_start_string=r"\BLOCK{",
    block_end_string="}",
    variable_start_string=r"\VAR{",
    variable_end_string="}",
    comment_start_string=r"\#{",
    comment_end_string="}",
    trim_blocks=True,
    lstrip_blocks=True,
    autoescape=False,
    loader=jinja2.FileSystemLoader(str(TEMPLATES_DIR)),
)
_env.filters["latex"] = latex_escape


# --- citation keys + bibliography ---------------------------------------------


def cite_key(arxiv_id: str) -> str:
    return "p" + re.sub(r"\W", "", arxiv_id)


def build_bib(papers: list[Paper]) -> str:
    entries = []
    for p in papers:
        authors = " and ".join(p.authors) if p.authors else "Anonymous"
        year = p.published[:4] if p.published else ""
        primary = p.categories[0] if p.categories else ""
        # Title/author are typeset by LaTeX via the bib style, so escape specials.
        entries.append(
            f"@misc{{{cite_key(p.arxiv_id)},\n"
            f"  title = {{{latex_escape(p.title)}}},\n"
            f"  author = {{{latex_escape(authors)}}},\n"
            f"  year = {{{year}}},\n"
            f"  eprint = {{{p.arxiv_id}}},\n"
            f"  archivePrefix = {{arXiv}},\n"
            f"  primaryClass = {{{primary}}},\n"
            f"  url = {{{p.abs_url}}}\n"
            f"}}"
        )
    return "\n\n".join(entries) + "\n"


# --- context preparation ------------------------------------------------------


def _cite_keys_for(paper_ids, known: set[str]) -> list[str]:
    # paper_ids may be a list, a single value, or missing — normalize defensively.
    if paper_ids is None:
        paper_ids = []
    elif not isinstance(paper_ids, list):
        paper_ids = [paper_ids]
    keys = []
    for pid in paper_ids:
        pid = str(pid).strip()
        if pid in known:
            keys.append(cite_key(pid))
    return keys


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _prep_weekly(content: dict, papers: list[Paper], meta: dict) -> dict:
    known = {p.arxiv_id for p in papers}
    themes = []
    for t in _as_list(content.get("themes")):
        if isinstance(t, dict):
            title = str(t.get("title") or "")
            body = str(t.get("body") or t.get("text") or "")
            pids = t.get("paper_ids")
        elif isinstance(t, str):
            title, body, pids = "", t, None
        else:
            continue
        if body.strip() or title.strip():
            themes.append(
                {"title": title, "body": body, "cite_keys": _cite_keys_for(pids, known)}
            )
    highlights = [str(h) for h in _as_list(content.get("highlights")) if h]
    return {
        "title": str(content.get("title") or "Weekly Arxiv Summary"),
        "overview": str(content.get("overview") or ""),
        "themes": themes,
        "highlights": highlights,
        "papers": papers,
        "meta": meta,
        "cite_key": cite_key,
    }


def _prep_review(content: dict, papers: list[Paper], meta: dict) -> dict:
    known = {p.arxiv_id for p in papers}
    raw_paras = _as_list(content.get("paragraphs"))
    paragraphs = []
    for i, para in enumerate(raw_paras):
        # The model may emit a {body, paper_ids} object or just a plain string.
        if isinstance(para, dict):
            body = str(para.get("body") or para.get("text") or "")
            pids = para.get("paper_ids")
        elif isinstance(para, str):
            body, pids = para, None
        else:
            continue
        keys = _cite_keys_for(pids, known)
        # Fall back to positional pairing when paper_ids are omitted/garbled but
        # there is one paragraph per paper.
        if not keys and len(raw_paras) == len(papers) and i < len(papers):
            keys = [cite_key(papers[i].arxiv_id)]
        if body.strip():
            paragraphs.append({"body": body, "cite_keys": keys})
    return {
        "title": str(content.get("title") or "Literature Review"),
        "abstract": str(content.get("abstract") or ""),
        "introduction": str(content.get("introduction") or ""),
        "paragraphs": paragraphs,
        "conclusion": str(content.get("conclusion") or ""),
        "papers": papers,
        "meta": meta,
        "cite_key": cite_key,
    }


# --- public API ---------------------------------------------------------------


def render_tex(kind: str, content: dict, papers: list[Paper], meta: dict) -> str:
    if kind == "summary":
        template = _env.get_template("weekly_summary.tex.j2")
        ctx = _prep_weekly(content, papers, meta)
    elif kind == "review":
        template = _env.get_template("literature_review.tex.j2")
        ctx = _prep_review(content, papers, meta)
    else:
        raise ValueError(f"Unknown kind '{kind}'")
    return template.render(**ctx)


def run_dir(run_id: int) -> Path:
    d = OUTPUTS_DIR / str(run_id)
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_artifacts(
    run_id: int, output_id: int, kind: str, tex: str, bib: str
) -> tuple[Path, Path]:
    """Write <kind>.tex and refs.bib into an output-specific directory."""
    d = run_dir(run_id) / f"{kind}_{output_id}"
    d.mkdir(parents=True, exist_ok=True)
    tex_path = d / f"{kind}.tex"
    bib_path = d / "refs.bib"
    tex_path.write_text(tex, encoding="utf-8")
    bib_path.write_text(bib, encoding="utf-8")
    return tex_path, bib_path


def tectonic_available() -> bool:
    return shutil.which(settings.tectonic_bin) is not None


def compile_pdf(tex_path: Path) -> Path:
    """Compile a .tex to PDF with Tectonic. Raises CompileError on failure."""
    if not tectonic_available():
        raise CompileError(
            f"Tectonic ('{settings.tectonic_bin}') not found on PATH. "
            "Install it with `brew install tectonic`. The .tex file was still saved."
        )
    out_dir = tex_path.parent
    try:
        result = subprocess.run(
            [settings.tectonic_bin, str(tex_path), "--outdir", str(out_dir)],
            capture_output=True,
            text=True,
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        raise CompileError("Tectonic timed out after 300s.") from exc

    if result.returncode != 0:
        raise CompileError(result.stderr[-2500:] or "Tectonic failed with no stderr.")

    pdf_path = tex_path.with_suffix(".pdf")
    if not pdf_path.exists():
        raise CompileError("Tectonic reported success but no PDF was produced.")
    return pdf_path
