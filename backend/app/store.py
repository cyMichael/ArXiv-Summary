"""CRUD helpers over the SQLite tables, returning Pydantic models where useful."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from .db import get_conn, row_to_dict
from .schemas import OutputRecord, Paper, RunDetail, RunSummary


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --- runs ---------------------------------------------------------------------


def create_run(
    categories: list[str], date_start: str, date_end: str, max_results: int
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO runs (created_at, categories_json, date_start, date_end, max_results, status) "
            "VALUES (?, ?, ?, ?, ?, 'fetching')",
            (_now(), json.dumps(categories), date_start, date_end, max_results),
        )
        return int(cur.lastrowid)


def set_run_paper_count(run_id: int, count: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE runs SET paper_count = ? WHERE id = ?", (count, run_id)
        )


def set_run_status(run_id: int, status: str) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE runs SET status = ? WHERE id = ?", (status, run_id))


def get_run(run_id: int) -> Optional[RunSummary]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return RunSummary(**row_to_dict(row)) if row else None


def list_runs() -> list[RunSummary]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM runs ORDER BY id DESC").fetchall()
    return [RunSummary(**row_to_dict(r)) for r in rows]


# --- papers -------------------------------------------------------------------


def add_papers(run_id: int, papers: list[Paper]) -> None:
    with get_conn() as conn:
        conn.executemany(
            "INSERT INTO papers (run_id, arxiv_id, title, authors_json, abstract, "
            "categories_json, published, pdf_url, abs_url, per_paper_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    run_id,
                    p.arxiv_id,
                    p.title,
                    json.dumps(p.authors),
                    p.abstract,
                    json.dumps(p.categories),
                    p.published,
                    p.pdf_url,
                    p.abs_url,
                    json.dumps(p.per_paper) if p.per_paper else None,
                )
                for p in papers
            ],
        )


def get_papers(run_id: int) -> list[Paper]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM papers WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()
    papers = []
    for r in rows:
        d = row_to_dict(r)
        papers.append(
            Paper(
                id=d["id"],
                arxiv_id=d["arxiv_id"],
                title=d["title"],
                authors=d["authors"],
                abstract=d["abstract"],
                categories=d["categories"],
                published=d["published"],
                pdf_url=d["pdf_url"],
                abs_url=d["abs_url"],
                per_paper=d.get("per_paper"),
            )
        )
    return papers


def update_paper_summary(paper_id: int, per_paper: dict) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE papers SET per_paper_json = ? WHERE id = ?",
            (json.dumps(per_paper), paper_id),
        )


# --- outputs ------------------------------------------------------------------


def create_output(run_id: int, kind: str, provider: str, model: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO outputs (run_id, kind, provider, model, status, created_at) "
            "VALUES (?, ?, ?, ?, 'pending', ?)",
            (run_id, kind, provider, model, _now()),
        )
        return int(cur.lastrowid)


def finalize_output(
    output_id: int,
    *,
    content: Optional[dict],
    tex_path: Optional[str],
    bib_path: Optional[str],
    pdf_path: Optional[str],
    status: str,
    error: Optional[str] = None,
) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE outputs SET content_json = ?, tex_path = ?, bib_path = ?, "
            "pdf_path = ?, status = ?, error = ? WHERE id = ?",
            (
                json.dumps(content) if content is not None else None,
                tex_path,
                bib_path,
                pdf_path,
                status,
                error,
                output_id,
            ),
        )


def get_outputs(run_id: int) -> list[OutputRecord]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM outputs WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()
    return [_output_record(row_to_dict(r)) for r in rows]


def get_output_row(output_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM outputs WHERE id = ?", (output_id,)
        ).fetchone()
    return row_to_dict(row) if row else None


def get_output(output_id: int) -> Optional[OutputRecord]:
    d = get_output_row(output_id)
    return _output_record(d) if d else None


def _output_record(d: dict) -> OutputRecord:
    return OutputRecord(
        id=d["id"],
        run_id=d["run_id"],
        kind=d["kind"],
        provider=d["provider"],
        model=d["model"],
        content=d.get("content"),
        status=d["status"],
        error=d.get("error"),
        created_at=d["created_at"],
        has_tex=bool(d.get("tex_path")),
        has_pdf=bool(d.get("pdf_path")),
        has_bib=bool(d.get("bib_path")),
    )


def get_run_detail(run_id: int) -> Optional[RunDetail]:
    run = get_run(run_id)
    if not run:
        return None
    return RunDetail(run=run, papers=get_papers(run_id), outputs=get_outputs(run_id))
