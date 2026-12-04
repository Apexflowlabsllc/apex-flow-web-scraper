"""Multi-page JSON extraction. A failed page is an error, not an empty object."""
import json

from aiohttp import web

from .policy import ScrapeError
from .product_facts import BATCH_URLS


def install(app, perform):
    async def extract_for(account, body):
        if not isinstance(body, dict):
            raise ValueError("Expected a JSON object")
        urls = body.get("urls")
        if isinstance(body.get("url"), str):
            urls = [body["url"]]
        if not isinstance(urls, list) or not 1 <= len(urls) <= BATCH_URLS or any(not isinstance(u, str) for u in urls):
            raise ValueError(f"urls must list 1–{BATCH_URLS} pages")
        schema = body.get("schema")
        if not isinstance(schema, dict):
            raise ValueError("schema must be a JSON Schema object")
        prompt = body.get("prompt") or ""
        if not isinstance(prompt, str):
            raise ValueError("prompt must be text")
        spec = {"schema": schema, "prompt": prompt}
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
        return await extract_for(request["account"], await request.json())

    app.router.add_post("/v1/extract", start)
    app.router.add_post("/v2/extract", start)
    return {"/extract": extract_for}
