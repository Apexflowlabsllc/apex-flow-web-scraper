"""Async /v1/agent and /v2/agent. A goal, optional URLs and schema, and a credit cap.

The job searches only when no URLs were given, then scrapes those pages and, when a schema
is present, extracts JSON. It stops before a step that would pass the cap. Search still
costs the published search price. Extraction uses the proposed per-page model charge, not
a new plan price. APEX_AGENT_DEFAULT_CREDITS (15) and APEX_AGENT_MAX_CREDITS (100) are the
owner's knobs.
"""
import asyncio
import os
from datetime import datetime, timezone

from aiohttp import web

from .billing import QuotaExceeded
from .hosted_search import search_credits
from .relevance import best_excerpt, planned_query, rank_results
from .product_facts import EXTRACT_CREDITS_PROPOSED
from .policy import ScrapeError


def _int_env(name, default):
    try:
        return max(1, int(os.environ.get(name, str(default))))
    except ValueError:
        return default


def default_cap():
    return min(_int_env("APEX_AGENT_DEFAULT_CREDITS", 15), max_cap())


def max_cap():
    return _int_env("APEX_AGENT_MAX_CREDITS", 100)


def install(app):
    from .firecrawl_api import _box, _external_base, _new_job, _own, _purge, fc_error

    async def start_for(account, body, version, base):
        from .policy import check_url
        if not isinstance(body, dict):
            return fc_error(400, "Expected a JSON object.", "invalid_request")
        extra = set(body) - {"prompt", "goal", "urls", "schema", "maxCredits", "max_credits", "origin", "integration"}
        if extra:
            return fc_error(400, "Unsupported field " + ", ".join(sorted(extra)) + ". It was not applied.", "unsupported_feature")
        goal = body.get("prompt") if body.get("prompt") is not None else body.get("goal")
        if not isinstance(goal, str) or not 1 <= len(goal) <= 2000:
            return fc_error(400, "prompt or goal must be 1–2000 characters.", "invalid_request")
        raw_urls = body.get("urls") or []
        if not isinstance(raw_urls, list) or len(raw_urls) > 5 or any(not isinstance(item, str) for item in raw_urls):
            return fc_error(400, "urls must be a list of at most 5 addresses.", "invalid_request")
        try:
            urls = [check_url(item) for item in raw_urls]
        except Exception as exc:
            return fc_error(400, str(exc), getattr(exc, "code", None) or "invalid_request")
        schema = body.get("schema")
        if schema is not None and not isinstance(schema, dict):
            return fc_error(400, "schema must be a JSON Schema object.", "invalid_request")
        asked = body.get("maxCredits", body.get("max_credits", default_cap()))
        if isinstance(asked, bool) or not isinstance(asked, int) or not 1 <= asked <= max_cap():
            return fc_error(400, f"maxCredits must be an integer from 1 to {max_cap()}.", "invalid_request")
        provider = _box(app).get("search")
        if not urls and provider is None:
            from .hosted_search import brave, configured
            provider = brave if configured() else None
        if not urls and provider is None:
            return fc_error(503, "This goal needs a search provider or a urls list. Set BRAVE_SEARCH_API_KEY, or pass urls.", "not_configured")
        job = _new_job(app, account, "agent", urls[0] if urls else goal[:200], len(urls) or 3, version)
        job["status"] = "processing"
        job["data"] = None
        job["steps"] = []
        job["task"] = asyncio.create_task(_run(app, job, account, goal, urls, schema, asked, provider))
        return web.json_response({"success": True, "id": job["id"], "url": base + f"/v{version}/agent/" + job["id"]})

    async def status_for(account, body):
        job = _own(app, account, body.get("id"))
        if not job or job["kind"] != "agent":
            return fc_error(404, "No agent job with that id for this key.", "not_found")
        body = {"success": True, "id": job["id"], "status": job["status"], "data": job.get("data"),
                "creditsUsed": job["credits"], "expiresAt": job["expires"], "steps": job.get("steps") or []}
        if job.get("error"):
            body["error"] = job["error"]
        return web.json_response(body)

    async def listing(request):
        _purge(app)
        before = request.query.get("before")
        if before is not None and (not before.isascii() or not before.isdecimal() or len(before) > 16):
            return fc_error(400, "before must be a unix timestamp in milliseconds.", "invalid_request")
        jobs = [job for job in _box(app)["jobs"].values() if job["account"] == request["account"] and job["kind"] == "agent"]
        jobs.sort(key=lambda job: (job["created"], job["id"]), reverse=True)
        if before is not None:
            jobs = [job for job in jobs if int(job["created"] * 1000) < int(before)]
        agents = [{"id": job["id"], "status": job["status"], "creditsUsed": job["credits"],
                   "createdAt": datetime.fromtimestamp(job["created"], timezone.utc).isoformat()} for job in jobs[:20]]
        body = {"success": True, "agents": agents}
        if len(jobs) > 20:
            body["next"] = _external_base(request) + request.path + "?before=" + str(int(jobs[19]["created"] * 1000))
        return web.json_response(body)

    async def cancel(request):
        job = _own(app, request["account"], request.match_info["job"])
        if not job or job["kind"] != "agent":
            return fc_error(404, "No agent job with that id for this key.", "not_found")
        if job["status"] == "processing":
            job["status"] = "cancelled"
            job["task"].cancel()
        elif job["status"] != "cancelled":
            return fc_error(409, "The job is already finished.", "already_finished")
        return web.json_response({"success": True, "id": job["id"], "status": job["status"]})

    async def trace(request):
        job = _own(app, request["account"], request.match_info["job"])
        if not job or job["kind"] != "agent":
            return fc_error(404, "No agent job with that id for this key.", "not_found")
        events = [{"producerSequence": index, **{key: value for key, value in step.items() if key != "pages"}}
                  for index, step in enumerate(job["steps"], 1)]
        return web.json_response({"success": True, "id": job["id"], "events": events, "creditsUsed": job["credits"]})

    async def start(request):
        version = 2 if request.path.startswith("/v2/") else 1
        return await start_for(request["account"], await request.json(), version, _external_base(request))

    async def status(request):
        return await status_for(request["account"], {"id": request.match_info["job"]})

    async def start_mcp(account, body):
        return await start_for(account, body, 2, _box(app).get("site") or "")

    for version in (1, 2):
        app.router.add_post(f"/v{version}/agent", start)
        app.router.add_get(f"/v{version}/agent/{{job}}", status)
    app.router.add_get("/v2/agent", listing)
    app.router.add_delete("/v2/agent/{job}", cancel)
    app.router.add_get("/v2/agent/{job}/trace", trace)
    return {"/fc/agent": start_mcp, "/fc/agent/status": status_for}


