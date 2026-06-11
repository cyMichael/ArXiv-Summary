"""Pydantic request/response models for the API."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

OutputKind = Literal["summary", "review"]


# ---- requests ----------------------------------------------------------------


class FetchRequest(BaseModel):
    categories: list[str] = Field(..., min_length=1)
    date_start: str  # YYYY-MM-DD inclusive
    date_end: str    # YYYY-MM-DD inclusive
    max_results: int = Field(default=30, ge=1, le=200)


class GenerateRequest(BaseModel):
    run_id: int
    modes: list[OutputKind] = Field(..., min_length=1)
    provider: str = "ollama"
    model: str


# ---- responses ---------------------------------------------------------------


class Paper(BaseModel):
    id: Optional[int] = None
    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    categories: list[str]
    published: str
    pdf_url: str
    abs_url: str
    per_paper: Optional[dict] = None


class RunSummary(BaseModel):
    id: int
    created_at: str
    categories: list[str]
    date_start: str
    date_end: str
    max_results: int
    paper_count: int
    status: str


class FetchResponse(BaseModel):
    run: RunSummary
    papers: list[Paper]


class OutputRecord(BaseModel):
    id: int
    run_id: int
    kind: OutputKind
    provider: str
    model: str
    content: Optional[dict] = None
    status: str
    error: Optional[str] = None
    created_at: str
    has_tex: bool = False
    has_pdf: bool = False
    has_bib: bool = False


class RunDetail(BaseModel):
    run: RunSummary
    papers: list[Paper]
    outputs: list[OutputRecord]


class ProviderInfo(BaseModel):
    name: str
    label: str
    available: bool
    default: bool
    models: list[str]
    note: Optional[str] = None
