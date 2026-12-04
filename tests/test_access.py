"""Keyless tier, agent signup, and the monthly free-credit switch."""
import time

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.access import monthly_credits, prepare
from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing
from rainbo_scrape.hosted import Hosted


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
