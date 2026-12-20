import asyncio
import base64
import hashlib
import hmac
import io
import json

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from pypdf import PdfWriter

from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing
from rainbo_scrape.cli import main
from rainbo_scrape.firecrawl_api import Unsupported, translate_scrape, use_map
from rainbo_scrape.hosted import Hosted
from rainbo_scrape.network import Fetcher
from rainbo_scrape.notify import deliver
from rainbo_scrape.policy import PublicResolver, ScrapeError
from rainbo_scrape.settings import Settings
from rainbo_scrape.store import Store


def auth(key):
    return {"Authorization": "Bearer " + key}


@pytest.fixture
async def service(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "fixture")
    billing = Billing(tmp_path / "billing.db")
    account, key = billing.issue_key(email="internal", plan="starter", internal=True)
    _, other = billing.issue_key(email="other", internal=True)
    hosted = Hosted(billing, None, None, "fixture")
    entered = asyncio.Event()
    waiting = asyncio.Event()

    async def scrape(url, **options):
        if url.endswith("/hold"):
            entered.set()
            await waiting.wait()
        text = "First paragraph\n" * 20_000 if url.endswith("/large") else "Page contents"
        result = {"url": url, "markdown": text, "text": text, "links": [], "rendered": False}
        if options.get("extract"):
            result["extracted"] = {"data": {"schema": options["extract"]["schema"]}, "valid": True}
        return result

    async def search(_query, _limit):
        return [{"url": "https://arxiv.org/read"}, {"url": "https://example.com/report.PDF?version=1"},
                {"url": "https://example.com/skip"}]

    async def mapper(url, _limit, _search, _mode):
        return [{"url": url}]

    app = make_app(billing, scrape, hosted=hosted, search_provider=search)
    use_map(app, mapper)
    async with TestClient(TestServer(app)) as client:
        yield client, billing, account, auth(key), auth(other), entered
    billing.db.close()


