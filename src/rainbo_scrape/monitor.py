"""Scheduled change alerts for URLs the caller names.

A monitor stores the last content hash and a next check time. POST /v1/monitor/tick
(and the in-process loop started with the first monitor) reads due URLs and POSTs
the webhook when the page changed. The first successful read is the baseline and
does not alert. Crawls of a site still obey robots.txt; a monitor names one page.
"""
import asyncio
import hashlib
import json
import secrets
import time

from aiohttp import web

from .notify import deliver, parse_webhook
from .policy import ScrapeError


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS monitors (
        id TEXT PRIMARY KEY, account TEXT, url TEXT, interval_s INTEGER, webhook TEXT,
        last_sha TEXT, next_run REAL, created REAL, last_change REAL, note TEXT)""")


def install(app, billing, perform):
    prepare(billing.db)
    task = {"loop": None}

    async def run_due():
        now = time.time()
        rows = billing.db.execute("SELECT id,account,url,interval_s,webhook,last_sha FROM monitors WHERE next_run<=?", (now,)).fetchall()
        sent = []
        for ident, account, url, interval, webhook_json, last in rows:
            webhook = json.loads(webhook_json)
            try:
                response = await perform(account, {"url": url, "render": "never", "outputs": ["markdown"]}, named=True)
                payload = json.loads(response.body)
            except (ScrapeError, ValueError) as exc:
                billing.db.execute("UPDATE monitors SET next_run=?, note=? WHERE id=?", (now + interval, str(exc)[:300], ident))
                continue
            if response.status != 200:
                billing.db.execute("UPDATE monitors SET next_run=?, note=? WHERE id=?",
                                   (now + interval, (payload.get("error") or "scrape failed")[:300], ident))
                continue
            text = ((payload.get("result") or {}).get("markdown") or "")[:20000]
            sha = hashlib.sha256(text.encode()).hexdigest()
            changed = bool(last) and last != sha
            if changed:
                await deliver(webhook, "changed", {"id": ident, "url": url, "previous_sha256": last, "content_sha256": sha,
                                                   "markdown": text[:4000]})
                billing.db.execute("UPDATE monitors SET last_sha=?, next_run=?, last_change=?, note=NULL WHERE id=?",
                                   (sha, now + interval, now, ident))
                sent.append(ident)
            else:
                billing.db.execute("UPDATE monitors SET last_sha=?, next_run=?, note=NULL WHERE id=?", (sha, now + interval, ident))
        return sent

    async def loop():
        try:
            while True:
                await asyncio.sleep(15)
                await run_due()
        except asyncio.CancelledError:
            return

    def ensure_loop():
        current = task["loop"]
        if current is None or current.done():
            task["loop"] = asyncio.create_task(loop())

    async def stop(_app):
        current = task["loop"]
        if current and not current.done():
            current.cancel()

    app.on_cleanup.append(stop)

    async def create(request):
        body = await request.json()
        if not isinstance(body, dict) or not isinstance(body.get("url"), str):
            raise ValueError("url is required")
        interval = body.get("interval_seconds", 3600)
        if isinstance(interval, bool) or not isinstance(interval, int) or not 60 <= interval <= 7 * 86400:
            raise ValueError("interval_seconds must be from 60 to 604800")
        if body.get("webhook") in (None, {}):
            raise ValueError("webhook URL is required")
        try:
            webhook = parse_webhook(body.get("webhook"))
        except (ScrapeError, ValueError) as exc:
            raise ValueError(str(exc)) from exc
        if "changed" not in webhook["events"]:
            webhook["events"] = sorted(set(webhook["events"]) | {"changed"})
        ident = "mon_" + secrets.token_hex(8)
        now = time.time()
        billing.db.execute("INSERT INTO monitors VALUES (?,?,?,?,?,?,?,?,?,NULL)",
                           (ident, request["account"], body["url"], interval, json.dumps(webhook), None, now, now, None))
        ensure_loop()
        return web.json_response({"success": True, "id": ident, "url": body["url"], "interval_seconds": interval,
                                  "next_check": now, "tick_url": "/v1/monitor/tick"})

    async def listing(request):
        rows = billing.db.execute("SELECT id,url,interval_s,next_run,last_change,note FROM monitors WHERE account=? ORDER BY created",
                                  (request["account"],)).fetchall()
        return web.json_response({"success": True, "monitors": [
            {"id": r[0], "url": r[1], "interval_seconds": r[2], "next_check": r[3], "last_change": r[4], "note": r[5]} for r in rows]})

    async def delete(request):
        ident = request.match_info["id"]
        cur = billing.db.execute("DELETE FROM monitors WHERE id=? AND account=?", (ident, request["account"]))
        if not cur.rowcount:
            return web.json_response({"success": False, "error": "No such monitor", "code": "not_found"}, status=404)
        return web.json_response({"success": True, "id": ident, "status": "deleted"})

    async def tick(request):
        sent = await run_due()
        return web.json_response({"success": True, "changed": sent})

    app.router.add_post("/v1/monitor", create)
    app.router.add_post("/v2/monitor", create)
    app.router.add_get("/v1/monitor", listing)
    app.router.add_get("/v2/monitor", listing)
    app.router.add_post("/v1/monitor/tick", tick)
    app.router.add_post("/v2/monitor/tick", tick)
    app.router.add_delete("/v1/monitor/{id}", delete)
    app.router.add_delete("/v2/monitor/{id}", delete)
    return {}
