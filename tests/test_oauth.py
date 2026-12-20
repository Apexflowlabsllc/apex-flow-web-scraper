"""OAuth 2.1 discovery and PKCE sign-in, plus MCP tool annotations."""
import base64
import hashlib
from urllib.parse import parse_qs, urlparse

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing
from rainbo_scrape.hosted import Hosted
from rainbo_scrape.hosted_mcp import mcp


def _verifier():
    verifier = "a" * 48
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


@pytest.fixture
async def api(tmp_path, monkeypatch):
    monkeypatch.delenv("SCRAPER_GATEWAY_SECRET", raising=False)
    billing = Billing(tmp_path / "billing.db")
    hosted = Hosted(billing, "fixture", "fixture-webhook", "fixture-delivery", site="http://127.0.0.1")
    app = make_app(billing, scrape_fn=_scrape, hosted=hosted)
    async with TestClient(TestServer(app)) as client:
        yield client


async def _scrape(url, **kwargs):
    return {"url": url, "title": "Example", "markdown": "Hello", "text": "Hello", "rendered": False, "links": [], "receipt": {}}


async def test_oauth_sign_in_issues_a_bearer_key(api):
    client = api
    protected = await (await client.get("/.well-known/oauth-protected-resource")).json()
    assert protected["resource"].endswith("/v1/mcp")
    meta = await (await client.get("/.well-known/oauth-authorization-server")).json()
    assert "S256" in meta["code_challenge_methods_supported"]
    registered = await client.post("/oauth/register", json={"redirect_uris": ["http://127.0.0.1/callback"]})
    info = await registered.json()
    assert registered.status == 201
    verifier, challenge = _verifier()
    page = await client.get("/oauth/authorize", params={
        "response_type": "code", "client_id": info["client_id"], "redirect_uri": "http://127.0.0.1/callback",
        "code_challenge": challenge, "code_challenge_method": "S256", "state": "xyz",
    })
    text = (await page.text()).lower()
    assert page.status == 200 and "do not paste" in text
    approved = await client.post("/oauth/approve", data={
        "client_id": info["client_id"], "redirect_uri": "http://127.0.0.1/callback",
        "code_challenge": challenge, "state": "xyz", "email": "owner@example.com",
    }, allow_redirects=False)
    assert approved.status == 302
    query = parse_qs(urlparse(approved.headers["Location"]).query)
    assert query["state"] == ["xyz"]
    traded = await client.post("/oauth/token", data={
        "grant_type": "authorization_code", "code": query["code"][0], "client_id": info["client_id"],
        "redirect_uri": "http://127.0.0.1/callback", "code_verifier": verifier,
    })
    token = await traded.json()
    assert traded.status == 200 and token["access_token"].startswith("rs_live_") and token["token_type"] == "Bearer"
    used = await client.post("/v1/scrape", json={"url": "https://example.com", "render": "never"},
                             headers={"Authorization": "Bearer " + token["access_token"]})
    assert used.status == 200


async def test_every_mcp_tool_has_a_readonly_hint():
    tools = await mcp.list_tools()
    assert tools
    destructive = {"firecrawl_cancel_crawl", "firecrawl_monitor_delete"}
    writes = {
        "scrape_page", "scrape_batch", "check_changes", "map_site", "crawl_site", "web_search",
        "house_prices", "home_report", "rent_prices", "job_pay", "company_jobs", "mortgage_rates",
        "npr_news", "track_store", "firecrawl_scrape", "firecrawl_map", "firecrawl_search",
        "firecrawl_crawl", "firecrawl_batch_scrape", "scrape", "batch_scrape", "crawl", "map", "search",
        "extract", "agent", "parse", "firecrawl_extract", "firecrawl_agent", "firecrawl_parse",
        "firecrawl_monitor_create", "firecrawl_monitor_update", "firecrawl_monitor_run",
    } | destructive
    for tool in tools:
        assert tool.title
        assert tool.annotations is not None
        assert tool.annotations.readOnlyHint is (tool.name not in writes)
        assert tool.annotations.destructiveHint is (tool.name in destructive)
        assert isinstance(tool.annotations.openWorldHint, bool)
