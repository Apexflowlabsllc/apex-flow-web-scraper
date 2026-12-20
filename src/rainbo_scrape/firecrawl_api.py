"""Firecrawl-shaped /v1 and /v2 routes on top of the Apex engine.

Official SDKs send an `origin` tag and, for current clients, call /v2. A /v1 body is treated as
Firecrawl when it carries that tag or any Firecrawl field. A body that only has Apex fields stays
on the Apex handlers, so existing clients keep their response shape.

A Firecrawl field this service cannot honor is rejected. It is not dropped.
"""
import asyncio
import json
import logging
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urldefrag, urlsplit, urlunsplit

from aiohttp import web

from .billing import QuotaExceeded
from .hosted_crawl import PAGE_LIMITS, SKIP
from .hosted_search import search_credits
from .policy import ScrapeError, check_url
from .parity import async_batch_max
from .product_facts import BATCH_URLS, CRAWL_DEPTH, MAP_LIMIT, SCRAPE_TIMEOUT_MS, SEARCH_LIMIT, SWITCH_URL

DOCS = SWITCH_URL
KEEP_SECONDS = 7 * 86400
PAGE = 50
_STATE = web.AppKey("firecrawl", dict)


def _box(app):
    box = app.get(_STATE)
    if box is None:
        box = {}
        app[_STATE] = box
    return box


def use_map(app, mapper):
    """Tests and embeds replace sitemap discovery without touching the network."""
    _box(app)["map"] = mapper

# Presence of any of these on a /v1 body selects the Firecrawl response shape.
# `screenshot` and `extract` are Apex fields too, so they are not markers.
MARKERS = {
    "origin", "formats", "onlyMainContent", "includeTags", "excludeTags", "maxAge", "waitFor", "actions",
    "jsonOptions", "changeTrackingOptions", "removeBase64Images", "blockAds", "proxy", "storeInCache",
    "zeroDataRetention", "location", "parsers", "mobile", "skipTlsVerification", "headers", "timeout",
    "integration", "parsePDF", "scrapeOptions", "includePaths", "excludePaths", "maxDepth", "maxDiscoveryDepth",
    "ignoreSitemap", "sitemap", "sitemapOnly", "includeSubdomains", "ignoreQueryParameters", "allowBackwardLinks",
    "allowExternalLinks", "allowSubdomains", "crawlEntireDomain", "webhook", "deduplicateSimilarURLs",
    "regexOnFullURL", "delay", "maxConcurrency", "ignoreRobotsTxt", "robotsUserAgent", "sources", "tbs",
    "country", "lang", "categories", "includeDomains", "excludeDomains", "prompt", "agent", "auditMetadata",
    "threatProtection", "enterprise", "highlights", "toolDetail", "domainTools", "appendToId", "ignoreInvalidURLs",
    "useIndex", "fastMode", "lockdown", "checkPromptInjection", "redactPII", "profile", "useMock", "domainTools", "toolDetail",
}
SCRAPE_FIELDS = MARKERS | {"url", "screenshot", "extract"}
FORMATS = {
    "markdown", "links", "screenshot", "json", "content", "changeTracking",
    "html", "rawHtml", "summary", "branding", "images", "question", "highlights", "product",
}
UNSUPPORTED_FORMATS = {"audio", "video", "screenshot@fullPage", "file", "attributes", "query"}

COMPATIBLE = (
    "POST /v2/scrape and POST /v1/scrape with compatibility fields return {success, data}. JSON accepts a schema or prompt and costs the hosted extraction price.",
    "maxAge, timeout up to 90 seconds, onlyMainContent, storeInCache, and cache-only lockdown for public page formats.",
    "Formats markdown, html, rawHtml, links, summary, highlights, question, images, branding, product, screenshot (fullPage and bounded viewport), and json.",
    "includeTags, excludeTags, onlyMainContent false, a mobile viewport, and request headers other than Cookie, Authorization, User-Agent, and Host.",
    "checkPromptInjection and redactPII. Both are off unless the request asks or APEX_SAFETY_DEFAULT=1.",
    "Actions click, scroll, wait (selector or up to 10 seconds), type, and screenshot.",
    "Crawl and batch webhooks (a public URL, events started, page, completed, failed) and scheduled monitors at /v1/monitor and /v2/monitor.",
    "Crawl start, status, cancel, and errors: limit, maxDepth, includePaths, excludePaths, scrapeOptions, sitemap include/skip/only, delay, and allowSubdomains.",
    "Crawl prompts and POST /v2/crawl/params-preview require a configured model provider.",
    "Map from robots.txt, sitemaps, and links on the start page.",
    f"Synchronous batch of up to {BATCH_URLS} URLs. The Firecrawl batch job accepts up to the operator cap APEX_ASYNC_BATCH_MAX (default 1000).",
    "Web, news, and image search when an operator search provider is configured. Otherwise the response code is not_configured.",
    "POST /v1/agent and POST /v2/agent take a prompt or goal, optional urls and schema, and maxCredits. The job searches only when urls are omitted, then scrapes and extracts, and stops at the credit cap. Status is GET /v1/agent/{id}.",
    "Authorization: Bearer with an Apex key. Current Firecrawl Python and JavaScript SDKs need only the API base URL changed.",
)
NOT_YET = (
    "Formats audio and video.",
    "Actions press, executeJavascript, pdf, and scrape, and any script execution.",
    "Sending the request from a chosen country. location only sets Accept-Language.",
    "Stealth or enhanced proxy, skipping TLS verification, and headers that would hide the crawler or forward a user's cookie.",
    "ignoreRobotsTxt and zeroDataRetention.",
    "CAPTCHA solving and bot-wall evasion, which this service does not offer.",
)


class Unsupported(ValueError):
    def __init__(self, message, code="unsupported_feature"):
        super().__init__(message)
        self.code = code


def is_firecrawl_request(body):
    return isinstance(body, dict) and bool(set(body) & MARKERS)


def fc_error(status, message, code="unsupported_feature"):
    retryable = status in {408, 429, 500, 502, 503, 504}
    return web.json_response(
        {"success": False, "error": message, "code": code, "retryable": retryable, "details": "See " + DOCS},
        status=status)


def _unknown(body, allowed):
    extra = sorted(set(body) - allowed)
    if extra:
        raise Unsupported("Unsupported field " + ", ".join(extra) + ". It was not applied. See " + DOCS)


def _bool(body, key):
    if key not in body or body[key] is None:
        return None
    if not isinstance(body[key], bool):
        raise Unsupported(f"{key} must be true or false.", "invalid_request")
    return body[key]


def _int(body, key, low, high, unit=""):
    if key not in body or body[key] is None:
        return None
    value = body[key]
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        suffix = f" {unit}" if unit else ""
        raise Unsupported(f"{key} must be an integer from {low} to {high}{suffix}.", "invalid_request")
    return value


def _strings(body, key, limit=20):
    if key not in body or body[key] is None:
        return None
    value = body[key]
    if not isinstance(value, list) or len(value) > limit or any(not isinstance(item, str) or not item or len(item) > 200 for item in value):
        raise Unsupported(f"{key} must be a list of up to {limit} strings.", "invalid_request")
    return value


def _external_base(request):
    if request is None:
        return ""
    proto = request.headers.get("X-Forwarded-Proto", request.scheme).split(",")[0].strip() or request.scheme
    host = request.headers.get("X-Forwarded-Host", request.host).split(",")[0].strip() or request.host
    return f"{proto}://{host}"


def _job_url(request, app, version, kind, ident):
    path = f"/v{version}/" + ("batch/scrape/" if kind == "batch" else "crawl/") + ident
    base = _external_base(request) or _box(app).get("site") or ""
    return base + path


