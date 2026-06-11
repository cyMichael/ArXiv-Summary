"""Fetch arxiv papers by category + submitted-date range via the `arxiv` package."""

from __future__ import annotations

from datetime import date, datetime

import arxiv

from .schemas import Paper

_client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)


def _build_query(categories: list[str], date_start: str, date_end: str) -> str:
    cat_clause = " OR ".join(f"cat:{c}" for c in categories)
    start = date.fromisoformat(date_start).strftime("%Y%m%d") + "0000"
    end = date.fromisoformat(date_end).strftime("%Y%m%d") + "2359"
    return f"({cat_clause}) AND submittedDate:[{start} TO {end}]"


def _short_id(entry_id: str) -> str:
    # entry_id looks like http://arxiv.org/abs/2401.12345v2 -> 2401.12345
    raw = entry_id.rsplit("/", 1)[-1]
    if "v" in raw:
        base, _, ver = raw.rpartition("v")
        if ver.isdigit():
            return base
    return raw


def fetch_papers(
    categories: list[str], date_start: str, date_end: str, max_results: int
) -> list[Paper]:
    """Synchronous fetch. Call via run_in_threadpool from async routes."""
    query = _build_query(categories, date_start, date_end)
    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending,
    )

    papers: list[Paper] = []
    for result in _client.results(search):
        published = result.published
        published_str = (
            published.date().isoformat()
            if isinstance(published, datetime)
            else str(published)
        )
        papers.append(
            Paper(
                arxiv_id=_short_id(result.entry_id),
                title=result.title.strip().replace("\n", " "),
                authors=[a.name for a in result.authors],
                abstract=result.summary.strip().replace("\n", " "),
                categories=list(result.categories),
                published=published_str,
                pdf_url=result.pdf_url or "",
                abs_url=result.entry_id,
            )
        )
    return papers