async def _run(app, job, account, goal, urls, schema, cap, provider):
    from .firecrawl_api import _box, _perform
    billing = _box(app)["billing"]
    steps = job["steps"]
    spent = 0
    discovered = not urls
    try:
        if not urls:
            search_cost = search_credits(10, 1)
            search_query = planned_query(goal)
            if spent + search_cost > cap:
                job["status"] = "failed"
                job["error"] = f"Search costs {search_cost} credits and maxCredits is {cap}. Pass urls, or raise the cap up to {max_cap()}."
                job["steps"] = steps
                return
            try:
                billing.reserve(account, search_cost)
            except QuotaExceeded as exc:
                job["status"] = "failed"
                job["error"] = str(exc)
                job["steps"] = steps
                return
            try:
                found = await provider(search_query, 10)
            except asyncio.CancelledError:
                billing.refund(account, search_cost)
                raise
            except Exception:
                billing.refund(account, search_cost)
                job["status"] = "failed"
                job["error"] = "Search failed. The search credits were returned."
                job["steps"] = steps
                return
            urls = [item["url"] for item in rank_results(search_query, found, 10)]
            if not urls:
                billing.refund(account, search_cost)
                job["status"] = "failed"
                job["error"] = "Search returned no pages."
                job["steps"] = steps
                return
            spent += search_cost
            job["credits"] = spent
            steps.append({"type": "search", "query": search_query, "urls": urls, "credits": search_cost})
        pages = []
        for url in urls:
            # Try backup candidates when a higher-ranked page fails, but don't
            # expand the original three-page successful-read budget.
            if len(pages) >= (3 if discovered else 5):
                break
            if spent + 1 > cap:
                steps.append({"type": "scrape", "url": url, "skipped": "credit_cap"})
                break
            try:
                payload, failed = await _perform(app, account, {"url": url, "render": "never",
                    **({"fallback": "none"} if discovered else {})}, not discovered, 30000,
                    complete_document=True)
            except (ScrapeError, ValueError):
                steps.append({"type": "scrape", "url": url, "ok": False})
                continue
            if failed is not None:
                steps.append({"type": "scrape", "url": url, "ok": False})
                if failed.status == 402:
                    break
                continue
            used = int((payload or {}).get("credits_used") or 0)
            spent += used
            job["credits"] = spent
            result = (payload or {}).get("result") or {}
            pages.append({"url": url, "title": result.get("title") or "", "markdown": best_excerpt(result.get("markdown") or result.get("text") or "", goal, 4000)})
            steps.append({"type": "scrape", "url": url, "ok": True, "credits": used})
        data = {"pages": pages}
        if schema and pages:
            if spent + EXTRACT_CREDITS_PROPOSED > cap:
                steps.append({"type": "extract", "skipped": "credit_cap"})
            else:
                try:
                    billing.reserve(account, EXTRACT_CREDITS_PROPOSED)
                except QuotaExceeded as exc:
                    steps.append({"type": "extract", "ok": False, "error": str(exc)})
                else:
                    from .llm import extract_json
                    try:
                        extracted = await extract_json("\n\n".join(page["markdown"] for page in pages),
                                                       {"schema": schema, "prompt": goal[:2000]})
                    except asyncio.CancelledError:
                        billing.refund(account, EXTRACT_CREDITS_PROPOSED)
                        raise
                    except Exception as exc:
                        billing.refund(account, EXTRACT_CREDITS_PROPOSED)
                        steps.append({"type": "extract", "ok": False, "error": str(exc)[:300]})
                    else:
                        spent += EXTRACT_CREDITS_PROPOSED
                        data = extracted.get("data") if isinstance(extracted, dict) else extracted
                        steps.append({"type": "extract", "ok": True, "credits": EXTRACT_CREDITS_PROPOSED, "pages": pages})
        job["credits"] = spent
        job["steps"] = steps
        job["data"] = data
        job["status"] = "completed" if pages else "failed"
        if not pages and not job.get("error"):
            job["error"] = "No page could be read within the credit cap."
    except Exception as exc:
        job["status"] = "failed"
        job["error"] = str(exc)[:300]
        job["steps"] = steps
        job["credits"] = spent
