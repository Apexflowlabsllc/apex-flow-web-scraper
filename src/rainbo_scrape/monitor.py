"""Scheduled change alerts for URLs the caller names.

A monitor stores the last content hash and a next check time. POST /v1/monitor/tick
(and the in-process loop started with the first monitor) reads due URLs and POSTs
the webhook when the page changed. The first successful read is the baseline and
does not alert. Crawls of a site still obey robots.txt; a monitor names one page.
"""
import asyncio
import hashlib
import json
import logging
import secrets
import time

from aiohttp import web

from .notify import deliver, parse_webhook
from .policy import ScrapeError, check_url

MAX_ACCOUNT_MONITORS = 10
MAX_DUE_PER_TICK = 20
PAUSED_NEXT_RUN = 253402300799  # The last second of year 9999 in UTC.


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS monitors (
        id TEXT PRIMARY KEY, account TEXT, url TEXT, interval_s INTEGER, webhook TEXT,
        last_sha TEXT, next_run REAL, created REAL, last_change REAL, note TEXT)""")
    db.execute("CREATE TABLE IF NOT EXISTS paused_monitors (id TEXT PRIMARY KEY)")
    db.execute("CREATE INDEX IF NOT EXISTS monitors_due ON monitors(next_run)")
    db.execute("CREATE INDEX IF NOT EXISTS monitors_account ON monitors(account)")
    db.execute("""CREATE TABLE IF NOT EXISTS monitor_checks (
        id TEXT PRIMARY KEY, monitor TEXT NOT NULL, account TEXT NOT NULL,
        checked REAL NOT NULL, status TEXT NOT NULL, changed INTEGER NOT NULL,
        content_sha TEXT, note TEXT)""")
    db.execute("CREATE INDEX IF NOT EXISTS monitor_check_history ON monitor_checks(account,monitor,checked)")


def install(app, billing, perform):
    prepare(billing.db)
    task = {"loop": None}
    run_lock = asyncio.Lock()

    def save_check(ident, account, checked, status, changed=False, sha=None, note=None):
        check = "chk_" + secrets.token_hex(8)
        billing.db.execute("INSERT INTO monitor_checks VALUES (?,?,?,?,?,?,?,?)",
                           (check, ident, account, checked, status, int(changed), sha, note))
        billing.db.execute("""DELETE FROM monitor_checks WHERE monitor=? AND account=? AND id NOT IN
                           (SELECT id FROM monitor_checks WHERE monitor=? AND account=? ORDER BY checked DESC,id DESC LIMIT 100)""",
                           (ident, account, ident, account))
        return {"id": check, "status": status, "changed": changed, "checkedAt": checked, "contentSha256": sha, "error": note}

    async def run_due(account=None, ident=None):
        async with run_lock:
            return await run_locked(account, ident)

    async def run_locked(owner, monitor):
        now = time.time()
        rows = billing.db.execute("""SELECT id,account,url,interval_s,webhook,last_sha FROM monitors
                                  WHERE (? IS NULL OR account=?) AND ((? IS NULL AND next_run<=?) OR id=?)
                                  AND id NOT IN (SELECT id FROM paused_monitors)
                                  ORDER BY next_run LIMIT ?""", (owner, owner, monitor, now, monitor, MAX_DUE_PER_TICK)).fetchall()
        sent = []
        checks = []
        for ident, account, url, interval, webhook_json, last in rows:
            webhook = json.loads(webhook_json) if webhook_json else None
            try:
                response = await perform(account, {"url": url, "render": "never", "outputs": ["markdown"],
                                                   "fallback": "none"}, named=True, complete_document=True)
                payload = json.loads(response.body)
            except (ScrapeError, ValueError) as exc:
                billing.db.execute("UPDATE monitors SET next_run=?, note=? WHERE id=?", (now + interval, str(exc)[:300], ident))
                checks.append(save_check(ident, account, now, "failed", note=str(exc)[:300]))
                continue
            if response.status != 200:
                note = (payload.get("error") or "scrape failed")[:300]
                billing.db.execute("UPDATE monitors SET next_run=?, note=? WHERE id=?",
                                   (now + interval, note, ident))
                checks.append(save_check(ident, account, now, "failed", note=note))
                continue
            text = (payload.get("result") or {}).get("markdown") or ""
            sha = hashlib.sha256(text.encode()).hexdigest()
            # Older checks stored a hash of only the first 20,000 characters.
            stored_sha = "full:" + sha
            comparable_sha = stored_sha
            if last and not last.startswith("full:"):
                comparable_sha = hashlib.sha256(text[:20000].encode()).hexdigest()
            changed = bool(last) and last != comparable_sha
            if changed:
                if webhook is not None:
                    await deliver(webhook, "changed", {"id": ident, "url": url, "previous_sha256": last.removeprefix("full:"),
                                                       "content_sha256": sha, "markdown": text[:4000]})
                billing.db.execute("UPDATE monitors SET last_sha=?, next_run=?, last_change=?, note=NULL WHERE id=?",
                                   (stored_sha, now + interval, now, ident))
                sent.append(ident)
            else:
                billing.db.execute("UPDATE monitors SET last_sha=?, next_run=?, note=NULL WHERE id=?",
                                   (stored_sha, now + interval, ident))
            checks.append(save_check(ident, account, now, "completed", changed, sha))
        return sent, checks

    async def loop():
        try:
            while True:
                await asyncio.sleep(15)
                try:
                    await run_due()
                except Exception as exc:
                    logging.error("scheduled monitor run failed: %s", type(exc).__name__)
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
            await asyncio.gather(current, return_exceptions=True)

    async def resume(_app):
        if billing.db.execute("SELECT 1 FROM monitors LIMIT 1").fetchone():
            ensure_loop()

    app.on_cleanup.append(stop)
    app.on_startup.append(resume)

    def period(value):
        if isinstance(value, bool) or not isinstance(value, int) or not 60 <= value <= 7 * 86400:
            raise ValueError("interval_seconds must be from 60 to 604800")
        return value

    async def create(request):
        body = await request.json()
        if not isinstance(body, dict) or not isinstance(body.get("url"), str):
            raise ValueError("url is required")
        interval = period(body.get("interval_seconds", 3600))
        url = check_url(body["url"])
        try:
            webhook = parse_webhook(body.get("webhook"))
        except (ScrapeError, ValueError) as exc:
            raise ValueError(str(exc)) from exc
        if webhook is not None and "changed" not in webhook["events"]:
            webhook["events"] = sorted(set(webhook["events"]) | {"changed"})
        ident = "mon_" + secrets.token_hex(8)
        now = time.time()
        account = request["account"]
        created = billing.db.execute("""INSERT INTO monitors (id,account,url,interval_s,webhook,next_run,created)
                                       SELECT ?,?,?,?,?,?,? WHERE (SELECT count(*) FROM monitors WHERE account=?) < ?""",
                                     (ident, account, url, interval, json.dumps(webhook), now, now, account, MAX_ACCOUNT_MONITORS))
        if not created.rowcount:
            return web.json_response({"success": False, "error": "Monitor limit reached. Remove a monitor to add another.",
                                      "code": "monitor_limit"}, status=409)
        ensure_loop()
        return web.json_response({"success": True, "id": ident, "url": url, "interval_seconds": interval,
                                  "next_check": now, "tick_url": "/v1/monitor/tick"})

    async def listing(request):
        rows = billing.db.execute("""SELECT id,url,interval_s,next_run,last_change,note,
                                  id IN (SELECT id FROM paused_monitors),last_sha IS NOT NULL
                                  FROM monitors WHERE account=? ORDER BY created""", (request["account"],)).fetchall()
        return web.json_response({"success": True, "monitors": [monitor_data(row) for row in rows]})

    async def delete(request):
        ident = request.match_info["id"]
        async with run_lock:
            cur = billing.db.execute("DELETE FROM monitors WHERE id=? AND account=?", (ident, request["account"]))
            if cur.rowcount:
                billing.db.execute("DELETE FROM paused_monitors WHERE id=?", (ident,))
                billing.db.execute("DELETE FROM monitor_checks WHERE monitor=? AND account=?", (ident, request["account"]))
        if not cur.rowcount:
            return web.json_response({"success": False, "error": "No such monitor", "code": "not_found"}, status=404)
        return web.json_response({"success": True, "id": ident, "status": "deleted"})

    async def tick(request):
        sent, _ = await run_due(request["account"])
        return web.json_response({"success": True, "changed": sent})

    def owned(request):
        return billing.db.execute("""SELECT id,url,interval_s,next_run,last_change,note,
                                  id IN (SELECT id FROM paused_monitors),last_sha IS NOT NULL
                                  FROM monitors WHERE id=? AND account=?""",
                                  (request.match_info["id"], request["account"])).fetchone()

    def monitor_data(row):
        keys = ("id", "url", "interval_seconds", "next_check", "last_change", "note", "paused", "has_baseline")
        return dict(zip(keys, (*row[:6], bool(row[6]), bool(row[7]))))

    def missing():
        return web.json_response({"success": False, "error": "No such monitor or check", "code": "not_found"}, status=404)

    async def get_monitor(request):
        row = owned(request)
        return web.json_response({"success": True, "data": monitor_data(row)}) if row else missing()

    async def update(request):
        body = await request.json()
        if not isinstance(body, dict) or not body or set(body) - {"interval_seconds", "paused"}:
            raise ValueError("Supply interval_seconds or paused to update the monitor")
        interval = period(body["interval_seconds"]) if "interval_seconds" in body else None
        if "paused" in body and not isinstance(body["paused"], bool):
            raise ValueError("paused must be true or false")
        async with run_lock:
            row = owned(request)
            if row is None:
                return missing()
            ident, _, current_interval, next_run, _, _, was_paused, _ = row
            paused = body.get("paused", bool(was_paused))
            interval = interval if interval is not None else current_interval
            billing.db.execute("BEGIN IMMEDIATE")
            try:
                if paused:
                    billing.db.execute("INSERT OR IGNORE INTO paused_monitors VALUES (?)", (ident,))
                    next_run = PAUSED_NEXT_RUN
                elif was_paused:
                    billing.db.execute("DELETE FROM paused_monitors WHERE id=?", (ident,))
                    next_run = time.time()
                elif interval != current_interval:
                    next_run = time.time() + interval
                billing.db.execute("UPDATE monitors SET interval_s=?, next_run=? WHERE id=? AND account=?",
                                   (interval, next_run, ident, request["account"]))
                billing.db.execute("COMMIT")
            except BaseException:
                billing.db.execute("ROLLBACK")
                raise
            return web.json_response({"success": True, "id": ident, "paused": paused, "data": monitor_data(owned(request))})

    async def run_once(request):
        _, checks = await run_due(request["account"], request.match_info["id"])
        return web.json_response({"success": True, "data": checks[0]}) if checks else missing()

    async def history(request):
        if not owned(request):
            return missing()
        check = request.match_info.get("check")
        rows = billing.db.execute("""SELECT id,status,changed,checked,content_sha,note FROM monitor_checks
                                  WHERE monitor=? AND account=? AND (? IS NULL OR id=?) ORDER BY checked DESC,id DESC LIMIT 100""",
                                  (request.match_info["id"], request["account"], check, check)).fetchall()
        keys = ("id", "status", "changed", "checkedAt", "contentSha256", "error")
        data = [dict(zip(keys, (*row[:2], bool(row[2]), *row[3:]))) for row in rows]
        if check:
            return web.json_response({"success": True, "data": data[0]}) if data else missing()
        return web.json_response({"success": True, "data": data})

    app.router.add_post("/v1/monitor", create)
    app.router.add_post("/v2/monitor", create)
    app.router.add_get("/v1/monitor", listing)
    app.router.add_get("/v2/monitor", listing)
    app.router.add_post("/v1/monitor/tick", tick)
    app.router.add_post("/v2/monitor/tick", tick)
    app.router.add_delete("/v1/monitor/{id}", delete)
    app.router.add_delete("/v2/monitor/{id}", delete)
    app.router.add_get("/v2/monitor/{id}", get_monitor)
    app.router.add_patch("/v1/monitor/{id}", update)
    app.router.add_patch("/v2/monitor/{id}", update)
    app.router.add_post("/v2/monitor/{id}/run", run_once)
    app.router.add_get("/v2/monitor/{id}/checks", history)
    app.router.add_get("/v2/monitor/{id}/checks/{check}", history)

    def operation(handler):
        async def invoke(account, body):
            from .firecrawl_api import _OpRequest
            request = _OpRequest(app, account, {key: value for key, value in body.items() if key not in {"id", "check"}})
            request.match_info = {key: body[key] for key in ("id", "check") if key in body}
            return await handler(request)
        return invoke

    return {"/monitor/list": operation(listing), "/monitor/get": operation(get_monitor), "/monitor/run": operation(run_once),
            "/monitor/checks": operation(history), "/monitor/check": operation(history), "/monitor/create": operation(create),
            "/monitor/update": operation(update), "/monitor/delete": operation(delete)}
