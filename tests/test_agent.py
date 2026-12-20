"""Autonomous agent jobs stay inside the credit cap and match the Firecrawl status shape."""
import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing


async def scrape(url, **options):
    assert options.get("render") == "never"
    return {"markdown": "Mission: public pages.", "title": "Example", "url": url, "status": 200, "rendered": False, "links": []}


async def search(query, limit, source="web"):
    return [{"url": "https://example.com/found", "title": source, "description": query}][:limit]


@pytest.fixture
async def api(tmp_path, monkeypatch):
    async def extract(text, spec):
        assert "Mission" in text
        return {"data": {"mission": "public pages"}, "cached": False}

    monkeypatch.setattr("rainbo_scrape.llm.extract_json", extract)
    billing = Billing(tmp_path / "b.db")
    account = billing.create_account("agent@example.com")
    key = billing.new_key(account)
    app = make_app(billing, scrape, search_provider=search)
    client = TestClient(TestServer(app))
    await client.start_server()
    yield key, client, billing, account
    await client.close()


async def _wait(client, key, ident):
    for _ in range(40):
        body = await (await client.get("/v2/agent/" + ident, headers={"Authorization": "Bearer " + key})).json()
        if body["status"] in {"completed", "failed"}:
            return body
        await asyncio.sleep(0.05)
    return body


async def test_agent_with_urls_extracts_inside_the_cap(api):
    key, client, billing, account = api
    started = await client.post("/v2/agent", json={
        "prompt": "What is the mission?",
        "urls": ["https://example.com"],
        "schema": {"type": "object", "properties": {"mission": {"type": "string"}}},
        "maxCredits": 10,
    }, headers={"Authorization": "Bearer " + key})
    job = await started.json()
    assert started.status == 200 and job["id"].startswith("ag_")
    done = await _wait(client, key, job["id"])
    assert done["status"] == "completed" and done["data"]["mission"] == "public pages"
    assert done["creditsUsed"] == 5  # 1 page + 4 extract
    assert billing.remaining(account) == 1000 - 5
    kinds = [step["type"] for step in done["steps"]]
    assert kinds == ["scrape", "extract"]


async def test_agent_searches_when_no_urls_are_given(api):
    key, client, billing, account = api
    started = await client.post("/v1/agent", json={"goal": "Find the mission", "maxCredits": 80},
                                headers={"Authorization": "Bearer " + key})
    job = await started.json()
    assert started.status == 200
    done = await _wait(client, key, job["id"].replace("/v2/", "/v1/") if False else job["id"])
    # Status route is registered for both versions.
    if done.get("error") == "No agent job with that id for this key.":
        done = await (await client.get("/v1/agent/" + job["id"], headers={"Authorization": "Bearer " + key})).json()
        for _ in range(40):
            if done["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.05)
            done = await (await client.get("/v1/agent/" + job["id"], headers={"Authorization": "Bearer " + key})).json()
    assert done["status"] == "completed", done
    assert done["steps"][0]["type"] == "search"
    assert done["creditsUsed"] == 2  # 1 for the search of 3 results, 1 for the page
    assert billing.remaining(account) == 1000 - 2


async def test_agent_stops_before_extract_when_the_cap_is_one_page(api):
    key, client, billing, account = api
    started = await client.post("/v2/agent", json={
        "prompt": "mission",
        "urls": ["https://example.com"],
        "schema": {"type": "object", "properties": {"mission": {"type": "string"}}},
        "maxCredits": 1,
    }, headers={"Authorization": "Bearer " + key})
    job = await started.json()
    done = await _wait(client, key, job["id"])
    assert done["status"] == "completed"
    assert done["creditsUsed"] == 1
    assert done["steps"][-1]["skipped"] == "credit_cap"
    assert billing.remaining(account) == 999
