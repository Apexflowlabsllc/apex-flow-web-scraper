"""Whole-web search for hosted accounts. Runs only when the operator has set a search provider key."""
import json
import os

import aiohttp
from aiohttp import web

from .billing import QuotaExceeded

CREDITS = 70  # a search costs us half a US cent; this stays above cost on every plan


def configured():
    return bool(os.environ.get("BRAVE_SEARCH_API_KEY"))


_BRAVE = {
    "web": "https://api.search.brave.com/res/v1/web/search",
    "news": "https://api.search.brave.com/res/v1/news/search",
    "images": "https://api.search.brave.com/res/v1/images/search",
}


def _brave_rows(data, source):
    if source == "web":
        items = (data.get("web") or {}).get("results") or []
    else:
        items = data.get("results") or []
    rows = []
    for item in items:
        if not item.get("url"):
            continue
        image = (item.get("properties") or {}).get("url") or (item.get("thumbnail") or {}).get("src")
        rows.append({"url": item.get("url"), "title": item.get("title"), "snippet": item.get("description"),
                     **({"image": image} if image else {})})
    return rows


async def brave(query, count, source="web"):
    if source not in _BRAVE:
        raise aiohttp.ClientError("unknown search source")
    headers = {"X-Subscription-Token": os.environ["BRAVE_SEARCH_API_KEY"], "Accept": "application/json"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as client:
        async with client.get(_BRAVE[source], params={"q": query, "count": str(count)}, headers=headers) as response:
            if response.status != 200:
                raise aiohttp.ClientError("search provider returned HTTP %s" % response.status)
            data = await response.json()
    return _brave_rows(data, source)[:count]


def install(h, app, provider=None, perform=None):
    async def search_for(account, body):
        fetch = provider or (brave if configured() else None)
        if fetch is None:
            return web.json_response({"error": "Web search is not enabled on this service yet. Set BRAVE_SEARCH_API_KEY. Saved pages stay on /v1/search.",
                                      "code": "not_configured", "retryable": False}, status=503)
        query = body.get("query") if isinstance(body, dict) else None
        scrape = bool(body.get("scrape")) if isinstance(body, dict) else False
        sources = body.get("sources") or ["web"] if isinstance(body, dict) else ["web"]
        if not isinstance(query, str) or not 1 <= len(query) <= 300 or set(body) - {"query", "limit", "scrape", "sources"}:
            raise ValueError("Use query (1–300 characters) and optional limit, scrape, and sources")
        if not isinstance(sources, list) or not sources or any(item not in {"web", "news", "images"} for item in sources):
            raise ValueError("sources must list web, news, or images")
        if scrape and perform is None:
            raise ValueError("scrape is not available on this server")
        limit = body.get("limit", 10)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
            raise ValueError("limit must be 1–20")
        from .access import is_anonymous
        cost = 1 if is_anonymous(account) else CREDITS
        if is_anonymous(account) and scrape:
            return web.json_response({"error": "The anonymous tier does not scrape search results. Pass a result URL to scrape_page.",
                                      "code": "upgrade_required", "upgrade_url": h.site + "/trial.html"}, status=402)
        try:
            h.billing.reserve(account, cost)
        except QuotaExceeded:
            return web.json_response({"error": "Not enough credits", "code": "insufficient_credits", "retryable": False,
                                      "credits_left": h.billing.remaining(account), "buy_url": h.site + "/#pricing"}, status=402)
        grouped = {}
        try:
            for source in sources:
                found = await (fetch(query, limit) if source == "web" else fetch(query, limit, source))
                grouped[source] = list(found or [])
        except BaseException:
            h.billing.refund(account, cost)
            raise
        results = grouped.get("web") or []
        if not any(grouped.values()):
            h.billing.refund(account, cost)
        elif scrape:
            for row in results:
                if not row.get("url"):
                    continue
                response = await perform(account, {"url": row["url"], "render": "never", "outputs": ["markdown"]}, named=True)
                page = json.loads(response.body)
                if response.status == 200:
                    row["markdown"] = (page.get("result") or {}).get("markdown") or ""
                else:
                    row["error"] = page.get("error") or "scrape failed"
        reply = {"results": results, "credits_used": cost if any(grouped.values()) else 0, "credits_left": h.billing.remaining(account),
                 "note": "Each web result can include markdown when scrape is true. News and image rows are listed separately. One search price covers every source in the request."}
        for source, rows in grouped.items():
            if source != "web":
                reply[source] = rows
        if is_anonymous(account):
            reply["upgrade_url"] = h.site + "/trial.html"
            reply["tier"] = "anonymous"
        return web.json_response(reply)

    async def search(request):
        return await search_for(request["account"], await request.json())

    app.router.add_post("/v1/websearch", search)
    return {"/websearch": search_for}
