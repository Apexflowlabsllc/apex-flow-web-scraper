"""Formats, safety flags, and the async batch cap. Pricing tables are not changed here.

APEX_ASYNC_BATCH_MAX defaults to 1000. The synchronous /v1/batch route stays at BATCH_URLS.
APEX_SAFETY_DEFAULT=0 leaves prompt-injection and PII flags off unless a request asks for them.
"""
import os
import re

EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE = re.compile(r"\b(?:\+?1[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]\d{4}\b")
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
INJECTION = (
    "ignore previous instructions", "ignore all previous", "disregard the above",
    "you are now", "system prompt", "do not tell the user",
)


def async_batch_max():
    try:
        return max(1, int(os.environ.get("APEX_ASYNC_BATCH_MAX", "1000")))
    except ValueError:
        return 1000


def safety_enabled(body, key):
    if isinstance(body, dict) and key in body:
        return bool(body.get(key))
    return os.environ.get("APEX_SAFETY_DEFAULT", "0") == "1"


def scan_injection(text):
    lowered = (text or "").lower()
    hits = [phrase for phrase in INJECTION if phrase in lowered]
    return {"flagged": bool(hits), "matches": hits[:5]}


def redact(text):
    out = EMAIL.sub("[email]", text or "")
    out = PHONE.sub("[phone]", out)
    out = SSN.sub("[id]", out)
    return out


def _lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def enrich(data, result, formats, body):
    """Add the extra Firecrawl fields this service can produce without a new model call."""
    text = (result or {}).get("text") or (result or {}).get("markdown") or ""
    if "summary" in formats:
        data["summary"] = " ".join(_lines(text)[:3])[:600]
    if "highlights" in formats:
        data["highlights"] = _lines(text)[:5]
    if "question" in formats:
        question = ""
        for item in (body or {}).get("formats") or []:
            if isinstance(item, dict) and item.get("type") == "question":
                question = item.get("question") or item.get("prompt") or ""
        words = [word.lower() for word in re.findall(r"\w+", question) if len(word) > 3]
        hits = [line for line in _lines(text) if any(word in line.lower() for word in words)]
        data["question"] = {"question": question, "answer": " ".join(hits[:2])[:500]}
    if "images" in formats:
        images = []
        for link in (result or {}).get("links") or []:
            url = link.get("url") if isinstance(link, dict) else link
            if isinstance(url, str) and re.search(r"\.(png|jpe?g|gif|webp|svg)(?:$|\?)", url, re.I):
                images.append(url)
        og = ((result or {}).get("metadata") or {}).get("og:image")
        if isinstance(og, str):
            images.append(og)
        data["images"] = images[:50]
    if "branding" in formats:
        meta = (result or {}).get("metadata") or {}
        data["branding"] = {key: meta[key] for key in ("theme-color", "og:site_name", "application-name") if isinstance(meta.get(key), str)}
    if "product" in formats:
        found = None
        for node in (result or {}).get("structured_data") or []:
            nodes = node if isinstance(node, list) else [node]
            for item in nodes:
                if isinstance(item, dict) and item.get("@type") in {"Product", "product"}:
                    found = {"name": item.get("name"), "description": item.get("description")}
        data["product"] = found
    if "html" in formats:
        data["html"] = (result or {}).get("html") or (result or {}).get("markdown") or ""
    if "rawHtml" in formats:
        data["rawHtml"] = (result or {}).get("raw_html") or ""
    safety = {}
    if safety_enabled(body, "checkPromptInjection"):
        safety["promptInjection"] = scan_injection(text)
    if safety_enabled(body, "redactPII"):
        for key in ("markdown", "summary"):
            if isinstance(data.get(key), str):
                data[key] = redact(data[key])
        if isinstance(data.get("highlights"), list):
            data["highlights"] = [redact(item) for item in data["highlights"]]
        safety["pii"] = "redacted"
    if safety:
        data["safety"] = safety
    return data
