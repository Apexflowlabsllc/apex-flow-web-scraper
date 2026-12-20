"""P1: web search with scrape, proposed extraction price, actions, webhooks, monitors, integrations."""
import importlib.util
import json
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.api import credits_for, make_app
from rainbo_scrape.billing import Billing, COSTS
from rainbo_scrape.browser import validate_actions
from rainbo_scrape.firecrawl_api import Unsupported, translate_scrape
from rainbo_scrape.hosted import Hosted
from rainbo_scrape.llm import extract_json
from rainbo_scrape.policy import ScrapeError
from rainbo_scrape.product_facts import EXTRACT_CREDITS_PROPOSED
from test_advantages import account

ROOT = Path(__file__).resolve().parents[1]


def auth(key):
    return {"Authorization": "Bearer " + key}


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_websearch_can_scrape_results_and_v2_uses_brave_when_configured(tmp_path, monkeypatch):
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "test")
    billing = Billing(tmp_path / "b.db")
    hosted = Hosted(billing, "fixture", "fixture-webhook", "fixture-delivery")

    async def scrape(url, **options):
        return {"url": url, "markdown": "# " + url, "text": url, "rendered": False, "links": []}

    async def brave(query, count):
        return [{"url": "https://example.com/a", "title": "A", "snippet": query}][:count]

    monkeypatch.setattr("rainbo_scrape.hosted_search.brave", brave)
    acct, headers = account(hosted, "starter", "cs_p1_search")
    app = make_app(billing, scrape, hosted=hosted)
    async with TestClient(TestServer(app)) as client:
        response = await client.post("/v2/search", json={"query": "widgets", "limit": 1, "origin": "python-sdk@test",
                                                         "scrapeOptions": {"formats": ["markdown"]}}, headers=headers)
        found = await response.json()
        assert response.status == 200 and found["success"] and found["data"]["web"][0]["markdown"].startswith("# https://example.com/a")
        web = await (await client.post("/v1/websearch", json={"query": "widgets", "limit": 1, "scrape": True}, headers=headers)).json()
        assert web["results"][0]["markdown"].startswith("# ") and web["credits_used"] == 2
        assert billing.remaining(acct) == 100000 - 4  # two 1-credit searches plus two plain page reads


def test_extraction_price_is_a_proposal_and_the_plan_table_stays():
    assert COSTS["extract"] == 150
    assert EXTRACT_CREDITS_PROPOSED <= 4
    assert credits_for({"extract": {"schema": {}}}, rendered=False) == 1 + EXTRACT_CREDITS_PROPOSED
    assert credits_for({"extract": {"schema": {}}}, rendered=False, extract_cached=True) == 1


def test_actions_cover_click_scroll_wait_type_and_screenshot():
    apex, formats, warnings, timeout = translate_scrape({
        "url": "https://example.com",
        "actions": [
            {"type": "wait", "milliseconds": 10},
            {"type": "click", "selector": "button.next"},
            {"type": "type", "selector": "input", "text": "hi"},
            {"type": "scroll"},
            {"type": "screenshot"},
        ],
    }, hosted=False)
    assert [step["type"] for step in apex["actions"]] == ["wait", "click", "type", "scroll", "screenshot"]
    assert apex["render"] == "always" and "screenshot" in formats
    with pytest.raises(Unsupported):
        translate_scrape({"url": "https://example.com", "actions": [{"type": "executeJavascript", "script": "1"}]}, hosted=False)
    with pytest.raises(ValueError):
        validate_actions([{"type": "click", "selector": "javascript:alert(1)"}])


async def test_extract_cache_and_loud_schema_errors(monkeypatch):
    replies = ['{"name": "Widget"}', "not-json", "still bad"]

    async def chat(request):
        from aiohttp import web
        return web.json_response({"choices": [{"message": {"content": replies.pop(0)}}]})

    from aiohttp import web
    application = web.Application()
    application.router.add_post("/chat", chat)
    runner = web.AppRunner(application)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    monkeypatch.setenv("DEEPSEEK_API_KEY", "k")
    monkeypatch.setenv("RAINBO_LLM_BASE_URL", f"http://127.0.0.1:{port}/chat")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    schema = {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}
    try:
        first = await extract_json("Name Widget", {"schema": schema})
        second = await extract_json("Name Widget", {"schema": schema})
        assert first["data"] == {"name": "Widget"} and second["cached"] is True and replies == ["not-json", "still bad"]
        with pytest.raises(ScrapeError) as error:
            await extract_json("no name here", {"schema": schema})
        assert error.value.code == "extract_invalid" and "schema" in str(error.value).lower()
    finally:
        await runner.cleanup()


async def test_multi_page_extract_reports_the_failed_page(tmp_path):
    billing = Billing(tmp_path / "b.db")
    key = billing.new_key(billing.create_account("e@example.com", "starter"))

    async def scrape(url, **options):
        if "bad" in url:
            raise ScrapeError("extract_invalid", "name was not on the page")
        return {"url": url, "markdown": "# A", "text": "A", "rendered": False,
                "extracted": {"data": {"name": "A"}, "valid": True}}

    async with TestClient(TestServer(make_app(billing, scrape))) as client:
        response = await client.post("/v1/extract", json={"urls": ["https://example.com/ok", "https://example.com/bad"],
                                                          "schema": {"type": "object"}}, headers=auth(key))
        body = await response.json()
        assert response.status == 422 and body["success"] is False and "bad" in body["error"]
        assert body["failures"][0]["code"] == "extract_invalid" and body["data"][0]["json"] == {"name": "A"}
        good = await (await client.post("/v2/extract", json={"urls": ["https://example.com/ok"], "schema": {"type": "object"}}, headers=auth(key))).json()
        assert good["success"] and good["data"][0]["json"]["name"] == "A"


