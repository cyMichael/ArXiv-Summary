"""Metadata endpoints: arxiv category taxonomy + LLM provider availability."""

from __future__ import annotations

from fastapi import APIRouter

from ..categories import CATEGORY_GROUPS
from ..llm.registry import describe_providers
from ..schemas import ProviderInfo

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/categories")
async def get_categories() -> list[dict]:
    return CATEGORY_GROUPS


@router.get("/providers", response_model=list[ProviderInfo])
async def get_providers() -> list[ProviderInfo]:
    return await describe_providers()
