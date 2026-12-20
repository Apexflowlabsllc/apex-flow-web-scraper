"""Bounded, source-linked research using the same public search and scrape adapters."""
import asyncio
from collections import deque
from datetime import datetime, timezone
from urllib.parse import urlsplit

from aiohttp import web

from .billing import QuotaExceeded
from .firecrawl_api import _box, _int, _links, _new_job, _own, _perform, _unknown, fc_error
from .hosted_search import search_credits
from .policy import ScrapeError, check_url
from .product_facts import SEARCH_LIMIT


def _record(job, kind, status, message, depth):
    job["activities"].append({"type": kind, "status": status, "message": message,
                              "timestamp": datetime.now(timezone.utc).isoformat(), "depth": depth})


async def _collect(app, job, query, provider, max_urls):
    billing, account = _box(app)["billing"], job["account"]
    result_limit = min(max_urls, SEARCH_LIMIT)
    search_cost = search_credits(result_limit)
    billing.reserve(account, search_cost)
    try:
        found = await provider(query, result_limit)
    except BaseException:
        billing.refund(account, search_cost)
        raise
    if not found:
        billing.refund(account, search_cost)
        return
    job["credits"] = search_cost
    _record(job, "search", "completed", "Read the configured web search provider's results.", 0)
    queue = deque((row["url"], 1) for row in found[:result_limit] if isinstance(row, dict) and isinstance(row.get("url"), str))
    seen = set()
    while queue and len(seen) < max_urls:
        raw_url, depth = queue.popleft()
        try:
            url = check_url(raw_url)
        except ScrapeError:
            continue
        if url in seen:
            continue
        seen.add(url)
        job["currentDepth"] = depth
        payload, failure = await _perform(app, account, {"url": url, "render": "never", "fallback": "none"}, depth == 1, 30_000)
        if failure is not None:
            _record(job, "scrape", "failed", url, depth)
            if failure.status == 402:
                break
            continue
        result = payload["result"]
        source_url = result.get("url") or url
        excerpt = (result.get("text") or result.get("markdown") or "")[:1200].strip()
        job["credits"] += payload.get("credits_used") or 0
        job["sources"].append({"url": source_url, "title": result.get("title") or source_url, "description": excerpt})
        _record(job, "scrape", "completed", source_url, depth)
        if depth < job["maxDepth"]:
            host = urlsplit(source_url).hostname
            for link in _links(result)[:max_urls]:
                try:
                    if urlsplit(link).hostname == host:
                        queue.append((link, depth + 1))
                except ValueError:
                    continue


async def _run(app, job, query, provider, max_urls, seconds):
    try:
        async with asyncio.timeout(seconds):
            await _collect(app, job, query, provider, max_urls)
    except QuotaExceeded as exc:
        job["error"] = str(exc)
    except TimeoutError:
        job["error"] = "The research exceeded its time limit."
    except Exception:
        job["error"] = "The search provider or a source failed."
    if job["sources"]:
        job["finalAnalysis"] = "\n\n".join(f"{i}. {row['title']}\n{row['url']}\n{row['description']}"
                                          for i, row in enumerate(job["sources"], 1))
        job["status"] = "completed"
    else:
        job["error"] = job.get("error") or "No readable public sources were returned."
        job["status"] = "failed"


def install(app):
    async def start(request):
        body = await request.json()
        if not isinstance(body, dict):
            return fc_error(400, "Expected a JSON object.", "invalid_request")
        _unknown(body, {"query", "maxDepth", "timeLimit", "maxUrls", "formats"})
        query = body.get("query")
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 300:
            return fc_error(400, "query must contain 1–300 characters.", "invalid_request")
        if body.get("formats", ["markdown"]) != ["markdown"]:
            return fc_error(400, "Research returns sourced Markdown excerpts.")
        depth = _int(body, "maxDepth", 1, 12) or 2
        seconds = _int(body, "timeLimit", 30, 600) or 120
        max_urls = _int(body, "maxUrls", 1, 30) or 20
        provider = _box(app).get("search")
        if provider is None:
            from .hosted_search import brave, configured
            provider = brave if configured() else None
        if provider is None:
            return fc_error(503, "Configure a web search provider to use deep research.", "not_configured")
        job = _new_job(app, request["account"], "research", query, max_urls, 1)
        job.update(status="processing", activities=[], sources=[], maxDepth=depth, currentDepth=0, finalAnalysis=None)
        job["task"] = asyncio.create_task(_run(app, job, query, provider, max_urls, seconds))
        return web.json_response({"success": True, "id": job["id"]})

    async def status(request):
        job = _own(app, request["account"], request.match_info["job"])
        if not job or job["kind"] != "research":
            return fc_error(404, "No research job with that ID for this key.", "not_found")
        data = {key: job[key] for key in ("status", "finalAnalysis", "activities", "sources", "maxDepth", "currentDepth")}
        data.update(expiresAt=job["expires"], totalUrls=len(job["sources"]), creditsUsed=job["credits"])
        if job.get("error"):
            data["error"] = job["error"]
        return web.json_response({"success": True, "data": data})

    app.router.add_post("/v1/deep-research", start)
    app.router.add_get("/v1/deep-research/{job}", status)