def _flag(body, key, message):
    value = _bool(body, key)
    if value:
        raise Unsupported(message)
    return value


def _formats(body):
    """Return (names, json_spec, warnings). `content` is the v1 name for markdown."""
    raw = body.get("formats")
    if raw is None:
        names = ["markdown"]
    elif not isinstance(raw, list) or not raw or len(raw) > 8:
        raise Unsupported("formats must be a list of one to eight format names or objects.", "invalid_request")
    else:
        names = []
    json_spec = None
    warnings = []
    for item in names if raw is None else raw:
        if isinstance(item, str):
            name, extra = item, {}
        elif isinstance(item, dict) and isinstance(item.get("type"), str):
            name, extra = item["type"], item
        else:
            raise Unsupported("Each format must be a string or an object with type.", "invalid_request")
        if name == "content":
            name = "markdown"
        if name in UNSUPPORTED_FORMATS or name == "screenshot@fullPage":
            raise Unsupported(
                f"Format {name!r} is not supported. See " + DOCS)
        if name not in FORMATS:
            raise Unsupported(f"Format {name!r} is not supported. See " + DOCS)
        if name == "screenshot":
            _unknown(extra, {"type", "viewport", "fullPage"})
            try:
                from .engine import validate_screenshot_options
                validate_screenshot_options({key: value for key, value in extra.items() if key != "type"})
            except ValueError as exc:
                raise Unsupported(str(exc), "invalid_request") from exc
        if name == "json":
            options = body.get("jsonOptions") if isinstance(body.get("jsonOptions"), dict) else {}
            json_spec = {"schema": extra.get("schema", options.get("schema")), "prompt": extra.get("prompt", options.get("prompt", ""))}
        if name not in names:
            names.append(name)
    if isinstance(body.get("extract"), dict) and "json" not in names:
        names.append("json")
        json_spec = body["extract"]
    if json_spec is not None:
        from .llm import validate_extract_spec
        try:
            json_spec = validate_extract_spec(json_spec)
        except ValueError as exc:
            raise Unsupported("JSON extraction needs a valid schema or prompt. " + str(exc), "invalid_request") from exc
    if _bool(body, "screenshot") and "screenshot" not in names:
        names.append("screenshot")
    return names, json_spec, warnings


def translate_scrape(body, *, hosted):
    """Map a Firecrawl scrape body onto Apex scrape options. Raises Unsupported instead of dropping a field."""
    if not isinstance(body, dict):
        raise Unsupported("Expected a JSON object.", "invalid_request")
    _unknown(body, SCRAPE_FIELDS)
    url = body.get("url")
    if not isinstance(url, str) or not url.strip():
        raise Unsupported("url is required.", "invalid_request")
    url = check_url(url.strip())
    formats, json_spec, warnings = _formats(body)
    only_main = body.get("onlyMainContent")
    if only_main is False:
        pass
    elif only_main not in (None, True):
        _bool(body, "onlyMainContent")
    include_tags = _strings(body, "includeTags")
    exclude_tags = _strings(body, "excludeTags")
    headers = body.get("headers")
    if headers not in (None, {}):
        if not isinstance(headers, dict) or any(not isinstance(key, str) or not isinstance(value, str) for key, value in headers.items()):
            raise Unsupported("headers must be an object of strings.", "invalid_request")
        blocked = [key for key in headers if key.lower() in {"cookie", "authorization", "proxy-authorization", "user-agent", "host"}]
        if blocked:
            raise Unsupported("Refusing " + ", ".join(blocked) + ". Those headers would hide the crawler or send a user's credentials.")
    mobile = _bool(body, "mobile")
    _flag(body, "skipTlsVerification", "skipTlsVerification is not supported. TLS is verified.")
    location = body.get("location") if isinstance(body.get("location"), dict) else None
    if body.get("location") not in (None, {}) and location is None:
        raise Unsupported("location must be an object.", "invalid_request")
    if location:
        warnings.append("location sets Accept-Language only. Requests are not sent from a chosen country.")
    proxy = body.get("proxy")
    if proxy not in (None, "basic"):
        raise Unsupported("proxy values other than basic are not supported. There is no stealth or enhanced proxy.")
    _flag(body, "zeroDataRetention", "zeroDataRetention is not supported. A named page can be kept for change tracking.")
    if body.get("agent") not in (None, {}):
        raise Unsupported("The extract agent is not supported.")
    parsers = body.get("parsers")
    if parsers not in (None, []):
        if not isinstance(parsers, list) or any(item != "pdf" for item in parsers):
            raise Unsupported("parsers other than pdf are not supported. PDF text is extracted either way.")
    if _bool(body, "parsePDF") is False:
        raise Unsupported("PDF text extraction cannot be turned off.")
    wait_for = _int(body, "waitFor", 0, 10000, "milliseconds")
    timeout = _int(body, "timeout", 1000, SCRAPE_TIMEOUT_MS, "milliseconds")
    max_age = _int(body, "maxAge", 0, 31536000000, "milliseconds")
    cache = _bool(body, "storeInCache")
    if _bool(body, "fastMode"):
        raise Unsupported("fastMode is not supported. Scrapes use the normal extractor.")
    lockdown = _bool(body, "lockdown")
    _bool(body, "checkPromptInjection")
    _bool(body, "redactPII")
    if body.get("profile") not in (None, {}):
        raise Unsupported("Browser profiles are not supported.")
    if body.get("useMock"):
        raise Unsupported("useMock is not supported.")
    if body.get("domainTools") not in (None, False):
        raise Unsupported("domainTools is not supported on scrape.")
    if body.get("toolDetail") not in (None, ""):
        raise Unsupported("toolDetail is not supported on scrape.")
    if _bool(body, "removeBase64Images") is False:
        warnings.append("removeBase64Images false does not embed images; results already omit base64 image data.")
    if _bool(body, "blockAds") is True:
        warnings.append("Ad blocking is best-effort: the renderer drops images, media, and fonts.")
    elif _bool(body, "blockAds") is False:
        warnings.append("blockAds false does not load image, media, or font subresources in the renderer.")
    kept = []
    if wait_for:
        kept.append({"type": "wait", "milliseconds": wait_for})
    screenshot = "screenshot" in formats
    for action in body.get("actions") or []:
        if not isinstance(action, dict) or not isinstance(action.get("type"), str):
            raise Unsupported("Each action needs a type.", "invalid_request")
        kind = action["type"]
        if kind in {"press", "executeJavascript", "pdf", "scrape"}:
            raise Unsupported(f"Action {kind!r} is not supported. Supported actions are click, scroll, wait, type, and screenshot.")
        if kind not in {"wait", "scroll", "click", "type", "write", "screenshot"}:
            raise Unsupported(f"Action {kind!r} is not supported. Supported actions are click, scroll, wait, type, and screenshot.")
        if kind == "screenshot":
            screenshot = True
            if "screenshot" not in formats:
                formats.append("screenshot")
        kept.append(action)
    from .browser import validate_actions
    try:
        kept = validate_actions(kept) if kept else []
    except ValueError as exc:
        raise Unsupported(str(exc), "invalid_request") from exc
    if "changeTracking" in formats and not hosted:
        raise Unsupported("changeTracking is available on the hosted API, which keeps the previous copy for the account.")
    options = body.get("changeTrackingOptions")
    if options not in (None, {}):
        if "changeTracking" not in formats:
            formats.append("changeTracking")
        modes = options.get("modes") if isinstance(options, dict) else None
        if modes and any(mode not in {"git-diff", "json"} for mode in modes):
            raise Unsupported("changeTracking modes are git-diff and json.")
        if isinstance(options, dict) and (options.get("schema") or options.get("prompt") or options.get("tag")):
            raise Unsupported("changeTracking schema, prompt, and tag are not supported.")
    apex = {"url": url, "render": "always" if screenshot or kept or mobile else "auto", "screenshot": screenshot}
    for entry in body.get("formats") or []:
        if isinstance(entry, dict) and entry.get("type") == "screenshot" and len(entry) > 1:
            apex["screenshot_options"] = {key: value for key, value in entry.items() if key != "type"}
    if cache is False:
        apex["cache"] = False
    if lockdown:
        if cache is False or screenshot or kept or mobile or headers or location or json_spec or "changeTracking" in formats:
            raise Unsupported("lockdown supports cached public page formats without headers, actions, screenshots or model extraction.")
        apex.update(cache_only=True, render="never", fallback="none")
    if mobile:
        apex["mobile"] = True
    if headers not in (None, {}):
        apex["headers"] = headers
    if location and isinstance(location.get("languages"), list) and location["languages"]:
        apex.setdefault("headers", {})["Accept-Language"] = ",".join(str(item) for item in location["languages"][:5])
    if only_main is False:
        apex["only_main"] = False
    if include_tags:
        apex["include_tags"] = include_tags
    if exclude_tags:
        apex["exclude_tags"] = exclude_tags
    if "html" in formats or "rawHtml" in formats:
        apex["keep_source"] = True
    if max_age is not None:
        apex["max_age"] = max_age
    if kept:
        apex["actions"] = kept
    if json_spec:
        apex["extract"] = json_spec
    if "changeTracking" in formats:
        apex["outputs"] = ["markdown", "text", "links", "diff"]
    return apex, formats, warnings, timeout


