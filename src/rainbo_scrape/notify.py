"""Outbound webhooks for crawls and monitors. Public URLs only; redirects are not followed."""
import asyncio
import hashlib
import hmac
import json
import logging
import os
import uuid

import aiohttp
import certifi
import ssl

from .policy import PublicResolver, ScrapeError, check_url


def parse_webhook(value):
    """A URL string or {"url", "events"}. Events are started, page, completed, failed, changed."""
    if value in (None, {}):
        return None
    events = {"started", "page", "completed", "failed", "changed"}
    if isinstance(value, str):
        url, chosen = value, {"completed", "failed", "started"}
    elif isinstance(value, dict) and isinstance(value.get("url"), str):
        raw = value.get("events") or ["completed", "failed", "started"]
        if not isinstance(raw, list) or any(item not in events for item in raw):
            raise ValueError("webhook.events must list started, page, completed, failed, or changed")
        url, chosen = value["url"], set(raw)
    else:
        raise ValueError("webhook must be an http(s) URL or an object with url")
    return {"url": check_url(url), "events": sorted(chosen)}


async def deliver(webhook, event, payload):
    """POST one event. Returns True when the receiver answers 2xx. Failures are logged, not raised."""
    if not webhook or event not in set(webhook.get("events") or []):
        return False
    context = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(resolver=PublicResolver(False), ttl_dns_cache=0, ssl=context)
    body = json.dumps({"event": event, "webhookId": str(uuid.uuid4()), **payload}, separators=(",", ":")).encode()
    headers = {"Content-Type": "application/json"}
    secret = os.environ.get("APEX_WEBHOOK_SIGNING_SECRET")
    if secret:
        signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        headers["X-Firecrawl-Signature"] = "sha256=" + signature
    async with aiohttp.ClientSession(connector=connector, trust_env=False, timeout=aiohttp.ClientTimeout(total=5)) as session:
        for attempt in range(3):
            try:
                async with session.post(webhook["url"], data=body, headers=headers, allow_redirects=False) as response:
                    if 200 <= response.status < 300:
                        return True
                    logging.warning("webhook %s returned HTTP %s", event, response.status)
                    if response.status < 500 and response.status != 429:
                        return False
            except (aiohttp.ClientError, ScrapeError, OSError, TimeoutError) as exc:
                logging.warning("webhook %s failed: %s", event, type(exc).__name__)
            if attempt < 2:
                await asyncio.sleep(0.25 * 2**attempt)
    return False

