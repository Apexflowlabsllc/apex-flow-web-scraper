"""Anonymous tier, agent signup, and the optional monthly free-credit reset.

Every limit is an environment variable so the owner can set it without a code change.
Published plan prices are not edited here.

APEX_KEYLESS=1 (default) allows scrape, map, and web search with no key.
APEX_KEYLESS_DAILY_PAGES=50 and APEX_KEYLESS_RPM=10 bound that tier. Render is off.
APEX_FREE_MONTHLY_CREDITS=0 (default) leaves the 1,500-credit monthly free plan one-time.
A positive value resets a free account's usage every 30 days to that many credits.
APEX_AUTH_MODE=inline (default) returns a verification code in the signup JSON so an
agent can finish without a browser. Set it to webhook and APEX_SIGNUP_WEBHOOK to send
the code elsewhere instead of returning it.
APEX_SIGNUP_PER_IP_DAY=3 and APEX_SIGNUP_PER_EMAIL=1 bound signup.
"""
import hashlib
import json
import os
import re
import secrets
import time
import urllib.request

from aiohttp import web

from .billing import _hash

DAY = 86400
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}$")
KEYLESS_HTTP = {
    "/v1/scrape", "/v2/scrape", "/v1/map", "/v2/map", "/v1/search", "/v2/search", "/v1/websearch", "/v1/mcp",
}
KEYLESS_TOOLS = {"scrape_page", "map_site", "web_search"}


def _int(name, default):
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


def keyless_enabled():
    return os.environ.get("APEX_KEYLESS", "1") != "0"


def daily_pages():
    return max(0, _int("APEX_KEYLESS_DAILY_PAGES", 50))


def keyless_rpm():
    return max(1, _int("APEX_KEYLESS_RPM", 10))


def monthly_credits():
    return max(0, _int("APEX_FREE_MONTHLY_CREDITS", 0))


def auth_mode():
    return os.environ.get("APEX_AUTH_MODE", "inline")


def is_anonymous(account):
    return str(account).startswith("anon-")


def client_ip(request):
    forwarded = request.headers.get("X-Forwarded-For", "")
    ip = forwarded.split(",")[0].strip() if forwarded else ""
    return ip or request.remote or "local"


def _ip_hash(ip):
    return hashlib.sha256(ip.encode()).hexdigest()[:24]


def anonymous_account(billing, request):
    ident = "anon-" + _ip_hash(client_ip(request))
    row = billing.db.execute("SELECT id FROM accounts WHERE id=?", (ident,)).fetchone()
    if row is None:
        billing.db.execute(
            "INSERT INTO accounts (id, email, plan, period_start, used, credit_cap) VALUES (?,?,?,?,0,?)",
            (ident, "", "free", time.time(), daily_pages()),
        )
    return ident


def prepare(billing, account):
    """Apply the daily anonymous reset and, when configured, the monthly free reset."""
    if is_anonymous(account):
        start = billing.db.execute("SELECT period_start FROM accounts WHERE id=?", (account,)).fetchone()[0]
        if time.strftime("%Y-%m-%d", time.gmtime(start)) != time.strftime("%Y-%m-%d", time.gmtime()):
            billing.db.execute(
                "UPDATE accounts SET used=0, period_start=?, credit_cap=? WHERE id=?",
                (time.time(), daily_pages(), account),
            )
        return
    amount = monthly_credits()
    if amount <= 0:
        return
    row = billing.db.execute("SELECT plan, period_start FROM accounts WHERE id=?", (account,)).fetchone()
    if row and row[0] == "free" and time.time() - row[1] >= 30 * DAY:
        billing.db.execute(
            "UPDATE accounts SET used=0, period_start=?, credit_cap=? WHERE id=?",
            (time.time(), amount, account),
        )


def upgrade(site):
    return {"upgrade_url": site.rstrip("/") + "/trial.html", "tier": "anonymous"}