async def test_crawl_webhook_and_monitor_alert(tmp_path, monkeypatch):
    sent = []

    async def deliver(webhook, event, payload):
        sent.append((event, payload["url"], webhook["url"]))
        return True

    monkeypatch.setattr("rainbo_scrape.notify.deliver", deliver)
    monkeypatch.setattr("rainbo_scrape.monitor.deliver", deliver)
    billing = Billing(tmp_path / "b.db")
    pages = {"https://example.com/watched": "# one"}

    async def scrape(url, **options):
        return {"url": url, "markdown": pages.get(url, "# page"), "text": pages.get(url, "page"), "rendered": False, "links": []}

    key = billing.new_key(billing.create_account("m@example.com", "starter"))
    async with TestClient(TestServer(make_app(billing, scrape))) as client:
        started = await (await client.post("/v2/crawl", json={"url": "https://example.com", "limit": 1, "origin": "python-sdk@test", "sitemap": "skip",
                                                              "webhook": {"url": "https://example.com/hook", "events": ["started", "completed"]}},
                                           headers=auth(key))).json()
        for _ in range(40):
            if any(event == "completed" for event, _, _ in sent):
                break
            await __import__("asyncio").sleep(0.05)
        assert any(event == "started" for event, _, _ in sent)
        assert any(event == "completed" for event, _, _ in sent)
        created = await (await client.post("/v1/monitor", json={"url": "https://example.com/watched", "interval_seconds": 60,
                                                               "webhook": "https://example.com/alerts"}, headers=auth(key))).json()
        assert created["success"] and created["id"].startswith("mon_")
        first = await (await client.post("/v1/monitor/tick", headers=auth(key))).json()
        assert first["changed"] == []
        pages["https://example.com/watched"] = "# two"
        billing.db.execute("UPDATE monitors SET next_run=0")
        second = await (await client.post("/v1/monitor/tick", headers=auth(key))).json()
        assert second["changed"] == [created["id"]]
        assert any(event == "changed" and url.endswith("/watched") for event, url, _ in sent)


async def test_monitor_dashboard_baseline_pause_resume_and_account_scope(tmp_path):
    billing = Billing(tmp_path / "b.db")
    first_account = billing.create_account("first@example.com", "starter")
    second_account = billing.create_account("second@example.com", "starter")
    first = auth(billing.new_key(first_account))
    second = auth(billing.new_key(second_account))
    markdown = "A" * 290_000 + "first"

    async def scrape(url, **options):
        return {"url": url, "markdown": markdown, "text": markdown, "rendered": False}

    async with TestClient(TestServer(make_app(billing, scrape))) as client:
        body = {"url": "https://example.com/page", "interval_seconds": 3600}
        created = await (await client.post("/v1/monitor", json=body, headers=first)).json()
        path = "/v1/monitor/" + created["id"]
        assert (await client.patch(path, json={"paused": True}, headers=second)).status == 404
        assert (await client.delete(path, headers=second)).status == 404
        assert (await (await client.post("/v1/monitor/tick", headers=second)).json())["changed"] == []
        assert billing.remaining(first_account) == 100_000
        await client.post("/v1/monitor/tick", headers=first)
        status = await (await client.get("/v1/monitor", headers=first)).json()
        assert status["monitors"][0]["has_baseline"]
        assert status["monitors"][0]["last_change"] is None
        assert (await client.patch(path, json={"paused": True}, headers=first)).status == 200

        markdown = "A" * 290_000 + "second"
        assert (await (await client.post("/v1/monitor/tick", headers=first)).json())["changed"] == []
        assert billing.remaining(first_account) == 99_999
        assert (await client.patch(path, json={"paused": False}, headers=first)).status == 200
        result = await (await client.post("/v1/monitor/tick", headers=first)).json()
        assert result["changed"] == [created["id"]]
        status = await (await client.get("/v1/monitor", headers=first)).json()
        assert status["monitors"][0]["last_change"] is not None
        assert (await (await client.get("/v1/monitor", headers=second)).json())["monitors"] == []
        assert (await client.delete(path, headers=first)).status == 200
    billing.db.close()


def test_integration_packages_call_v2_scrape():
    loader = _load(ROOT / "integrations/langchain/src/apex_flow_langchain/__init__.py", "apex_flow_langchain")
    reader = _load(ROOT / "integrations/llamaindex/src/apex_flow_llamaindex/__init__.py", "apex_flow_llamaindex")
    tool = _load(ROOT / "integrations/crewai/src/apex_flow_crewai/__init__.py", "apex_flow_crewai")
    assert callable(loader.ApexFlowLoader) and callable(reader.ApexFlowReader) and callable(tool.apex_tool)
    package = json.loads((ROOT / "integrations/n8n/package.json").read_text())
    assert package["name"] == "n8n-nodes-apex-flow-web-scraper" and package["n8n"]["nodes"]
