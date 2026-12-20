"""Keyless tier, agent signup, and the monthly free-credit switch."""
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.access import monthly_credits, prepare
from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing
from rainbo_scrape.hosted import Hosted
from rainbo_scrape.hosted_search import search_credits
from test_advantages import account


@pytest.fixture
async def api(tmp_path, monkeypatch):
    monkeypatch.delenv("SCRAPER_GATEWAY_SECRET", raising=False)
    monkeypatch.setenv("APEX_KEYLESS_DAILY_PAGES", "2")
    monkeypatch.setenv("APEX_KEYLESS", "1")
    monkeypatch.setenv("APEX_AUTH_MODE", "inline")
    billing = Billing(tmp_path / "billing.db")
    hosted = Hosted(billing, "fixture", "fixture-webhook", "fixture-delivery")

    async def scrape(url, **kwargs):
        assert kwargs.get("render") == "never" or kwargs.get("robots") == "requested"
        return {"url": url, "title": "Example", "markdown": "Hello from the public page", "text": "Hello",
                "rendered": False, "links": [], "receipt": {"final_url": url}}

    app = make_app(billing, scrape_fn=scrape, hosted=hosted)
    async with TestClient(TestServer(app)) as client:
        yield client, billing


async def test_scrape_and_mcp_work_without_a_key(api):
    client, _billing = api
    page = await client.post("/v1/scrape", json={"url": "https://example.com"})
    body = await page.json()
    assert page.status == 200, body
    assert "Hello" in body["result"]["markdown"]
    assert body["upgrade_url"].endswith("/trial.html")
    assert body["tier"] == "anonymous"
    rendered = await client.post("/v1/scrape", json={"url": "https://example.com", "render": "always"})
    assert rendered.status == 402
    mcp = await client.post("/v1/mcp", json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "scrape_page", "arguments": {"url": "https://example.com", "render": "never"}},
    })
    called = await mcp.json()
    assert mcp.status == 200 and not called["result"].get("isError")
    blocked = await client.post("/v1/mcp", json={
        "jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "crawl_site", "arguments": {"url": "https://example.com"}},
    })
    refused = await blocked.json()
    assert refused["result"]["isError"] is True
    third = await client.post("/v1/scrape", json={"url": "https://example.com/again"})
    assert third.status == 402


async def test_keyless_firecrawl_scrape_reads_without_rendering(api):
    client, _billing = api
    page = await client.post("/v2/scrape", json={"url": "https://example.com", "formats": ["markdown"]})
    body = await page.json()
    assert page.status == 200, body
    assert body["success"] is True and "Hello" in body["data"]["markdown"]
    rendered = await client.post("/v2/scrape", json={"url": "https://example.com", "formats": ["screenshot"]})
    assert rendered.status == 402


async def test_agent_signup_returns_a_working_key(api):
    client, billing = api
    started = await client.post("/v1/auth/signup", json={"email": "agent@example.com"})
    signup = await started.json()
    assert started.status == 200, signup
    code = signup["verification_code"]
    verified = await client.post("/v1/auth/verify", json={"verification_code": code})
    key = await verified.json()
    assert verified.status == 200 and key["key"].startswith("rs_live_")
    used = await client.post("/v1/scrape", json={"url": "https://example.com"}, headers={"Authorization": "Bearer " + key["key"]})
    assert used.status == 200
    again = await client.post("/v1/auth/verify", json={"verification_code": code})
    assert again.status == 400
    assert billing.remaining(billing.account_for(key["key"])) <= 1000


def test_search_price_follows_the_limit_and_the_sources():
    assert search_credits(2) == 1
    assert search_credits(10) == 1
    assert search_credits(11) == 2
    assert search_credits(2, 3) == 3


async def test_keyless_search_reserves_one_credit_and_type_reaches_the_live_index(tmp_path, monkeypatch):
    monkeypatch.delenv("SCRAPER_GATEWAY_SECRET", raising=False)
    monkeypatch.setenv("APEX_KEYLESS_DAILY_PAGES", "49")
    billing = Billing(tmp_path / "billing.db")
    hosted = Hosted(billing, "fixture", "fixture-webhook", "fixture-delivery")

    async def scrape(url, **kwargs):
        return {"url": url, "title": "Page", "markdown": "# " + url, "text": url, "rendered": False, "links": [],
                "receipt": {"final_url": url}}

    async def provider(query, limit, source="web"):
        return [{"url": f"https://example.com/{source}/{i}", "title": source, "description": query} for i in range(limit)]

    app = make_app(billing, scrape_fn=scrape, hosted=hosted, search_provider=provider)
    async with TestClient(TestServer(app)) as client:
        page = await client.post("/v2/search", json={"query": "web scraping api", "limit": 2, "sources": ["web"]})
        body = await page.json()
        assert page.status == 200, body
        assert body["success"] is True and len(body["data"]["web"]) == 2
        used = billing.db.execute("SELECT used FROM accounts WHERE id LIKE 'anon-%'").fetchone()[0]
        assert used == 1
        news = await client.post("/v2/search", json={"query": "web scraping api", "limit": 2, "sources": ["news"]})
        assert news.status == 200 and (await news.json())["data"]["news"][0]["url"].split("/")[3] == "news"
        _acct, headers = account(hosted, "starter", "cs_live_search")
        saved = await (await client.post("/v1/search", json={"query": "documentation", "limit": 5}, headers=headers)).json()
        assert "not a web search engine" in saved["scope"]
        live = await (await client.post("/v1/search", json={"query": "widgets", "type": "web", "limit": 2}, headers=headers)).json()
        assert live["success"] is True and live["data"][0]["url"].endswith("/web/0")
        flagged = await (await client.post("/v1/search", json={"query": "widgets", "web": True, "limit": 2}, headers=headers)).json()
        assert flagged["success"] is True and flagged["data"][0]["description"] == "widgets"
        images = await (await client.post("/v1/search", json={"query": "widgets", "type": "images", "limit": 2}, headers=headers)).json()
        assert images["data"]["images"][0]["url"].split("/")[3] == "images"
        rich = await client.post("/v2/search", json={"query": "web scraping api", "limit": 2, "sources": ["web"],
                                                     "scrapeOptions": {"formats": ["markdown"]}})
        rich_body = await rich.json()
        assert rich.status == 200 and rich_body["data"]["web"][0]["markdown"].startswith("# ")
        # Two result-only searches (1 each) plus one search and two plain page reads.
        assert billing.db.execute("SELECT used FROM accounts WHERE id LIKE 'anon-%'").fetchone()[0] == 5


def test_monthly_refresh_stays_off_until_configured(tmp_path, monkeypatch):
    monkeypatch.setenv("APEX_FREE_MONTHLY_CREDITS", "0")
    billing = Billing(tmp_path / "billing.db")
    account = billing.create_account("person@example.com", "free")
    billing.charge(account, "page", 10)
    billing.db.execute("UPDATE accounts SET period_start=? WHERE id=?", (time.time() - 40 * 86400, account))
    prepare(billing, account)
    assert billing.remaining(account) == 990
    monkeypatch.setenv("APEX_FREE_MONTHLY_CREDITS", "100")
    assert monthly_credits() == 100
    prepare(billing, account)
    assert billing.remaining(account) == 100
