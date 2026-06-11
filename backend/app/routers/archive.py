"""Archive endpoints: list/inspect past runs and download generated artifacts."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse

from .. import store
from ..schemas import RunDetail, RunSummary

router = APIRouter(prefix="/api", tags=["archive"])

_FILE_FIELDS = {"tex": "tex_path", "bib": "bib_path", "pdf": "pdf_path"}
_MEDIA = {"tex": "text/plain", "bib": "text/plain", "pdf": "application/pdf"}


@router.get("/runs", response_model=list[RunSummary])
async def list_runs() -> list[RunSummary]:
    return store.list_runs()


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(run_id: int) -> RunDetail:
    detail = store.get_run_detail(run_id)
    if detail is None:
        raise HTTPException(404, f"Run {run_id} not found.")
    return detail


@router.get("/outputs/{output_id}/tex", response_class=PlainTextResponse)
async def get_output_tex(output_id: int) -> str:
    """Return raw .tex source as text (for the in-app source viewer)."""
    path = _resolve(output_id, "tex")
    return path.read_text(encoding="utf-8")


@router.get("/outputs/{output_id}/file")
async def download_output_file(output_id: int, kind: str = "pdf") -> FileResponse:
    if kind not in _FILE_FIELDS:
        raise HTTPException(400, f"kind must be one of {list(_FILE_FIELDS)}")
    path = _resolve(output_id, kind)
    row = store.get_output_row(output_id)
    filename = f"run{row['run_id']}_{row['kind']}.{kind}"
    disposition = "inline" if kind == "pdf" else "attachment"
    return FileResponse(
        path,
        media_type=_MEDIA[kind],
        filename=filename,
        content_disposition_type=disposition,
    )


def _resolve(output_id: int, kind: str) -> Path:
    row = store.get_output_row(output_id)
    if row is None:
        raise HTTPException(404, f"Output {output_id} not found.")
    raw = row.get(_FILE_FIELDS[kind])
    if not raw:
        raise HTTPException(404, f"No {kind} file for output {output_id}.")
    path = Path(raw)
    if not path.exists():
        raise HTTPException(404, f"{kind} file missing on disk.")
    return path