def _links(result):
    found = []
    for link in result.get("links") or []:
        if isinstance(link, dict) and isinstance(link.get("url"), str):
            found.append(link["url"])
        elif isinstance(link, str):
            found.append(link)
    return found


def document_from_result(result, formats, warnings=(), change=None, credits=None, url=None, body=None):
    """Build the document object Firecrawl SDKs read from `data`."""
    source = (result or {}).get("url") or url or ""
    metadata = {"title": (result or {}).get("title") or "", "sourceURL": source, "url": source,
                "statusCode": int((result or {}).get("status") or 200)}
    meta = (result or {}).get("metadata") if isinstance((result or {}).get("metadata"), dict) else {}
    for key in ("description", "language"):
        if isinstance(meta.get(key), str) and meta[key]:
            metadata[key] = meta[key]
    if credits is not None:
        metadata["creditsUsed"] = credits
    data = {"metadata": metadata}
    if "markdown" in formats:
        data["markdown"] = (result or {}).get("markdown") or ""
    if "links" in formats:
        data["links"] = _links(result or {})
    if "screenshot" in formats and (result or {}).get("screenshot_png_base64"):
        data["screenshot"] = "data:image/png;base64," + result["screenshot_png_base64"]
    if "json" in formats:
        extracted = (result or {}).get("extracted") or {}
        data["json"] = extracted.get("data")
        if extracted.get("errors"):
            warnings = tuple(warnings) + tuple(str(item) for item in extracted["errors"][:4])
    if "changeTracking" in formats:
        status = {"new": "new", "unchanged": "same", "changed": "changed"}.get((change or {}).get("status"), "new")
        block = {"changeStatus": status, "visibility": "visible"}
        if (change or {}).get("previous_check"):
            block["previousScrapeAt"] = datetime.fromtimestamp(change["previous_check"], timezone.utc).isoformat()
        if (change or {}).get("diff"):
            block["diff"] = {"text": change["diff"]}
        data["changeTracking"] = block
    notes = [note for note in warnings if note]
    if (result or {}).get("archive"):
        notes.append("Archived copy from the Internet Archive, not the live page. The capture time is in metadata.")
        captured = result["archive"].get("captured")
        if captured:
            metadata["publishedTime"] = captured
    if notes:
        data["warning"] = " ".join(notes)
    from .parity import enrich
    return enrich(data, result, formats, body)


async def _perform(app, account, options, named, timeout_ms, *, complete_document=False):
    async def run():
        return await _box(app)["perform"](account, dict(options), named=named, complete_document=complete_document)
    try:
        if timeout_ms:
            async with asyncio.timeout(timeout_ms / 1000):
                response = await run()
        else:
            response = await run()
    except TimeoutError:
        return None, fc_error(408, "The scrape exceeded the timeout.", "timeout")
    try:
        payload = json.loads(response.body)
    except Exception:
        payload = {"error": "The scrape did not return JSON.", "code": "source_failed"}
    if response.status != 200:
        payload["success"] = False
        payload.setdefault("error", "Scrape failed.")
        payload.setdefault("code", "error")
        return None, web.json_response(payload, status=response.status)
    return payload, None


async def _scrape(app, account, body, version, request):
    try:
        apex, formats, warnings, timeout = translate_scrape(body, hosted=bool(_box(app).get("hosted")))
    except ScrapeError as exc:
        return fc_error(400, str(exc), exc.code or "invalid_request")
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    payload, failed = await _perform(app, account, apex, True, timeout, complete_document=version == 2)
    if failed is not None:
        return failed
    data = document_from_result(payload.get("result") or {}, formats, warnings, payload.get("change"), payload.get("credits_used"), apex["url"], body)
    return web.json_response({"success": True, "data": data})


async def handle_scrape(request, body, version):
    return await _scrape(request.app, request["account"], body, version, request)


def _plan_cap(app, account, key, default):
    billing = _box(app)["billing"]
    try:
        plan = billing.db.execute("SELECT plan FROM accounts WHERE id=?", (account,)).fetchone()[0]
    except Exception:
        return default
    if key == "crawl":
        return PAGE_LIMITS.get(plan, default)
    return billing.limits(account).get(key, default)


def _purge(app):
    cutoff = time.time() - KEEP_SECONDS
    jobs = _box(app)["jobs"]
    for ident, job in list(jobs.items()):
        if job["created"] < cutoff:
            jobs.pop(ident, None)


def _new_job(app, account, kind, url, limit, version):
    _purge(app)
    ident = {"batch": "fb_", "agent": "ag_", "extract": "ex_", "research": "dr_"}.get(kind, "fc_") + secrets.token_hex(8)
    job = {"id": ident, "account": account, "kind": kind, "version": version, "url": url, "status": "scraping",
           "limit": limit, "completed": 0, "failed": 0, "credits": 0, "data": [], "errors": [], "robots": [],
           "cancel": False, "warning": None, "created": time.time(),
           "expires": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()}
    _box(app)["jobs"][ident] = job
    return job


def _own(app, account, ident):
    _purge(app)
    job = _box(app)["jobs"].get(ident if isinstance(ident, str) else "")
    if not job or job["account"] != account:
        return None
    return job


def _status_body(app, request, job, skip):
    if job["cancel"] and job["status"] == "scraping":
        shown = "cancelled"
    else:
        shown = job["status"]
    terminal = shown in {"completed", "failed", "cancelled"}
    total = job["completed"] + job["failed"] if terminal else job["limit"]
    page = job["data"][skip:skip + PAGE]
    body = {"success": True, "status": shown, "total": total, "completed": job["completed"],
            "creditsUsed": job["credits"], "expiresAt": job["expires"], "data": page, "id": job["id"]}
    if job.get("warning"):
        body["warning"] = job["warning"]
    if skip + len(page) < len(job["data"]):
        nxt = _job_url(request, app, job["version"], job["kind"], job["id"]) + f"?skip={skip + len(page)}"
        body["next"] = nxt
    return body


