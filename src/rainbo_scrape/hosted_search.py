"""Whole-web search for hosted accounts. Runs only when the operator has set a search provider key."""
import json
import os

import aiohttp
from aiohttp import web

from .billing import QuotaExceeded
from .policy import ScrapeError
from .relevance import candidate_count, planned_query, rank_results

# One credit covers one source query of up to 10 results. Each further 10 results on that
# source is another credit. Scraping the results is billed separately, per page.
RESULTS_PER_CREDIT = 10


def search_credits(limit, sources=1):
    count = max(1, int(limit))
    blocks = (count + RESULTS_PER_CREDIT - 1) // RESULTS_PER_CREDIT
    return blocks * max(1, int(sources))


# Kept so older imports still name the base unit. A query is no longer a flat 70.
CREDITS = 1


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
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 300 or set(body) - {"query", "limit", "scrape", "sources"}:
            raise ValueError("Use query (1–300 characters) and optional limit, scrape, and sources")
        if not isinstance(sources, list) or not sources or any(not isinstance(item, str) or item not in {"web", "news", "images"} for item in sources):
            raise ValueError("sources must list web, news, or images")
        sources = list(dict.fromkeys(sources))
        if scrape and perform is None:
            raise ValueError("scrape is not available on this server")
        limit = body.get("limit", 10)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
            raise ValueError("limit must be 1–20")
        from .access import is_anonymous
        cost = search_credits(limit, len(sources))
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
                search_query = planned_query(query) if source == "web" else query
                count = candidate_count(limit) if source == "web" else limit
                found = await (fetch(search_query, count) if source == "web" else fetch(search_query, count, source))
                grouped[source] = rank_results(search_query, found, limit, source=source)
        except BaseException:
            h.billing.refund(account, cost)
            raise
        results = grouped.get("web") or []
        page_credits = 0
        if not any(grouped.values()):
            h.billing.refund(account, cost)
            cost = 0
        elif scrape:
            for rows in grouped.values():
                for row in rows:
                    if not row.get("url"):
                        continue
                    try:
                        response = await perform(account, {"url": row["url"], "render": "never",
                                                 "outputs": ["markdown"], "fallback": "none"}, named=False)
                    except (ScrapeError, ValueError) as exc:
                        row["error"] = str(exc)
                        continue
                    page = json.loads(response.body)
                    if response.status == 200:
                        row["markdown"] = (page.get("result") or {}).get("markdown") or ""
                        page_credits += int(page.get("credits_used") or 0)
                    else:
                        row["error"] = page.get("error") or "scrape failed"
        reply = {"results": results, "credits_used": cost + page_credits, "credits_left": h.billing.remaining(account),
                 "note": "Search is 1 credit per source for up to 10 results. Page reads are added only when scrape is true."}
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
