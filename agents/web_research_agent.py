from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List
import contextlib
import io
import re
import urllib.request

from agents.base import BaseAgent
from agents.messages import AgentMessage


_UA = "Mozilla/5.0 (compatible; AgenticAI/1.0; +https://example.invalid)"


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _ddg_text_search(query: str, max_results: int) -> List[Dict[str, str]]:
    try:
        from ddgs import DDGS  # type: ignore
    except ImportError:
        from duckduckgo_search import DDGS  # type: ignore

    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        with DDGS() as ddgs:
            try:
                return list(ddgs.text(query, max_results=max_results))
            except TypeError:
                return list(ddgs.text(query, max_results))


def _fetch_url(url: str, *, timeout_s: int = 15, max_bytes: int = 1_000_000) -> Dict[str, Any]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            content_type = str(resp.headers.get("Content-Type", "") or "")
            raw = resp.read(max_bytes)
            charset = getattr(resp.headers, "get_content_charset", lambda: None)() or "utf-8"
            text = raw.decode(charset, errors="ignore")
            return {"ok": True, "content_type": content_type, "text": text}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _html_to_text(html: str, *, max_chars: int) -> str:
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = " ".join(soup.stripped_strings)
        text = re.sub(r"\\s+", " ", text).strip()
        return text[:max_chars]
    except Exception:
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"\\s+", " ", text).strip()
        return text[:max_chars]


@dataclass
class WebResearchAgent(BaseAgent):
    name: str = "web_research"

    def handle(self, message: AgentMessage, executor) -> List[AgentMessage]:
        if message.kind != "request":
            return []

        query = str(message.payload.get("query", "") or "").strip()
        urls = message.payload.get("urls") or []
        max_results = _safe_int(message.payload.get("max_results"), 5)
        max_chars = _safe_int(message.payload.get("max_chars_per_source"), 4000)

        if not query and not urls:
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient=message.sender,
                    kind="response",
                    text="Missing 'query' (or 'urls') for web research.",
                    payload={"ok": False},
                )
            ]

        search_results: List[Dict[str, str]] = []
        if query and not urls:
            try:
                search_results = _ddg_text_search(query, max_results=max_results)
            except Exception as e:
                return [
                    AgentMessage.new(
                        conversation_id=message.conversation_id,
                        sender=self.name,
                        recipient=message.sender,
                        kind="response",
                        text=f"Search failed: {e}. Provide explicit URLs via payload['urls'].",
                        payload={"ok": False, "error": str(e), "query": query, "results": []},
                    )
                ]

            urls = []
            for r in search_results:
                href = r.get("href") or r.get("url") or r.get("link") or ""
                href = str(href).strip()
                if href:
                    urls.append(href)

        results: List[Dict[str, Any]] = []
        for idx, url in enumerate(urls[:max_results], 1):
            fetched = _fetch_url(url)
            if not fetched.get("ok"):
                results.append(
                    {
                        "rank": idx,
                        "url": url,
                        "ok": False,
                        "error": fetched.get("error", "unknown error"),
                    }
                )
                continue

            content_type = str(fetched.get("content_type", "") or "")
            html = str(fetched.get("text", "") or "")
            text = _html_to_text(html, max_chars=max_chars)

            results.append(
                {
                    "rank": idx,
                    "url": url,
                    "ok": True,
                    "content_type": content_type,
                    "extracted_text": text,
                }
            )

        payload: Dict[str, Any] = {
            "ok": True,
            "query": query,
            "search_results": search_results,
            "results": results,
        }
        return [
            AgentMessage.new(
                conversation_id=message.conversation_id,
                sender=self.name,
                recipient=message.sender,
                kind="response",
                text=f"Collected {len(results)} sources for query: {query}"
                if query
                else f"Collected {len(results)} sources.",
                payload=payload,
            )
        ]