def _skip(value):
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise Unsupported("skip must be 0 or more.", "invalid_request")
    return value


async def handle_job_status(request, ident, version, account=None, skip=None, app=None):
    app = app or request.app
    account = account or request["account"]
    if skip is None and request is not None:
        raw = request.query.get("skip", "0")
        skip = int(raw) if raw.isdigit() else -1
    try:
        skip = _skip(0 if skip is None else skip)
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    job = _own(app, account, ident)
    if not job or job["kind"] not in {"crawl", "batch"}:
        return fc_error(404, "No such job on this account.", "not_found")
    return web.json_response(_status_body(app, request, job, skip))


async def handle_active(request, version):
    account = request["account"]
    rows = [{"id": job["id"], "url": job["url"], "status": job["status"]}
            for job in _box(request.app)["jobs"].values() if job["account"] == account and job["kind"] == "crawl"]
    return web.json_response({"success": True, "crawls": rows})


async def handle_errors(request):
    job = _own(request.app, request["account"], request.match_info["job"])
    if not job:
        return fc_error(404, "No such job on this account.", "not_found")
    return web.json_response({"success": True, "errors": job["errors"], "robotsBlocked": job["robots"]})


async def handle_cancel(request, ident):
    job = _own(request.app, request["account"], ident)
    if not job or job["kind"] not in {"crawl", "batch"}:
        return fc_error(404, "No such job on this account.", "not_found")
    if job["status"] != "scraping":
        return fc_error(409, "The job is already " + job["status"] + ".", "already_finished")
    job["cancel"] = True
    job["status"] = "cancelled"
    task = job.get("task")
    if task and not task.done():
        task.cancel()
    return web.json_response({"success": True, "status": "cancelled"})


def _directory(url):
    path = urlsplit(url).path or "/"
    return path if path.endswith("/") else path + "/"


def _same_site(url, start, subdomains):
    host = (urlsplit(url).hostname or "").lower()
    base = (urlsplit(start).hostname or "").lower()

    def norm(value):
        return value[4:] if value.startswith("www.") else value
    if norm(host) == norm(base):
        return True
    return bool(subdomains and host.endswith("." + norm(base)))


def _pattern_hit(url, pattern):
    path = urlsplit(url).path or "/"
    token = pattern[:-1] if pattern.endswith("*") else pattern
    return path.startswith(token) or token in path


def translate_crawl(body, cap):
    if not isinstance(body, dict):
        raise Unsupported("Expected a JSON object.", "invalid_request")
    allowed = {"url", "limit", "origin", "integration", "scrapeOptions", "includePaths", "excludePaths", "maxDepth",
               "maxDiscoveryDepth", "sitemap", "ignoreSitemap", "ignoreQueryParameters", "deduplicateSimilarURLs",
               "crawlEntireDomain", "allowExternalLinks", "allowSubdomains", "allowBackwardLinks", "delay",
               "maxConcurrency", "zeroDataRetention", "regexOnFullURL", "ignoreRobotsTxt", "robotsUserAgent",
               "webhook", "prompt", "timeout"}
    _unknown(body, allowed)
    url = body.get("url")
    if not isinstance(url, str):
        raise Unsupported("url is required.", "invalid_request")
    url = check_url(url)
    limit = _int(body, "limit", 1, cap) or min(25, cap)
    if "limit" not in body:
        limit = min(25, cap)
    depth = _int(body, "maxDepth", 0, CRAWL_DEPTH)
    discovery = _int(body, "maxDiscoveryDepth", 0, CRAWL_DEPTH)
    if depth is not None and discovery is not None and depth != discovery:
        raise Unsupported("maxDepth and maxDiscoveryDepth differ. Pass one depth.")
    if body.get("prompt"):
        raise Unsupported("A natural-language crawl prompt is not supported. Pass limit, maxDepth, includePaths, and scrapeOptions.")
    try:
        from .notify import parse_webhook
        webhook = parse_webhook(body.get("webhook"))
    except (ScrapeError, ValueError) as exc:
        raise Unsupported(str(exc), getattr(exc, "code", None) or "invalid_request") from exc
    if body.get("timeout") is not None:
        raise Unsupported("timeout on crawl is not supported. A crawl stops at 30 minutes or at its page limit.")
    _flag(body, "ignoreRobotsTxt", "Crawls obey robots.txt. ignoreRobotsTxt is not supported.")
    if body.get("robotsUserAgent"):
        raise Unsupported("A custom robots User-Agent is not supported.")
    _flag(body, "zeroDataRetention", "zeroDataRetention is not supported. Crawl pages follow the normal retention of this account.")
    _flag(body, "allowExternalLinks", "allowExternalLinks is not supported. A crawl stays on the site it starts from.")
    if _bool(body, "regexOnFullURL"):
        raise Unsupported("regexOnFullURL is not supported. includePaths and excludePaths are path prefixes; a trailing * is a prefix too.")
    include = _strings(body, "includePaths") or []
    exclude = _strings(body, "excludePaths") or []
    for pattern in include + exclude:
        if any(ch in pattern for ch in "()[]{}+?\\"):
            raise Unsupported(f"Path pattern {pattern!r} looks like a regular expression, which is not supported.")
    mode = body.get("sitemap") or "include"
    if _bool(body, "ignoreSitemap"):
        if body.get("sitemap") not in (None, "skip"):
            raise Unsupported("ignoreSitemap conflicts with sitemap.")
        mode = "skip"
    if mode not in {"include", "skip", "only"}:
        raise Unsupported('sitemap must be "include", "skip", or "only".', "invalid_request")
    if body.get("scrapeOptions") is not None and not isinstance(body.get("scrapeOptions"), dict):
        raise Unsupported("scrapeOptions must be an object.", "invalid_request")
    scrape_body = dict(body.get("scrapeOptions") or {})
    scrape_body["url"] = url
    return {"url": url, "limit": limit, "depth": CRAWL_DEPTH if depth is None and discovery is None else (depth if depth is not None else discovery),
            "include": include, "exclude": exclude, "sitemap": mode,
            "entire": bool(_bool(body, "crawlEntireDomain") or _bool(body, "allowBackwardLinks")),
            "subdomains": bool(_bool(body, "allowSubdomains")),
            "delay": _int(body, "delay", 0, 30, "seconds") or 0,
            "concurrency": _int(body, "maxConcurrency", 1, 20),
            "drop_query": bool(_bool(body, "ignoreQueryParameters")),
            "similar": _bool(body, "deduplicateSimilarURLs") is not False,
            "scrape_body": scrape_body, "webhook": webhook}


def _prepare_crawl(body, cap, hosted):
    spec = translate_crawl(body, cap)
    apex, formats, warnings, timeout = translate_scrape(spec["scrape_body"], hosted=hosted)
    spec.update(formats=formats, warnings=warnings, timeout=timeout, apex=apex)
    return spec


def _canon(url, drop_query, similar):
    url = urldefrag(url)[0]
    if drop_query or similar:
        parts = urlsplit(url)
        url = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", "" if drop_query or similar else parts.query, ""))
    if similar and url.endswith("/") and urlsplit(url).path not in ("", "/"):
        url = url[:-1]
    return url


