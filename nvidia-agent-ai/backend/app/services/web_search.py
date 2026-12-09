"""Replaceable free web-search provider with HTML content extraction and graceful offline handling."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    source_provider: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


class WebSearchProvider(ABC):
    """Abstract interface for replaceable web search backends."""

    @abstractmethod
    async def search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        """Return {'results': [...], 'available': bool, 'warning': str | None}."""


class DuckDuckGoFreeSearchProvider(WebSearchProvider):
    """Free, zero-API-key DuckDuckGo HTML search provider."""

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    async def search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"
        }
        try:
            async with httpx.AsyncClient(
                timeout=settings.web_search_timeout_seconds, follow_redirects=True
            ) as client:
                resp = await client.post(self.SEARCH_URL, data={"q": query}, headers=headers)
                if resp.status_code != 200:
                    return {
                        "results": [],
                        "available": False,
                        "warning": f"Web search returned HTTP {resp.status_code}.",
                    }
                soup = BeautifulSoup(resp.text, "html.parser")
                results: list[dict[str, str]] = []
                for block in soup.select(".result"):
                    a_tag = block.select_one("a.result__a")
                    snippet_tag = block.select_one(".result__snippet")
                    if not a_tag:
                        continue
                    raw_href = a_tag.get("href", "")
                    clean_url = self._unwrap_ddg_url(raw_href)
                    if not clean_url:
                        continue
                    results.append(
                        SearchResult(
                            title=a_tag.get_text(" ", strip=True),
                            url=clean_url,
                            snippet=snippet_tag.get_text(" ", strip=True) if snippet_tag else "",
                            source_provider="duckduckgo",
                        ).to_dict()
                    )
                    if len(results) >= max_results:
                        break
                return {"results": results, "available": True, "warning": None}
        except Exception as exc:
            return {
                "results": [],
                "available": False,
                "warning": f"Web search unavailable ({type(exc).__name__}). Continuing without live web results.",
            }

    @staticmethod
    def _unwrap_ddg_url(href: str) -> str:
        if href.startswith("//"):
            href = "https:" + href
        parsed = urlparse(href)
        if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
            qs = parse_qs(parsed.query)
            if "uddg" in qs and qs["uddg"]:
                return unquote(qs["uddg"][0])
        if href.startswith("http://") or href.startswith("https://"):
            return href
        return ""


class DisabledSearchProvider(WebSearchProvider):
    async def search(self, query: str, max_results: int = 5) -> dict[str, Any]:
        return {
            "results": [],
            "available": False,
            "warning": "Web search is disabled in configuration.",
        }


async def fetch_page_excerpt(url: str, max_chars: int = 2000) -> str:
    """Fetch and extract readable text from a public webpage where permitted."""
    try:
        async with httpx.AsyncClient(
            timeout=settings.web_search_timeout_seconds, follow_redirects=True
        ) as client:
            resp = await client.get(url, headers={"User-Agent": "NVIDIA-Agent-AI/1.0"})
            if resp.status_code != 200 or "text/html" not in resp.headers.get("content-type", ""):
                return ""
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "noscript", "nav", "footer"]):
                tag.decompose()
            text = " ".join(soup.get_text(" ", strip=True).split())
            return text[:max_chars]
    except Exception:
        return ""


def get_search_provider() -> WebSearchProvider:
    if settings.web_search_provider == "disabled":
        return DisabledSearchProvider()
    return DuckDuckGoFreeSearchProvider()