async def rpc(client, headers, method, params=None):
    response = await client.post("/v1/mcp", headers=headers,
                                 json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert response.status == 200
    return (await response.json())["result"]


async def tool(client, headers, name, **arguments):
    result = await rpc(client, headers, "tools/call", {"name": name, "arguments": arguments})
    assert not result.get("isError"), result
    return json.loads(result["content"][0]["text"])


async def test_eight_core_tools_execute_over_http_mcp(service):
    client, _, _, headers, _, _ = service
    listed = await rpc(client, headers, "tools/list")
    names = {row["name"] for row in listed["tools"]}
    assert {"scrape", "batch_scrape", "crawl", "map", "search", "extract", "agent", "parse"} <= names
    assert {"firecrawl_extract", "firecrawl_agent", "firecrawl_agent_status", "firecrawl_parse"} <= names
    url = "https://example.com/ok"
    item = await tool(client, headers, "scrape", url=url, formats=[{"type": "json", "prompt": "extract the heading"}])
    assert item["data"]["json"]["schema"] == {"type": "object"}
    assert (await tool(client, headers, "batch_scrape", urls=[url]))["id"].startswith("fb_")
    assert (await tool(client, headers, "crawl", url=url, limit=1, options={"sitemap": "skip"}))["id"].startswith("fc_")
    assert (await tool(client, headers, "map", url=url))["links"] == [{"url": url}]
    found = await tool(client, headers, "search", query="query", options={"categories": ["research", "pdf"]})
    assert [row["category"] for row in found["data"]["web"]] == ["research", "pdf"]
    assert (await tool(client, headers, "extract", urls=[url], prompt="extract fields"))["data"][0]["url"] == url
    started = await tool(client, headers, "agent", prompt="read this", urls=[url], maxCredits=1)
    status = await tool(client, headers, "agent_status", id=started["id"])
    assert status["status"] in {"processing", "completed"}
    parsed = await tool(client, headers, "parse", filename="page.txt", fileBase64="QXBleCBwYWdl")
    assert parsed["data"]["markdown"] == "Apex page"


async def test_large_native_page_paginates_and_v2_returns_full_text(service):
    client, _, _, headers, _, _ = service
    url = "https://example.com/large"
    v1 = await client.post("/v1/scrape", headers=headers, json={"url": url})
    assert v1.status == 200
    assert (await v1.json())["pagination"]["next_page"] == 2
    v2 = await client.post("/v2/scrape", headers=headers, json={"url": url})
    assert v2.status == 200
    assert (await v2.json())["data"]["markdown"] == "First paragraph\n" * 20_000


async def test_rest_parse_upload_budget_pdf_pages_and_format_discovery(service):
    client, _, _, headers, _, _ = service
    formats = await client.get("/v2/parse/formats", headers=headers)
    assert any(row["format"] == "pdf" and row["available"] for row in (await formats.json())["data"]["formats"])
    form = aiohttp.FormData()
    form.add_field("file", b"alpha\n" * 12_000, filename="big.txt", content_type="text/plain")
    response = await client.post("/v2/parse", headers=headers, data=form)
    assert response.status == 200 and len((await response.json())["data"]["markdown"]) == 72_000
    pdf = PdfWriter()
    for _ in range(2):
        pdf.add_blank_page(width=100, height=100)
    stream = io.BytesIO()
    pdf.write(stream)
    upload = {"filename": "blank.pdf", "fileBase64": base64.b64encode(stream.getvalue()).decode(),
              "options": {"parsers": [{"type": "pdf", "maxPages": 1, "pages": True, "pageMarkers": True}]}}
    data = (await tool(client, headers, "parse", **upload))["data"]
    assert data["pages"] == [{"pageNumber": 1, "markdown": ""}]
    assert data["markdown"].startswith("<!-- page 1 -->")


async def test_agent_cancel_and_trace_are_account_scoped(service):
    client, billing, account, headers, other, entered = service
    started = await tool(client, headers, "agent", prompt="read this", urls=["https://example.com/hold"], maxCredits=1)
    path = "/v2/agent/" + started["id"]
    await asyncio.wait_for(entered.wait(), 2)
    assert (await client.get(path + "/trace", headers=other)).status == 404
    assert (await client.delete(path, headers=other)).status == 404
    listed = await client.get("/v2/agent", headers=headers)
    assert (await listed.json())["agents"][0]["id"] == started["id"]
    cancelled = await client.delete(path, headers=headers)
    assert (await cancelled.json())["status"] == "cancelled"
    status = await client.get(path, headers=headers)
    assert (await status.json())["creditsUsed"] == 0
    assert billing.remaining(account) == 100_000


async def test_async_extract_polling_and_isolation(service):
    client, _, _, headers, other, _ = service
    started = await client.post("/v2/extract", headers=headers,
                                json={"urls": ["https://example.com/ok"], "prompt": "fields", "async": True})
    path = "/v2/extract/" + (await started.json())["id"]
    assert (await client.get(path, headers=other)).status == 404
    for _ in range(5):
        response = await client.get(path, headers=headers)
        result = await response.json()
        if result["status"] == "completed":
            break
        await asyncio.sleep(0.01)
    assert result["status"] == "completed" and result["data"][0]["json"]["schema"] == {"type": "object"}


async def test_deep_research_returns_sources_to_owner(service):
    client, _, _, headers, other, _ = service
    started = await client.post("/v1/deep-research", headers=headers, json={"query": "test", "maxUrls": 1})
    assert started.status == 200
    path = "/v1/deep-research/" + (await started.json())["id"]
    assert (await client.get(path, headers=other)).status == 404
    for _ in range(5):
        response = await client.get(path, headers=headers)
        data = (await response.json())["data"]
        if data["status"] == "completed":
            break
        await asyncio.sleep(0.01)
    assert data["totalUrls"] == 1 and data["creditsUsed"] == 2
    assert data["sources"][0]["url"] == "https://arxiv.org/read"
    assert "https://arxiv.org/read" in data["finalAnalysis"]


async def test_crawl_prompt_preview_applies_validated_parameters(service, monkeypatch):
    client, _, _, headers, _, _ = service

    async def model(_content, _spec):
        return {"data": {"includePaths": ["/docs"], "limit": 2, "sitemap": "skip"}}

    monkeypatch.setattr("rainbo_scrape.llm.extract_json", model)
    body = {"url": "https://example.com/", "prompt": "only the docs"}
    response = await client.post("/v2/crawl/params-preview", headers=headers, json=body)
    assert response.status == 200
    assert (await response.json())["data"] == {"url": body["url"], "includePaths": ["/docs"], "limit": 2, "sitemap": "skip"}
    started = await client.post("/v2/crawl", headers=headers, json={**body, "limit": 1})
    assert started.status == 200 and (await started.json())["id"].startswith("fc_")


async def test_cache_only_never_calls_origin_and_cache_opt_out_does_not_populate(tmp_path):
    calls = []

    async def page(request):
        calls.append(request.path)
        return web.Response(text="Public page")

    app = web.Application()
    app.router.add_get("/{tail:.*}", page)
    async with TestServer(app) as server:
        settings = Settings(data_dir=tmp_path, host_delay=0, allow_test_loopback=True)
        async with Fetcher(settings, Store(settings)) as fetcher:
            url = str(server.make_url("/first"))
            with pytest.raises(ScrapeError, match="lockdown"):
                await fetcher.get(url, cache_only=True)
            assert not calls
            await fetcher.get(url, cache=False)
            with pytest.raises(ScrapeError, match="lockdown"):
                await fetcher.get(url, cache_only=True)
            await fetcher.get(url)
            calls.clear()
            assert (await fetcher.get(url, cache_only=True))["body"] == b"Public page"
            assert not calls


def test_admin_cli_internal_and_additional_keys(tmp_path, capsys):
    path = tmp_path / "billing.db"
    main(["new-key", "ops@example.test", "--internal", "--billing-db", str(path), "--label", "first"])
    first = dict(line.split("=", 1) for line in capsys.readouterr().out.splitlines())
    main(["new-key", "--account", first["account"], "--billing-db", str(path), "--label", "second"])
    second = dict(line.split("=", 1) for line in capsys.readouterr().out.splitlines())
    billing = Billing(path)
    hosted = Hosted(billing, None, None, "fixture")
    assert second["account"] == first["account"] and second["api_key"] != first["api_key"]
    assert hosted.entitled(first["account"])
    assert billing.account_for(first["api_key"]) == billing.account_for(second["api_key"]) == first["account"]
    assert billing.db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
    assert {row[0] for row in billing.db.execute("SELECT label FROM keys")} == {"first", "second"}
    billing.db.close()


def test_screenshot_viewport_and_scroll_direction_translate_to_engine_options():
    viewport = {"width": 1024, "height": 768}
    body = {"url": "https://example.com/", "formats": [{"type": "screenshot", "viewport": viewport, "fullPage": False}],
            "actions": [{"type": "scroll", "direction": "up"}]}
    options, formats, _, _ = translate_scrape(body, hosted=False)
    assert formats == ["screenshot"] and options["render"] == "always"
    assert options["screenshot_options"] == {"viewport": viewport, "fullPage": False}
    assert options["actions"] == [{"type": "scroll", "direction": "up"}]
    with pytest.raises(Unsupported, match="width"):
        translate_scrape({**body, "formats": [{"type": "screenshot", "viewport": {"width": 2000, "height": 768}}]}, hosted=False)


async def test_webhook_retry_reuses_signed_body(monkeypatch):
    received = []
    monkeypatch.setattr("rainbo_scrape.notify.PublicResolver", lambda _flag: PublicResolver(True))
    monkeypatch.setenv("APEX_WEBHOOK_SIGNING_SECRET", "fixture")

    async def receiver(request):
        received.append((await request.read(), request.headers["X-Firecrawl-Signature"]))
        return web.Response(status=503 if len(received) == 1 else 204)

    app = web.Application()
    app.router.add_post("/hook", receiver)
    async with TestServer(app) as server:
        assert await deliver({"url": str(server.make_url("/hook")), "events": ["completed"]}, "completed", {"id": "job"})
    assert len(received) == 2 and received[0] == received[1]
    raw, signature = received[0]
    assert signature == "sha256=" + hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
    assert json.loads(raw)["webhookId"]


async def test_monitor_update_run_and_check_history_are_account_scoped(service):
    client, _, _, headers, other, _ = service
    monitor = await tool(client, headers, "firecrawl_monitor_create", url="https://example.com/ok", webhook="https://example.org/hook")
    path = "/v2/monitor/" + monitor["id"]
    assert (await client.get(path, headers=other)).status == 404
    assert (await client.post(path + "/run", headers=other)).status == 404
    assert (await client.get(path + "/checks", headers=other)).status == 404
    updated = await client.patch(path, headers=headers, json={"interval_seconds": 120})
    assert (await updated.json())["data"]["interval_seconds"] == 120
    ran = await client.post(path + "/run", headers=headers)
    check = (await ran.json())["data"]
    assert check["status"] == "completed" and check["changed"] is False
    listed = await client.get(path + "/checks", headers=headers)
    assert (await listed.json())["data"] == [check]
    fetched = await client.get(path + "/checks/" + check["id"], headers=headers)
    assert (await fetched.json())["data"] == check
    assert (await tool(client, headers, "firecrawl_monitor_get_check", id=monitor["id"], checkId=check["id"]))["data"] == check