async def _crawl(app, job, account, spec):
    queue, seen = [(spec["url"], 0)], set()
    start = spec["url"]

    def offer(url, depth):
        try:
            url = check_url(url)
        except ScrapeError:
            return
        key = _canon(url, spec["drop_query"], spec["similar"])
        if key in seen or depth > spec["depth"] or len(seen) >= spec["limit"] * 4:
            return
        if not _same_site(url, start, spec["subdomains"]):
            return
        if not spec["entire"] and not (urlsplit(url).path or "/").startswith(_directory(start)):
            return
        if spec["include"] and not any(_pattern_hit(url, pattern) for pattern in spec["include"]):
            return
        if any(_pattern_hit(url, pattern) for pattern in spec["exclude"]):
            return
        path = urlsplit(url).path.lower()
        if path.endswith(SKIP):
            return
        seen.add(key)
        queue.append((url, depth))

    seen.add(_canon(start, spec["drop_query"], spec["similar"]))
    if spec["sitemap"] != "skip":
        mapper = _box(app).get("map")
        if mapper:
            try:
                found = await mapper(start, spec["limit"], None, spec["sitemap"])
            except Exception:
                logging.warning("firecrawl crawl sitemap skipped url=%s", start)
                found = []
            for item in found or []:
                offer(item.get("url") if isinstance(item, dict) else item, 1)
    follow = spec["sitemap"] != "only"
    slots = spec["concurrency"] or _plan_cap(app, account, "concurrency", 2)
    slots = max(1, min(slots, _plan_cap(app, account, "concurrency", 2), 4))
    if spec["concurrency"] and spec["concurrency"] > slots:
        job["warning"] = f"maxConcurrency was limited to {slots}, the concurrency available on this plan."

    async def worker():
        while queue and not job["cancel"] and job["completed"] + job["failed"] < spec["limit"]:
            url, depth = queue.pop(0)
            if spec["delay"]:
                await asyncio.sleep(spec["delay"])
            if job["cancel"]:
                return
            options = dict(spec["apex"])
            options["url"] = url
            if "outputs" in options:
                options = {key: value for key, value in options.items() if key != "outputs"}
                options["outputs"] = ["markdown", "text", "links", "diff"]
            payload, failed = await _perform(app, account, options, False, spec["timeout"])
            if job["cancel"]:
                return
            if failed is not None:
                try:
                    problem = json.loads(failed.body)
                except Exception:
                    problem = {}
                job["failed"] += 1
                message = problem.get("error") or "page failed"
                job["errors"].append({"id": str(job["failed"]), "timestamp": datetime.now(timezone.utc).isoformat(),
                                      "url": url, "error": message})
                if problem.get("code") == "robots_denied":
                    job["robots"].append(url)
                if problem.get("code") in {"insufficient_credits", "inactive_plan"} or failed.status == 402:
                    job["warning"] = message
                    job["cancel"] = True
                if failed.status in {429, 408}:
                    job["warning"] = message
                    job["cancel"] = True
                continue
            result = payload.get("result") or {}
            job["completed"] += 1
            job["credits"] += int(payload.get("credits_used") or 0)
            job["data"].append(document_from_result(result, spec["formats"], spec["warnings"], payload.get("change"), payload.get("credits_used"), url))
            if job.get("webhook") and "page" in job["webhook"].get("events", []):
                await _notify(job, "page", url, [job["data"][-1]])
            if follow:
                for link in _links(result):
                    offer(link, depth + 1)

    await asyncio.gather(*(worker() for _ in range(slots)))


async def _notify(job, event, url=None, data=None):
    if not job.get("webhook"):
        return
    from .notify import deliver
    kind = "batch_scrape" if job["kind"] == "batch" else job["kind"]
    await deliver(job["webhook"], event, {"id": job["id"], "type": kind + "." + event,
                                          "success": event != "failed", "data": data or [],
                                          "status": job.get("status"), "url": url or job.get("url"),
                                          "completed": job.get("completed", 0), "failed": job.get("failed", 0),
                                          "warning": job.get("warning")})


async def _finish(job, runner, *args):
    try:
        await _notify(job, "started")
        await runner(*args)
    except asyncio.CancelledError:
        job["status"] = "cancelled"
        await _notify(job, "failed")
        raise
    except Exception:
        logging.exception("firecrawl job %s", job["id"])
        job["status"] = "failed"
        job["warning"] = job["warning"] or "The job stopped unexpectedly. Pages already collected are kept."
        await _notify(job, "failed")
        return
    if job["status"] == "scraping":
        if job["cancel"]:
            job["status"] = "cancelled"
        elif job["completed"] == 0 and job["failed"]:
            job["status"] = "failed"
            job["warning"] = job["warning"] or "No page could be read."
        else:
            job["status"] = "completed"
    await _notify(job, "completed" if job["status"] == "completed" else "failed")


async def _crawl_params(app, account, url, prompt):
    from .llm import extract_json, providers
    from .product_facts import EXTRACT_CREDITS_PROPOSED

    url = check_url(url)
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 2000:
        raise Unsupported("prompt must contain 1–2000 characters.", "invalid_request")
    billing = _box(app)["billing"]
    if not providers():
        return None, fc_error(503, "Configure a model provider to generate crawl parameters.", "not_configured")
    if _box(app)["hosted"] and billing.limits(account)["price"] == 0:
        return None, fc_error(402, "Crawl parameter generation needs a paid plan.", "paid_plan_required")
    cap = _plan_cap(app, account, "crawl", 1000)
    properties = {name: {"type": "array", "maxItems": 20, "items": {"type": "string", "maxLength": 200}}
                  for name in ("includePaths", "excludePaths")}
    properties.update({"maxDiscoveryDepth": {"type": "integer", "minimum": 0, "maximum": CRAWL_DEPTH},
                       "limit": {"type": "integer", "minimum": 1, "maximum": cap},
                       "sitemap": {"enum": ["include", "skip", "only"]},
                       "crawlEntireDomain": {"type": "boolean"}, "ignoreQueryParameters": {"type": "boolean"}})
    schema = {"type": "object", "properties": properties, "additionalProperties": False}
    try:
        billing.reserve(account, EXTRACT_CREDITS_PROPOSED)
    except QuotaExceeded as exc:
        return None, fc_error(402, str(exc), "insufficient_credits")
    try:
        answer = await extract_json("Crawl starting URL: " + url + "\nRequested scope: " + prompt.strip(), {
            "schema": schema, "prompt": "Translate the scope into crawl parameters. Use literal URL path prefixes and no regex. Omit unsupported parameters."})
        picked = {key: value for key, value in answer["data"].items() if key in properties}
        generated = {"url": url, **picked}
        translate_crawl(generated, cap)
    except asyncio.CancelledError:
        billing.refund(account, EXTRACT_CREDITS_PROPOSED)
        raise
    except Exception:
        billing.refund(account, EXTRACT_CREDITS_PROPOSED)
        return None, fc_error(502, "The model did not return valid crawl parameters.", "invalid_model_result")
    if answer.get("cached"):
        billing.refund(account, EXTRACT_CREDITS_PROPOSED)
    return generated, None


async def handle_crawl_start(request, body, version):
    app = request.app
    account = request["account"]
    try:
        cap = _plan_cap(app, account, "crawl", 1000)
        hosted = bool(_box(app).get("hosted"))
        if isinstance(body, dict) and body.get("prompt"):
            explicit = {key: value for key, value in body.items() if key != "prompt"}
            _prepare_crawl(explicit, cap, hosted)
            generated, failed = await _crawl_params(app, account, body.get("url"), body["prompt"])
            if failed is not None:
                return failed
            if "maxDepth" in explicit:
                generated.pop("maxDiscoveryDepth", None)
            if "ignoreSitemap" in explicit:
                generated.pop("sitemap", None)
            body = {**generated, **explicit}
        spec = _prepare_crawl(body, cap, hosted)
    except ScrapeError as exc:
        return fc_error(400, str(exc), exc.code or "invalid_request")
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    if _box(app)["billing"].remaining(account) < 1:
        return fc_error(402, "Not enough credits.", "insufficient_credits")
    job = _new_job(app, account, "crawl", spec["url"], spec["limit"], version)
    job["webhook"] = spec.get("webhook")
    job["task"] = asyncio.create_task(_finish(job, _crawl, app, job, account, spec))
    return web.json_response({"success": True, "id": job["id"], "url": _job_url(request, app, version, "crawl", job["id"])})