def reject_anonymous_body(body):
    if not isinstance(body, dict):
        return None
    if body.get("render") not in (None, "never") or body.get("screenshot") or body.get("actions") or body.get("extract"):
        return "The anonymous tier reads plain pages only. Render, screenshots, actions, and extraction need a key."
    return None


def _signup_table(db):
    db.execute("""CREATE TABLE IF NOT EXISTS signups (
        email TEXT PRIMARY KEY, token_hash TEXT, ip_hash TEXT, created REAL, consumed INTEGER DEFAULT 0)""")


def install(hosted, app):
    billing = hosted.billing

    async def signup(request):
        hosted.limit(request, "signup", 30)
        body = await request.json()
        email = (body.get("email") if isinstance(body, dict) else "") or ""
        email = email.strip().lower()
        if not EMAIL.match(email):
            return web.json_response({"error": "email must be a single address", "code": "invalid_request"}, status=400)
        ip_hash = _ip_hash(client_ip(request))
        _signup_table(billing.db)
        since = time.time() - DAY
        per_ip = _int("APEX_SIGNUP_PER_IP_DAY", 3)
        made = billing.db.execute("SELECT COUNT(*) FROM signups WHERE ip_hash=? AND created>?", (ip_hash, since)).fetchone()[0]
        if made >= per_ip:
            return web.json_response({"error": "Too many signups from this network today.", "code": "rate_limited", "retryable": True}, status=429)
        if billing.db.execute("SELECT 1 FROM orders WHERE email=?", (email,)).fetchone():
            return web.json_response({"error": "That email already has an account.", "code": "already_registered"}, status=409)
        token = secrets.token_urlsafe(24)
        billing.db.execute("INSERT OR REPLACE INTO signups VALUES (?,?,?,?,0)", (email, _hash(token), ip_hash, time.time()))
        payload = {"success": True, "email": email, "verify_url": hosted.site + "/v1/auth/verify"}
        if auth_mode() == "webhook":
            hook = os.environ.get("APEX_SIGNUP_WEBHOOK", "")
            if not hook:
                return web.json_response({"error": "Signup email delivery is not configured.", "code": "not_configured"}, status=503)
            data = json.dumps({"email": email, "token": token, "verify_url": payload["verify_url"]}).encode()
            urllib.request.urlopen(urllib.request.Request(hook, data=data, headers={"Content-Type": "application/json"}), timeout=10)
            payload["delivery"] = "webhook"
        else:
            payload["verification_code"] = token
            payload["delivery"] = "inline"
        return web.json_response(payload)

    async def verify(request):
        hosted.limit(request, "signup-verify", 30)
        body = await request.json()
        token = body.get("token") or body.get("verification_code") if isinstance(body, dict) else None
        if not isinstance(token, str) or len(token) < 20:
            return web.json_response({"error": "verification_code is required", "code": "invalid_request"}, status=400)
        _signup_table(billing.db)
        row = billing.db.execute("SELECT email, consumed FROM signups WHERE token_hash=?", (_hash(token),)).fetchone()
        if not row or row[1]:
            return web.json_response({"error": "That code is unknown or already used.", "code": "invalid_code"}, status=400)
        email = row[0]
        account = billing.create_account(email, "free")
        key = billing.new_key(account, "agent-signup")
        now = time.time()
        hosted.db.execute(
            "INSERT INTO orders(session,account,nonce,plan,status,created,period_end,email,free_ip) VALUES(?,?,?,?,'active',?,?,?,?)",
            ("signup-" + account, account, secrets.token_hex(8), "free", now, now + 30 * DAY, email, "signup:" + _ip_hash(email)),
        )
        billing.db.execute("UPDATE signups SET consumed=1 WHERE email=?", (email,))
        return web.json_response({
            "success": True, "key": key, "plan": "free",
            "credits_left": billing.remaining(account),
            "api_base": hosted.site + "/v1",
            "note": "Store this key. It is shown once. The published free trial is 1,000 credits once unless the operator has set a monthly refresh.",
        })

    app.router.add_post("/v1/auth/signup", signup)
    app.router.add_post("/v1/auth/verify", verify)
