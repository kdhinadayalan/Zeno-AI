from dataclasses import dataclass
from datetime import datetime, timezone
import html
import re
from typing import List
from urllib.parse import quote_plus

import httpx


@dataclass
class SearchHit:
    title: str
    url: str
    publisher: str
    snippet: str
    accessed_at: str


async def search_free_web(query: str, max_results: int = 5) -> List[SearchHit]:
    """Queries free, no-key public knowledge/search endpoints (Wikipedia + DuckDuckGo Instant).
    Gracefully returns whatever sources are reachable without crashing if offline.
    """
    hits: List[SearchHit] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    clean_q = query.strip()
    if not clean_q:
        return hits

    headers = {"User-Agent": "ZENO-AI-Academic-Assistant/1.0"}

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
        # 1. Wikipedia Opensearch / Query API (reliable, structured, free)
        try:
            wiki_url = (
                "https://en.wikipedia.org/w/api.php"
                f"?action=query&list=search&srsearch={quote_plus(clean_q)}&format=json&srlimit={max_results}"
            )
            r = await client.get(wiki_url)
            if r.status_code == 200:
                items = (r.json().get("query") or {}).get("search") or []
                for item in items[:max_results]:
                    title = item.get("title", "Wikipedia Article")
                    raw_snip = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
                    snippet = html.unescape(raw_snip).strip()
                    slug = quote_plus(title.replace(" ", "_"))
                    hits.append(
                        SearchHit(
                            title=title,
                            url=f"https://en.wikipedia.org/wiki/{slug}",
                            publisher="Wikipedia",
                            snippet=snippet,
                            accessed_at=now_iso,
                        )
                    )
        except Exception:
            pass

        # 2. DuckDuckGo Instant Answer API (zero-key supplementary facts)
        if len(hits) < max_results:
            try:
                ddg_url = f"https://api.duckduckgo.com/?q={quote_plus(clean_q)}&format=json&no_html=1&skip_disambig=1"
                r = await client.get(ddg_url)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("AbstractText") and data.get("AbstractURL"):
                        hits.append(
                            SearchHit(
                                title=data.get("Heading") or clean_q,
                                url=data["AbstractURL"],
                                publisher=data.get("AbstractSource") or "DuckDuckGo Instant",
                                snippet=data["AbstractText"][:500],
                                accessed_at=now_iso,
                            )
                        )
                    for rel in data.get("RelatedTopics") or []:
                        if len(hits) >= max_results:
                            break
                        if isinstance(rel, dict) and rel.get("Text") and rel.get("FirstURL"):
                            hits.append(
                                SearchHit(
                                    title=rel["Text"][:90],
                                    url=rel["FirstURL"],
                                    publisher="DuckDuckGo",
                                    snippet=rel["Text"][:400],
                                    accessed_at=now_iso,
                                )
                            )
            except Exception:
                pass

    # Deduplicate by URL
    seen = set()
    unique_hits: List[SearchHit] = []
    for h in hits:
        if h.url not in seen:
            seen.add(h.url)
            unique_hits.append(h)
    return unique_hits[:max_results]
