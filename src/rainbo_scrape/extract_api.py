"""Multi-page JSON extraction. A failed page is an error, not an empty object."""
import asyncio
import json

from aiohttp import web

from .policy import ScrapeError
from .product_facts import BATCH_URLS


def install(app, perform):
    from .firecrawl_api import _external_base, _new_job, _own, fc_error

    def inputs(body):
        if not isinstance(body, dict):
            raise ValueError("Expected a JSON object")
        urls = body.get("urls")
        if isinstance(body.get("url"), str):
            urls = [body["url"]]
        if not isinstance(urls, list) or not 1 <= len(urls) <= BATCH_URLS or any(not isinstance(u, str) for u in urls):
            raise ValueError(f"urls must list 1–{BATCH_URLS} pages")
        from .llm import validate_extract_spec
        spec = validate_extract_spec({"schema": body.get("schema"), "prompt": body.get("prompt") or ""})
        return urls, spec

    async def extract_for(account, body):
        urls, spec = inputs(body)
        pages, failures = [], []
        for url in urls:
            try:
                response = await perform(account, {"url": url, "render": "never", "extract": spec}, named=True)
                payload = json.loads(response.body)
            except (ScrapeError, ValueError) as exc:
                failures.append({"url": url, "error": str(exc), "code": getattr(exc, "code", None) or "extract_invalid"})
                continue
            if response.status != 200:
                failures.append({"url": url, "error": payload.get("error") or "scrape failed", "code": payload.get("code") or "extract_invalid"})
                continue
            extracted = (payload.get("result") or {}).get("extracted") or {}
            if extracted.get("valid") is False or extracted.get("data") is None:
                failures.append({"url": url, "error": "; ".join(extracted.get("errors") or ["extraction returned no JSON"]),
                                 "code": extracted.get("error_code") or "extract_invalid"})
                continue
            pages.append({"url": url, "json": extracted.get("data"), "cached": bool(extracted.get("cached")),
                          "credits_used": payload.get("credits_used")})
        if failures:
            return web.json_response({"success": False, "error": "Extraction failed for " + failures[0]["url"] + ": " + failures[0]["error"],
                                      "code": "extract_invalid", "retryable": False, "failures": failures, "data": pages}, status=422)
        return web.json_response({"success": True, "data": pages})

    async def start(request):
        body = await request.json()
        account = request["account"]
        if not isinstance(body, dict) or body.get("async") is not True:
            return await extract_for(account, body)
        urls, _ = inputs(body)
        version = 1 if request.path.startswith("/v1/") else 2
        job = _new_job(app, account, "extract", urls[0], len(urls), version)
        job["status"] = "processing"
        job["task"] = asyncio.create_task(run(job, account, body))
        return web.json_response({"success": True, "id": job["id"], "url": _external_base(request) + request.path + "/" + job["id"]})

    async def run(job, account, body):
        try:
            response = await extract_for(account, body)
            result = json.loads(response.body)
            job["data"] = result.get("data") or []
            job["credits"] = sum(row.get("credits_used") or 0 for row in job["data"])
            job["error"] = result.get("error")
            job["status"] = "completed" if response.status == 200 else "failed"
        except Exception:
            job["error"] = "Extraction failed."
            job["status"] = "failed"

    async def status(request):
        job = _own(app, request["account"], request.match_info["job"])
        if not job or job["kind"] != "extract":
            return fc_error(404, "No extract job with that ID for this key.", "not_found")
        return web.json_response({"success": True, "id": job["id"], "status": job["status"], "data": job["data"],
                                  "expiresAt": job["expires"], "creditsUsed": job["credits"], **({"error": job["error"]} if job.get("error") else {})})

    app.router.add_post("/v1/extract", start)
    app.router.add_post("/v2/extract", start)
    app.router.add_get("/v1/extract/{job}", status)
    app.router.add_get("/v2/extract/{job}", status)
    return {"/extract": extract_for}
