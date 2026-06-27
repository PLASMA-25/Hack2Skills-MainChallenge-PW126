from __future__ import annotations

import asyncio
import logging

from pydantic import BaseModel, Field

from shared.mcp.registry import register_tool

logger = logging.getLogger(__name__)


class WebSearchInput(BaseModel):
    query: str
    max_results: int = Field(default=3, ge=1, le=5)


class WebSearchResult(BaseModel):
    title: str = ""
    snippet: str = ""
    url: str = ""


class WebSearchOutput(BaseModel):
    results: list[WebSearchResult] = []


@register_tool("web_search")
class WebSearchTool:
    async def __call__(self, input: WebSearchInput) -> WebSearchOutput:
        try:
            return await asyncio.wait_for(self._search(input), timeout=2.0)
        except (asyncio.TimeoutError, Exception) as exc:
            logger.warning("Web search failed or timed out: %s", exc)
            return WebSearchOutput(results=[])

    async def _search(self, input: WebSearchInput) -> WebSearchOutput:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS

        loop = asyncio.get_event_loop()
        raw = await loop.run_in_executor(
            None,
            lambda: DDGS().text(input.query, max_results=input.max_results),
        )
        results = [
            WebSearchResult(
                title=r.get("title", ""),
                snippet=r.get("body", ""),
                url=r.get("href", ""),
            )
            for r in (raw or [])
        ]
        return WebSearchOutput(results=results)


async def search_exam_context(exam_type: str | None, topic: str = "wellness tips") -> str:
    """Quick helper: search for exam-specific context, return snippet text or empty string."""
    if not exam_type:
        return ""
    tool = WebSearchTool()
    query = f"{exam_type} exam preparation {topic} India"
    out = await tool(WebSearchInput(query=query, max_results=3))
    if not out.results:
        return ""
    return "\n".join(f"- {r.snippet}" for r in out.results if r.snippet)