def _batch_urls(body):
    raw = body.get("urls")
    if not isinstance(raw, list) or not raw:
        raise Unsupported("urls must list at least one URL.", "invalid_request")
    cap = async_batch_max()
    if len(raw) > cap:
        raise Unsupported(f"This service accepts at most {cap} URLs in one batch scrape. Split the list.", "invalid_request")
    ignore = bool(_bool(body, "ignoreInvalidURLs"))
    urls, invalid = [], []
    for item in raw:
        value = item.get("url") if isinstance(item, dict) else item
        try:
            if not isinstance(value, str):
                raise ScrapeError("invalid_url", "Each batch entry needs a url string.")
            urls.append(check_url(value))
        except ScrapeError:
            invalid.append(value if isinstance(value, str) else "")
    if invalid and not ignore:
        raise Unsupported("Invalid URL in batch: " + ", ".join(invalid[:5]) + ". Pass ignoreInvalidURLs to skip them.", "invalid_request")
    if not urls:
        raise Unsupported("No valid URLs to scrape.", "invalid_request")
    return urls, [item for item in invalid if item]


async def _batch(app, job, account, urls, spec):
    slots = max(1, min(spec.get("concurrency") or _plan_cap(app, account, "concurrency", 2), _plan_cap(app, account, "concurrency", 2), len(urls)))

    async def one(url):
        if job["cancel"]:
            return
        options = dict(spec["apex"])
        options["url"] = url
        payload, failed = await _perform(app, account, options, True, spec["timeout"])
        if failed is not None:
            try:
                problem = json.loads(failed.body)
            except Exception:
                problem = {}
            job["failed"] += 1
            job["errors"].append({"id": str(job["failed"]), "timestamp": datetime.now(timezone.utc).isoformat(),
                                  "url": url, "error": problem.get("error") or "page failed"})
            return
        job["completed"] += 1
        job["credits"] += int(payload.get("credits_used") or 0)
        job["data"].append(document_from_result(payload.get("result") or {}, spec["formats"], spec["warnings"], payload.get("change"), payload.get("credits_used"), url))
        if job.get("webhook") and "page" in job["webhook"].get("events", []):
            await _notify(job, "page", url, [job["data"][-1]])

    pending = iter(urls)

    async def worker():
        for url in pending:
            if job["cancel"]:
                return
            await one(url)

    await asyncio.gather(*(worker() for _ in range(slots)))


async def handle_batch_start(request, version):
    body = await request.json()
    app, account = request.app, request["account"]
    try:
        if not isinstance(body, dict):
            raise Unsupported("Expected a JSON object.", "invalid_request")
        _unknown(body, SCRAPE_FIELDS | {"urls", "ignoreInvalidURLs", "maxConcurrency", "appendToId", "webhook", "auditMetadata"})
        from .notify import parse_webhook
        try:
            webhook = parse_webhook(body.get("webhook"))
        except (ScrapeError, ValueError) as exc:
            raise Unsupported(str(exc), getattr(exc, "code", None) or "invalid_request") from exc
        if body.get("appendToId"):
            raise Unsupported("appendToId is not supported. Start a new batch.")
        if body.get("auditMetadata") not in (None, {}):
            raise Unsupported("auditMetadata is not supported.")
        _flag(body, "zeroDataRetention", "zeroDataRetention is not supported.")
        urls, invalid = _batch_urls(body)
        scrape_body = {key: value for key, value in body.items() if key in SCRAPE_FIELDS}
        scrape_body["url"] = urls[0]
        apex, formats, warnings, timeout = translate_scrape(scrape_body, hosted=bool(_box(app).get("hosted")))
        concurrency = _int(body, "maxConcurrency", 1, 20)
    except ScrapeError as exc:
        return fc_error(400, str(exc), exc.code or "invalid_request")
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    spec = {"apex": apex, "formats": formats, "warnings": warnings, "timeout": timeout, "concurrency": concurrency}
    job = _new_job(app, account, "batch", urls[0], len(urls), version)
    job["webhook"] = webhook
    if concurrency and concurrency > _plan_cap(app, account, "concurrency", 2):
        job["warning"] = "maxConcurrency was limited to the concurrency available on this plan."
    job["task"] = asyncio.create_task(_finish(job, _batch, app, job, account, urls, spec))
    reply = {"success": True, "id": job["id"], "url": _job_url(request, app, version, "batch", job["id"])}
    if invalid:
        reply["invalidURLs"] = invalid
    return web.json_response(reply)


def live_search_request(body):
    """type web|news|images, or web/news/images true, selects the live index rather than saved pages."""
    if not isinstance(body, dict):
        return False
    if is_firecrawl_request(body):
        return True
    kind = body.get("type")
    if isinstance(kind, str) and kind.strip().lower() in {"web", "news", "images"}:
        return True
    return any(body.get(name) is True for name in ("web", "news", "images"))


def _search_sources(body):
    raw = body.get("sources")
    if raw is None:
        picked = []
        kind = body.get("type")
        if isinstance(kind, str) and kind.strip().lower() in {"web", "news", "images"}:
            picked.append(kind.strip().lower())
        for name in ("web", "news", "images"):
            if body.get(name) is True and name not in picked:
                picked.append(name)
        return picked or ["web"]
    if not isinstance(raw, list) or not raw:
        raise Unsupported("sources must be a list.", "invalid_request")
    kinds = []
    for item in raw:
        kind = item if isinstance(item, str) else item.get("type") if isinstance(item, dict) else None
        if kind not in {"web", "news", "images"}:
            raise Unsupported("sources must be web, news, or images.", "invalid_request")
        if kind not in kinds:
            kinds.append(kind)
    return kinds


async def _search_call(provider, query, limit, source):
    if source == "web":
        return await provider(query, limit)
    return await provider(query, limit, source)


RESEARCH_DOMAINS = ("arxiv.org", "pubmed.ncbi.nlm.nih.gov", "nature.com", "science.org", "biorxiv.org", "medrxiv.org")


def _in_domains(host, domains):
    return any(host == name or host.endswith("." + name) for name in domains)


