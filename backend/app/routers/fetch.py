"""POST /api/fetch — create a run and pull matching arxiv papers into SQLite."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from .. import store
from ..arxiv_client import fetch_papers
from ..categories import VALID_CODES
from ..schemas import FetchRequest, FetchResponse

router = APIRouter(prefix="/api", tags=["fetch"])


@router.post("/fetch", response_model=FetchResponse)
async def fetch(req: FetchRequest) -> FetchResponse:
    unknown = [c for c in req.categories if c not in VALID_CODES]
    if unknown:
        raise HTTPException(400, f"Unknown categories: {unknown}")
    if req.date_start > req.date_end:
        raise HTTPException(400, "date_start must be on or before date_end.")

    run_id = store.create_run(
        req.categories, req.date_start, req.date_end, req.max_results
    )

    try:
        papers = await run_in_threadpool(
            fetch_papers,
            req.categories,
            req.date_start,
            req.date_end,
            req.max_results,
        )
    except Exception as exc:  # noqa: BLE001 — surface arxiv errors to the client
        store.set_run_status(run_id, "error")
        raise HTTPException(502, f"arxiv fetch failed: {exc}") from exc

    store.add_papers(run_id, papers)
    store.set_run_paper_count(run_id, len(papers))
    store.set_run_status(run_id, "fetched")

    run = store.get_run(run_id)
    return FetchResponse(run=run, papers=store.get_papers(run_id))
