"""POST /api/generate — stream generation progress over Server-Sent Events."""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from sse_starlette.sse import EventSourceResponse

from .. import store
from ..latex import (
    CompileError,
    build_bib,
    compile_pdf,
    render_tex,
    write_artifacts,
)
from ..llm.base import LLMError
from ..llm.registry import get_provider
from ..schemas import GenerateRequest, OutputKind
from ..summarize import (
    build_literature_review,
    build_weekly_summary,
    summarize_paper,
)

router = APIRouter(prefix="/api", tags=["generate"])

_LABELS = {"summary": "Weekly Summary", "review": "Literature Review"}


def _sse(event: str, **data) -> dict:
    return {"event": event, "data": json.dumps(data)}


@router.post("/generate")
async def generate(req: GenerateRequest) -> EventSourceResponse:
    async def stream() -> AsyncIterator[dict]:
        run_id = req.run_id
        mode_list: list[OutputKind] = [m for m in req.modes if m in _LABELS]
        run = store.get_run(run_id)
        if run is None:
            yield _sse("error", message=f"Run {run_id} not found.")
            return
        if not mode_list:
            yield _sse("error", message="No valid output modes requested.")
            return

        papers = store.get_papers(run_id)
        if not papers:
            yield _sse("error", message="This run has no papers to summarize.")
            return

        try:
            prov = get_provider(req.provider)
        except ValueError as exc:
            yield _sse("error", message=str(exc))
            return

        total = len(papers)
        yield _sse(
            "progress",
            stage="summarizing",
            current=0,
            total=total,
            message=f"Summarizing {total} papers with {req.provider}/{req.model}...",
        )

        # 1) Per-paper summaries (each feeds the aggregate prompts).
        for i, paper in enumerate(papers, 1):
            try:
                pp = await summarize_paper(prov, req.model, paper)
            except LLMError as exc:
                yield _sse("error", message=f"LLM error on paper {paper.arxiv_id}: {exc}")
                return
            paper.per_paper = pp
            if paper.id is not None:
                store.update_paper_summary(paper.id, pp)
            yield _sse(
                "progress",
                stage="summarizing",
                current=i,
                total=total,
                message=f"[{i}/{total}] {paper.title[:70]}",
            )

        meta = {
            "date_start": run.date_start,
            "date_end": run.date_end,
            "topics_str": ", ".join(run.categories),
            "provider": req.provider,
            "model": req.model,
        }
        bib = build_bib(papers)

        # 2) Aggregate outputs (weekly summary and/or literature review).
        for mode in mode_list:
            label = _LABELS[mode]
            out_id = store.create_output(run_id, mode, req.provider, req.model)
            yield _sse("progress", stage="writing", message=f"Writing {label}...")

            try:
                if mode == "summary":
                    content = await build_weekly_summary(
                        prov, req.model, papers, run.categories, run.date_start, run.date_end
                    )
                else:
                    content = await build_literature_review(prov, req.model, papers)

                tex = render_tex(mode, content, papers, meta)
                tex_path, bib_path = write_artifacts(run_id, out_id, mode, tex, bib)

                yield _sse("progress", stage="compiling", message=f"Compiling {label} PDF...")
                pdf_path = None
                status = "done"
                error = None
                try:
                    pdf = await run_in_threadpool(compile_pdf, tex_path)
                    pdf_path = str(pdf)
                except CompileError as exc:
                    status = "tex_only"
                    error = str(exc)

                store.finalize_output(
                    out_id,
                    content=content,
                    tex_path=str(tex_path),
                    bib_path=str(bib_path),
                    pdf_path=pdf_path,
                    status=status,
                    error=error,
                )
            except asyncio.CancelledError:
                store.finalize_output(
                    out_id,
                    content=None,
                    tex_path=None,
                    bib_path=None,
                    pdf_path=None,
                    status="cancelled",
                    error="Generation stream was cancelled.",
                )
                raise
            except Exception as exc:  # noqa: BLE001 — never leave an output at 'pending'
                # Covers LLM errors, malformed model output, render failures, etc.
                store.finalize_output(
                    out_id, content=None, tex_path=None, bib_path=None,
                    pdf_path=None, status="error",
                    error=f"{type(exc).__name__}: {exc}",
                )
            rec = store.get_output(out_id)
            yield _sse("output", output=rec.model_dump())

        yield _sse("done", run_id=req.run_id)

    return EventSourceResponse(stream())