async def handle_search(request, body, version):
    app, account = request.app, request["account"]
    try:
        if not isinstance(body, dict):
            raise Unsupported("Expected a JSON object.", "invalid_request")
        _unknown(body, {"query", "origin", "integration", "limit", "sources", "type", "web", "news", "images", "scrapeOptions", "tbs", "location",
                        "country", "lang", "timeout", "ignoreInvalidURLs", "categories", "includeDomains",
                        "excludeDomains", "highlights", "enterprise", "threatProtection", "toolDetail", "domainTools"})
        query = body.get("query")
        if not isinstance(query, str) or not 1 <= len(query) <= 300:
            raise Unsupported("query must contain 1–300 characters.", "invalid_request")
        limit = _int(body, "limit", 1, SEARCH_LIMIT) or min(5, SEARCH_LIMIT)
        if "limit" not in body:
            limit = min(5, SEARCH_LIMIT)
        sources = _search_sources(body)
        categories = _strings(body, "categories", 4) or []
        if set(categories) - {"research", "pdf"}:
            raise Unsupported("Search categories supported by this adapter are research and pdf. Developer and government require dedicated indexes.")
        if categories and sources != ["web"]:
            raise Unsupported("Search categories require the web source.", "invalid_request")
        for key, message in (
            ("tbs", "tbs time filters are not supported."),
            ("location", "Search location is not supported."),
            ("country", "Search country is not supported."),
            ("lang", "Search language is not supported."),
            ("highlights", "Search highlights are not supported."),
            ("enterprise", "Enterprise search options are not supported."),
            ("threatProtection", "threatProtection is not supported."),
            ("toolDetail", "toolDetail search is not supported."),
            ("domainTools", "domainTools search is not supported."),
        ):
            if body.get(key) not in (None, {}, [], ""):
                raise Unsupported(message)
        include = [domain.lower().strip(".") for domain in _strings(body, "includeDomains", 20) or []]
        exclude = [domain.lower().strip(".") for domain in _strings(body, "excludeDomains", 20) or []]
        if include and exclude:
            raise Unsupported("includeDomains and excludeDomains cannot both be set.", "invalid_request")
        search_timeout = _int(body, "timeout", 1000, SCRAPE_TIMEOUT_MS, "milliseconds")
        scrape_spec = None
        if body.get("scrapeOptions") not in (None, {}):
            if not isinstance(body.get("scrapeOptions"), dict):
                raise Unsupported("scrapeOptions must be an object.", "invalid_request")
            sample = dict(body["scrapeOptions"])
            sample["url"] = "https://example.com/"
            apex, formats, warnings, timeout = translate_scrape(sample, hosted=bool(_box(app).get("hosted")))
            scrape_spec = (apex, formats, warnings, timeout)
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    provider = _box(app).get("search")
    if provider is None:
        from .hosted_search import brave, configured
        provider = brave if configured() else None
    if provider is None:
        return fc_error(503, "Web search is not enabled on this service yet. Use the Apex saved-page search for pages this account has already scraped.", "not_configured")
    billing = _box(app)["billing"]
    # Results only: 1 credit per source for each 10 results asked for. Page reads are
    # charged later, and only when scrapeOptions asks for page content.
    reserved = search_credits(limit, len(sources))
    try:
        billing.reserve(account, reserved)
    except QuotaExceeded as exc:
        return fc_error(402, str(exc), "insufficient_credits")
    grouped = {}
    try:
        async with asyncio.timeout(search_timeout / 1000 if search_timeout else None):
            for source in sources:
                found = await _search_call(provider, query, limit, source)
                rows = []
                for item in found or []:
                    if not isinstance(item, dict) or not isinstance(item.get("url"), str):
                        continue
                    parsed = urlsplit(item["url"])
                    host = parsed.hostname or ""
                    if (include and not _in_domains(host, include)) or _in_domains(host, exclude):
                        continue
                    matches = {"pdf": parsed.path.lower().endswith(".pdf"), "research": _in_domains(host, RESEARCH_DOMAINS)}
                    category = next((name for name in categories if matches[name]), None)
                    if categories and category is None:
                        continue
                    row = {"url": item["url"], "title": item.get("title") or item.get("name") or "",
                           "description": item.get("description") or item.get("snippet") or ""}
                    if category:
                        row["category"] = category
                    if item.get("image"):
                        row["image"] = item["image"]
                    rows.append(row)
                    if len(rows) == limit:
                        break
                grouped[source] = rows
    except TimeoutError:
        billing.refund(account, reserved)
        return fc_error(408, "Search exceeded the timeout. The search credits were returned.", "timeout")
    except asyncio.CancelledError:
        billing.refund(account, reserved)
        raise
    except Exception:
        billing.refund(account, reserved)
        logging.exception("firecrawl search")
        return fc_error(502, "Web search failed. The search credits were returned.", "source_failed")
    if not any(grouped.values()):
        billing.refund(account, reserved)
    if scrape_spec:
        apex, formats, warnings, timeout = scrape_spec
        for rows in grouped.values():
            for row in rows:
                options = dict(apex)
                options["url"] = row["url"]
                payload, failed = await _perform(app, account, options, True, timeout)
                if failed is None:
                    doc = document_from_result(payload.get("result") or {}, formats, warnings, payload.get("change"), payload.get("credits_used"), row["url"], body["scrapeOptions"])
                    row.update({key: value for key, value in doc.items() if key != "metadata"})
    if version == 1 and sources == ["web"]:
        return web.json_response({"success": True, "data": grouped["web"]})
    return web.json_response({"success": True, "data": grouped})


async def handle_map(request, body, version):
    app, account = request.app, request["account"]
    try:
        if not isinstance(body, dict):
            raise Unsupported("Expected a JSON object.", "invalid_request")
        _unknown(body, {"url", "origin", "integration", "search", "limit", "sitemap", "ignoreSitemap", "sitemapOnly",
                        "includeSubdomains", "ignoreQueryParameters", "timeout", "location", "useIndex"})
        url = body.get("url")
        if not isinstance(url, str):
            raise Unsupported("url is required.", "invalid_request")
        url = check_url(url)
        limit = _int(body, "limit", 1, MAP_LIMIT) or min(1000, MAP_LIMIT)
        if "limit" not in body:
            limit = min(1000, MAP_LIMIT)
        search = body.get("search")
        if search is not None and (not isinstance(search, str) or len(search) > 200):
            raise Unsupported("search must be at most 200 characters.", "invalid_request")
        timeout = _int(body, "timeout", 1000, 45000, "milliseconds")
        _flag(body, "includeSubdomains", "includeSubdomains is not supported for map. Results stay on the host you named.")
        if body.get("location") not in (None, {}):
            raise Unsupported("location is not supported for map.")
        if _bool(body, "useIndex"):
            raise Unsupported("useIndex is not supported. Map reads robots.txt, sitemaps, and links on the start page.")
        mode = body.get("sitemap") or "include"
        if _bool(body, "ignoreSitemap"):
            mode = "skip"
        if _bool(body, "sitemapOnly"):
            if mode == "skip":
                raise Unsupported("sitemapOnly conflicts with ignoreSitemap.")
            mode = "only"
        if mode not in {"include", "skip", "only"}:
            raise Unsupported('sitemap must be "include", "skip", or "only".', "invalid_request")
        drop_query = bool(_bool(body, "ignoreQueryParameters"))
    except ScrapeError as exc:
        return fc_error(400, str(exc), exc.code or "invalid_request")
    except Unsupported as exc:
        return fc_error(400, str(exc), exc.code)
    mapper = _box(app).get("map")
    billing = _box(app)["billing"]
    try:
        billing.reserve(account, 1)
    except QuotaExceeded as exc:
        return fc_error(402, str(exc), "insufficient_credits")
    try:
        if timeout:
            async with asyncio.timeout(timeout / 1000):
                found = await mapper(url, limit, search, mode)
        else:
            found = await mapper(url, limit, search, mode)
    except TimeoutError:
        billing.refund(account, 1)
        return fc_error(408, "The map exceeded the timeout.", "timeout")
    except Exception:
        billing.refund(account, 1)
        logging.exception("firecrawl map")
        return fc_error(502, "Map failed before any links were returned.", "source_failed")
    links = []
    for item in found or []:
        value = item.get("url") if isinstance(item, dict) else item
        if not isinstance(value, str):
            continue
        if drop_query:
            parts = urlsplit(value)
            value = urlunsplit((parts.scheme, parts.netloc, parts.path or "/", "", ""))
        if version == 1:
            links.append(value)
        else:
            entry = {"url": value}
            if isinstance(item, dict):
                if item.get("title"):
                    entry["title"] = item["title"]
                if item.get("description"):
                    entry["description"] = item["description"]
            links.append(entry)
        if len(links) >= limit:
            break
    if not links:
        billing.refund(account, 1)
    return web.json_response({"success": True, "links": links})


