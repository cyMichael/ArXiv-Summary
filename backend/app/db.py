"""Thin SQLite wrapper + schema. Stdlib only — no ORM.

Three tables:
  runs    — one row per fetch (topics + date range + status)
  papers  — papers belonging to a run, plus their per-paper LLM summary
  outputs — generated artifacts (weekly summary / literature review) with file paths
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Iterator

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT NOT NULL,
    categories_json TEXT NOT NULL,
    date_start      TEXT NOT NULL,
    date_end        TEXT NOT NULL,
    max_results     INTEGER NOT NULL,
    paper_count     INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'fetched'
);

CREATE TABLE IF NOT EXISTS papers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    arxiv_id        TEXT NOT NULL,
    title           TEXT NOT NULL,
    authors_json    TEXT NOT NULL,
    abstract        TEXT NOT NULL,
    categories_json TEXT NOT NULL,
    published       TEXT NOT NULL,
    pdf_url         TEXT NOT NULL,
    abs_url         TEXT NOT NULL,
    per_paper_json  TEXT
);

CREATE TABLE IF NOT EXISTS outputs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    kind          TEXT NOT NULL,              -- 'summary' | 'review'
    provider      TEXT NOT NULL,
    model         TEXT NOT NULL,
    content_json  TEXT,
    tex_path      TEXT,
    bib_path      TEXT,
    pdf_path      TEXT,
    status        TEXT NOT NULL DEFAULT 'pending',
    error         TEXT,
    created_at    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_papers_run ON papers(run_id);
CREATE INDEX IF NOT EXISTS idx_outputs_run ON outputs(run_id);
"""


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a Row to a dict, decoding any *_json columns."""
    out: dict[str, Any] = {}
    for key in row.keys():
        value = row[key]
        if key.endswith("_json") and value is not None:
            out[key[:-5]] = json.loads(value)
        else:
            out[key] = value
    return out
