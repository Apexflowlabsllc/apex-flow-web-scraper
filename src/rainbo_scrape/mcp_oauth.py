"""OAuth 2.1 for the remote MCP server: discovery, dynamic registration, PKCE, browser approval.

The browser page asks for an email and mints an API key. The client never asks the user to paste a key.
Redirect URIs must be https, or http on localhost / 127.0.0.1.
"""
import base64
import hashlib
import json
import secrets
import time
from urllib.parse import urlencode

from aiohttp import web

from .access import EMAIL


def _challenge(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def _local(uri):
    return uri.startswith("https://") or uri.startswith("http://127.0.0.1") or uri.startswith("http://localhost")


def install(hosted, app):
    db = hosted.db
    db.execute("""CREATE TABLE IF NOT EXISTS oauth_clients (
        client_id TEXT PRIMARY KEY, redirect_uris TEXT, created REAL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS oauth_codes (
        code TEXT PRIMARY KEY, client_id TEXT, redirect_uri TEXT, challenge TEXT,
        account TEXT, expires REAL, used INTEGER DEFAULT 0)""")

    def metadata():
        return {
            "issuer": hosted.site,
            "authorization_endpoint": hosted.site + "/oauth/authorize",
            "token_endpoint": hosted.site + "/oauth/token",
            "registration_endpoint": hosted.site + "/oauth/register",
            "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code"],
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": ["none"],
        }

    async def protected(_request):
        return web.json_response({
            "resource": hosted.site + "/v1/mcp",
            "authorization_servers": [hosted.site],
            "bearer_methods_supported": ["header"],
            "scopes_supported": ["scrape"],
        })

    async def authorization_server(_request):
        return web.json_response(metadata())

    async def register(request):
        body = await request.json()
        uris = body.get("redirect_uris") if isinstance(body, dict) else None
        if not isinstance(uris, list) or not uris or any(not isinstance(item, str) or not _local(item) for item in uris):
            return web.json_response({"error": "invalid_redirect_uri"}, status=400)
        client_id = "apex_" + secrets.token_hex(12)
        db.execute("INSERT INTO oauth_clients VALUES (?,?,?)", (client_id, json.dumps(uris), time.time()))
        return web.json_response({"client_id": client_id, "redirect_uris": uris, "token_endpoint_auth_method": "none",
                                  **{key: metadata()[key] for key in ("authorization_endpoint", "token_endpoint")}}, status=201)

    def _client(client_id):
        row = db.execute("SELECT redirect_uris FROM oauth_clients WHERE client_id=?", (client_id,)).fetchone()
        return json.loads(row[0]) if row else None

    async def authorize(request):
        client_id = request.query.get("client_id", "")
        redirect_uri = request.query.get("redirect_uri", "")
        challenge = request.query.get("code_challenge", "")
        method = request.query.get("code_challenge_method", "")
        state = request.query.get("state", "")
        uris = _client(client_id)
        if uris is None or redirect_uri not in uris or method != "S256" or len(challenge) < 20:
            return web.json_response({"error": "invalid_request"}, status=400)
        page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Sign in · Apex Flow Web Scraper</title></head>
<body><h1>Connect this agent</h1>
<p>Enter your email. We will create a free key for this connection. You do not paste the key into the agent.</p>
<form method="post" action="/oauth/approve">
<input type="hidden" name="client_id" value="{client_id}">
<input type="hidden" name="redirect_uri" value="{redirect_uri}">
<input type="hidden" name="code_challenge" value="{challenge}">
<input type="hidden" name="state" value="{state}">
<label>Email <input name="email" type="email" required></label>
<button type="submit">Approve</button>
</form></body></html>"""
        return web.Response(text=page, content_type="text/html")

    async def approve(request):
        form = await request.post()
        client_id = form.get("client_id", "")
        redirect_uri = form.get("redirect_uri", "")
        challenge = form.get("code_challenge", "")
        state = form.get("state", "")
        email = (form.get("email") or "").strip().lower()
        uris = _client(client_id)
        if uris is None or redirect_uri not in uris or not EMAIL.match(email):
            return web.json_response({"error": "invalid_request"}, status=400)
        row = db.execute("SELECT account FROM orders WHERE email=?", (email,)).fetchone()
        if row:
            account = row[0]
        else:
            account = hosted.billing.create_account(email, "free")
            now = time.time()
            db.execute(
                "INSERT INTO orders(session,account,nonce,plan,status,created,period_end,email,free_ip) VALUES(?,?,?,?,'active',?,?,?,?)",
                ("oauth-" + account, account, secrets.token_hex(8), "free", now, now + 30 * 86400, email, "oauth:" + email),
            )
        code = secrets.token_urlsafe(24)
        db.execute("INSERT INTO oauth_codes VALUES (?,?,?,?,?,?,0)",
                   (code, client_id, redirect_uri, challenge, account, time.time() + 300))
        query = urlencode({"code": code, "state": state})
        raise web.HTTPFound(redirect_uri + ("&" if "?" in redirect_uri else "?") + query)

    async def token(request):
        raw = await request.json() if request.content_type == "application/json" else await request.post()
        body = {key: raw.get(key) for key in ("grant_type", "code", "client_id", "redirect_uri", "code_verifier")}
        if body.get("grant_type") != "authorization_code":
            return web.json_response({"error": "unsupported_grant_type"}, status=400)
        row = db.execute("SELECT client_id, redirect_uri, challenge, account, expires, used FROM oauth_codes WHERE code=?",
                         (body.get("code"),)).fetchone()
        if not row or row[5] or row[4] < time.time():
            return web.json_response({"error": "invalid_grant"}, status=400)
        if row[0] != body.get("client_id") or row[1] != body.get("redirect_uri"):
            return web.json_response({"error": "invalid_grant"}, status=400)
        verifier = body.get("code_verifier")
        if not isinstance(verifier, str) or _challenge(verifier) != row[2]:
            return web.json_response({"error": "invalid_grant"}, status=400)
        db.execute("UPDATE oauth_codes SET used=1 WHERE code=?", (body.get("code"),))
        key = hosted.billing.new_key(row[3], "oauth")
        return web.json_response({"access_token": key, "token_type": "Bearer", "expires_in": 30 * 86400, "scope": "scrape"})

    app.router.add_get("/.well-known/oauth-protected-resource", protected)
    app.router.add_get("/.well-known/oauth-authorization-server", authorization_server)
    app.router.add_post("/oauth/register", register)
    app.router.add_get("/oauth/authorize", authorize)
    app.router.add_post("/oauth/approve", approve)
    app.router.add_post("/oauth/token", token)