async def live_map(url, limit, search, mode):
    """Default map: robots.txt, sitemaps, and links on the start page. `mode` is include, skip, or only."""
    from .discovery import site_map
    from .network import Fetcher
    from .settings import Settings
    from .store import Store
    settings = Settings()
    async with Fetcher(settings, Store(settings)) as fetcher:
        found = await site_map(fetcher, url, limit=limit, search=search, include_links=mode != "only",
                               max_sitemaps=0 if mode == "skip" else 20)
    return found.get("urls") or []


def install(app, billing, perform, search_provider, *, apex_v1):
    app[_STATE] = {"perform": perform, "billing": billing, "search": search_provider, "jobs": {},
                   "hosted": apex_v1, "map": live_map, "site": ""}

    async def stop_jobs(app):
        tasks = [job["task"] for job in _box(app)["jobs"].values() if "task" in job and not job["task"].done()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    app.on_cleanup.append(stop_jobs)

    async def scrape_v2(request):
        if request.content_type != "application/json":
            raise web.HTTPUnsupportedMediaType()
        return await handle_scrape(request, await request.json(), 2)

    async def crawl_v2(request):
        return await handle_crawl_start(request, await request.json(), 2)

    async def params_preview(request):
        body = await request.json()
        if not isinstance(body, dict):
            return fc_error(400, "Expected a JSON object.", "invalid_request")
        try:
            _unknown(body, {"url", "prompt"})
            generated, failed = await _crawl_params(app, request["account"], body.get("url"), body.get("prompt"))
        except (ScrapeError, Unsupported) as exc:
            return fc_error(400, str(exc), exc.code)
        return failed if failed is not None else web.json_response({"success": True, "data": generated})

    async def status_v2(request):
        return await handle_job_status(request, request.match_info["job"], 2)

    async def cancel_v2(request):
        return await handle_cancel(request, request.match_info["job"])

    def batch_route(version):
        async def start(request):
            return await handle_batch_start(request, version)
        return start

    async def map_v2(request):
        return await handle_map(request, await request.json(), 2)

    async def search_v2(request):
        return await handle_search(request, await request.json(), 2)

    async def active_v2(request):
        return await handle_active(request, 2)

    def batch_status(version):
        async def status(request):
            return await handle_job_status(request, request.match_info["job"], version)
        return status

    async def batch_cancel(request):
        return await handle_cancel(request, request.match_info["job"])

    app.router.add_post("/v2/scrape", scrape_v2)
    app.router.add_post("/v2/map", map_v2)
    app.router.add_post("/v2/search", search_v2)
    app.router.add_post("/v2/crawl", crawl_v2)
    app.router.add_post("/v2/crawl/params-preview", params_preview)
    app.router.add_get("/v2/crawl/active", active_v2)
    app.router.add_get("/v2/crawl/{job}/errors", handle_errors)
    app.router.add_get("/v2/crawl/{job}", status_v2)
    app.router.add_delete("/v2/crawl/{job}", cancel_v2)
    app.router.add_post("/v1/batch/scrape", batch_route(1))
    app.router.add_post("/v2/batch/scrape", batch_route(2))
    app.router.add_get("/v1/batch/scrape/{job}", batch_status(1))
    app.router.add_get("/v2/batch/scrape/{job}", batch_status(2))
    app.router.add_delete("/v1/batch/scrape/{job}", batch_cancel)
    app.router.add_delete("/v2/batch/scrape/{job}", batch_cancel)
    app.router.add_get("/v1/crawl/{job}/errors", handle_errors)
    app.router.add_get("/v2/batch/scrape/{job}/errors", handle_errors)
    app.router.add_get("/v1/batch/scrape/{job}/errors", handle_errors)
    if not apex_v1:
        async def crawl_v1(request):
            body = await request.json()
            if not is_firecrawl_request(body):
                return fc_error(400, "This server's /v1/crawl without Firecrawl fields is the Apex crawl, which is not enabled on this process.", "invalid_request")
            return await handle_crawl_start(request, body, 1)

        async def map_v1(request):
            body = await request.json()
            if not is_firecrawl_request(body):
                return fc_error(400, "Send a Firecrawl map body, or use the Apex /v1/map fields url, limit, and search on the hosted API.", "invalid_request")
            return await handle_map(request, body, 1)

        async def search_v1(request):
            body = await request.json()
            if not is_firecrawl_request(body):
                return fc_error(400, "Send a Firecrawl search body. Apex saved-page search is POST /v1/search with query and limit on the hosted API.", "invalid_request")
            return await handle_search(request, body, 1)

        async def active_v1(request):
            return await handle_active(request, 1)

        async def status_v1(request):
            return await handle_job_status(request, request.match_info["job"], 1)

        async def cancel_v1(request):
            return await handle_cancel(request, request.match_info["job"])

        app.router.add_post("/v1/crawl", crawl_v1)
        app.router.add_get("/v1/crawl/active", active_v1)
        app.router.add_get("/v1/crawl/{job}", status_v1)
        app.router.add_delete("/v1/crawl/{job}", cancel_v1)
        app.router.add_post("/v1/map", map_v1)
        app.router.add_post("/v1/search", search_v1)

    async def op_scrape(account, body):
        return await _scrape(app, account, body if isinstance(body, dict) else {}, 2, None)

    async def op_map(account, body):
        request = _OpRequest(app, account)
        return await handle_map(request, body if isinstance(body, dict) else {}, 2)

    async def op_search(account, body):
        request = _OpRequest(app, account)
        return await handle_search(request, body if isinstance(body, dict) else {}, 2)

    async def op_crawl(account, body):
        request = _OpRequest(app, account)
        return await handle_crawl_start(request, body if isinstance(body, dict) else {}, 2)

    async def op_status(account, body):
        body = body if isinstance(body, dict) else {}
        return await handle_job_status(None, body.get("id"), 2, account=account, skip=body.get("skip") or 0, app=app)

    async def op_cancel(account, body):
        request = _OpRequest(app, account)
        return await handle_cancel(request, (body or {}).get("id") if isinstance(body, dict) else None)

    async def op_batch(account, body):
        request = _OpRequest(app, account, body if isinstance(body, dict) else {})
        return await handle_batch_start(request, 2)

    async def op_batch_status(account, body):
        body = body if isinstance(body, dict) else {}
        return await handle_job_status(None, body.get("id"), 2, account=account, skip=body.get("skip") or 0, app=app)

    from .agent_api import install as install_agent
    return {"/fc/scrape": op_scrape, "/fc/map": op_map, "/fc/search": op_search, "/fc/crawl": op_crawl,
            "/fc/crawl/status": op_status, "/fc/crawl/cancel": op_cancel, "/fc/batch": op_batch,
            "/fc/batch/status": op_batch_status, **install_agent(app)}


class _OpRequest:
    """Enough of a request for handlers invoked from MCP, which have an account but no HTTP message."""

    def __init__(self, app, account, body=None):
        self.app = app
        self._body = body
        self.query = {}
        self.headers = {}
        self.scheme = "https"
        self.host = ""
        self.match_info = {}
        self["account"] = account

    def __setitem__(self, key, value):
        setattr(self, key, value)

    def __getitem__(self, key):
        return getattr(self, key)

    async def json(self):
        return self._body or {}
