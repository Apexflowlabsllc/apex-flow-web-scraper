"""Firecrawl request shapes on the local API, including the official SDKs."""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import textwrap

import pytest
from aiohttp.test_utils import TestClient, TestServer

from rainbo_scrape.api import make_app
from rainbo_scrape.billing import Billing
from rainbo_scrape.firecrawl_api import use_map


async def fake_scrape(url, **options):
    if url.endswith("/slow"):
        await asyncio.sleep(30)
    return {"markdown": "# Hi " + url, "title": "Hi", "url": url, "status": 200, "rendered": False,
            "links": [{"url": url.rstrip("/") + "/next", "text": "next"}],
            "metadata": {"description": "About"}}


async def fake_search(query, limit, source="web"):
    return [{"url": "https://example.com/" + source, "title": source, "description": query,
             **({"image": "https://example.com/pic.png"} if source == "images" else {})}][:limit]


async def fake_map(url, limit, search, mode):
    return [{"url": url, "title": "Home", "description": mode}]


@pytest.fixture
async def api(tmp_path):
    billing = Billing(tmp_path / "b.db")
    account = billing.create_account("a@example.com")
    key = billing.new_key(account)
    app = make_app(billing, fake_scrape, search_provider=fake_search)
    use_map(app, fake_map)
    client = TestClient(TestServer(app))
    await client.start_server()
    yield key, client
    await client.close()


def auth(key):
    return {"Authorization": "Bearer " + key}


async def test_apex_scrape_shape_is_unchanged(api):
    key, client = api
    response = await client.post("/v1/scrape", json={"url": "https://example.com", "render": "never"}, headers=auth(key))
    body = await response.json()
    assert response.status == 200 and body["result"]["markdown"].startswith("# Hi") and "success" not in body


async def test_firecrawl_v2_scrape_and_unsupported_format(api):
    key, client = api
    response = await client.post("/v2/scrape", json={"url": "https://example.com", "formats": ["markdown", "links"], "origin": "python-sdk@test"}, headers=auth(key))
    body = await response.json()
    assert response.status == 200 and body["success"] and body["data"]["markdown"].startswith("# Hi")
    assert body["data"]["links"] == ["https://example.com/next"]
    assert body["data"]["metadata"]["sourceURL"].rstrip("/") == "https://example.com"
    accepted = await client.post("/v2/scrape", json={"url": "https://example.com", "formats": ["html", "summary"], "checkPromptInjection": True}, headers=auth(key))
    extra = await accepted.json()
    assert accepted.status == 200 and extra["success"] and "html" in extra["data"] and "summary" in extra["data"]
    assert extra["data"]["safety"]["promptInjection"]["flagged"] is False
    rejected = await client.post("/v2/scrape", json={"url": "https://example.com", "formats": ["audio"]}, headers=auth(key))
    problem = await rejected.json()
    assert rejected.status == 400 and problem["success"] is False and "audio" in problem["error"] and problem["code"] == "unsupported_feature"


async def test_v1_origin_uses_firecrawl_and_plain_crawl_stays_apex_only_when_hosted(api):
    key, client = api
    response = await client.post("/v1/scrape", json={"url": "https://example.com", "origin": "js-sdk@test"}, headers=auth(key))
    body = await response.json()
    assert body["success"] and "markdown" in body["data"]
    # No hosted crawl route in this app: a Firecrawl-shaped /v1 crawl still starts.
    started = await client.post("/v1/crawl", json={"url": "https://example.com", "limit": 1, "origin": "python-sdk@test"}, headers=auth(key))
    job = await started.json()
    assert started.status == 200 and job["success"] and job["id"].startswith("fc_")
    for _ in range(50):
        status = await (await client.get("/v1/crawl/" + job["id"], headers=auth(key))).json()
        if status["status"] in {"completed", "failed", "cancelled"}:
            break
        await asyncio.sleep(0.05)
    assert status["status"] == "completed" and status["completed"] == 1 and status["data"][0]["markdown"].startswith("# Hi")


async def test_crawl_cancel_map_search_and_batch(api):
    key, client = api
    started = await client.post("/v2/crawl", json={"url": "https://example.com/slow", "limit": 1, "origin": "python-sdk@test"}, headers=auth(key))
    job = await started.json()
    cancelled = await client.delete("/v2/crawl/" + job["id"], headers=auth(key))
    assert (await cancelled.json())["status"] == "cancelled"
    mapped = await (await client.post("/v2/map", json={"url": "https://example.com", "limit": 5, "origin": "python-sdk@test"}, headers=auth(key))).json()
    assert mapped["success"] and mapped["links"][0]["url"].rstrip("/") == "https://example.com"
    found = await (await client.post("/v2/search", json={"query": "widgets", "limit": 2, "origin": "python-sdk@test"}, headers=auth(key))).json()
    assert found["data"]["web"][0]["description"] == "widgets"
    typed = await (await client.post("/v2/search", json={"query": "widgets", "sources": ["news", "images"]}, headers=auth(key))).json()
    assert typed["data"]["news"][0]["description"] == "widgets"
    assert typed["data"]["images"][0]["image"] == "https://example.com/pic.png"
    rejected = await client.post("/v2/search", json={"query": "widgets", "sources": ["research"]}, headers=auth(key))
    assert rejected.status == 400 and "sources" in (await rejected.json())["error"]
    batch = await (await client.post("/v2/batch/scrape", json={"urls": ["https://example.com/a", "https://example.com/b"], "formats": ["markdown"]}, headers=auth(key))).json()
    for _ in range(50):
        status = await (await client.get("/v2/batch/scrape/" + batch["id"], headers=auth(key))).json()
        if status["status"] == "completed":
            break
        await asyncio.sleep(0.05)
    assert status["completed"] == 2 and len(status["data"]) == 2
    accepted = await client.post("/v2/batch/scrape", json={"urls": [f"https://example.com/{i}" for i in range(11)]}, headers=auth(key))
    assert accepted.status == 200 and "id" in await accepted.json()
    too_many = await client.post("/v2/batch/scrape", json={"urls": [f"https://example.com/{i}" for i in range(1001)]}, headers=auth(key))
    assert too_many.status == 400 and "1000" in (await too_many.json())["error"]


def _python_sdk(base, key):
    from firecrawl import Firecrawl
    app = Firecrawl(api_key=key, api_url=base)
    doc = app.scrape("https://example.com", formats=["markdown", "links"])
    assert "Hi" in (doc.markdown or "") and doc.links and (doc.metadata_typed.source_url or "").rstrip("/") == "https://example.com"
    raw = app.scrape("https://example.com", formats=["rawHtml"])
    assert raw is not None
    started = app.start_crawl("https://example.com", limit=1)
    deadline = __import__("time").time() + 15
    while __import__("time").time() < deadline:
        job = app.get_crawl_status(started.id)
        if job.status in {"completed", "failed", "cancelled"}:
            break
        __import__("time").sleep(0.1)
    assert job.status == "completed" and job.completed == 1 and job.data[0].markdown
    assert app.cancel_crawl(started.id) is False  # already finished
    mapped = app.map("https://example.com", limit=3)
    assert mapped.links and mapped.links[0].url.rstrip("/") == "https://example.com"
    found = app.search("widgets", limit=1)
    assert found.web and found.web[0].url
    batch = app.start_batch_scrape(["https://example.com/a", "https://example.com/b"], formats=["markdown"])
    # formats live under options in this SDK
    deadline = __import__("time").time() + 15
    while __import__("time").time() < deadline:
        page = app.get_batch_scrape_status(batch.id)
        if page.status in {"completed", "failed", "cancelled"}:
            break
        __import__("time").sleep(0.1)
    assert page.status == "completed" and page.completed == 2
    legacy = app.v1.scrape_url("https://example.com", formats=["markdown"])
    assert "Hi" in (legacy.markdown or "")
    links = app.v1.map_url("https://example.com", limit=2)
    assert links.links and isinstance(links.links[0], str)


async def test_official_python_sdk(api):
    key, client = api
    base = f"http://127.0.0.1:{client.server.port}"
    await asyncio.to_thread(_python_sdk, base, key)


def _node_bin():
    return shutil.which("node")


async def test_official_js_sdk(api, tmp_path):
    node = _node_bin()
    if not node:
        pytest.skip("node is not installed")
    key, client = api
    base = f"http://127.0.0.1:{client.server.port}"
    vendor = tmp_path / "js"
    vendor.mkdir()
    install = subprocess.run([node, "-e", "process.exit(0)"], check=False)
    assert install.returncode == 0
    npm = shutil.which("npm")
    subprocess.run([npm, "install", "--silent", "@mendable/firecrawl-js@4.58.0"], cwd=vendor, check=True, timeout=120)
    script = vendor / "run.mjs"
    script.write_text(textwrap.dedent("""
        import Firecrawl from "@mendable/firecrawl-js";
        const app = new Firecrawl({ apiKey: process.env.KEY, apiUrl: process.env.BASE });
        const doc = await app.scrape("https://example.com", { formats: ["markdown"] });
        if (!String(doc.markdown || "").includes("Hi")) throw new Error("markdown missing");
        if (!doc.metadata || !doc.metadata.sourceURL) throw new Error("metadata missing " + JSON.stringify(doc.metadata));
        const htmlDoc = await app.scrape("https://example.com", { formats: ["html"] });
        if (htmlDoc.error) throw new Error("html format " + JSON.stringify(htmlDoc));
        let failed = false;
        try { await app.scrape("https://example.com", { formats: ["audio"] }); }
        catch (e) { failed = String(e).toLowerCase().includes("audio"); }
        if (!failed) throw new Error("audio format was accepted");
        const started = await app.startCrawl("https://example.com", { limit: 1 });
        const deadline = Date.now() + 15000;
        let job;
        while (Date.now() < deadline) {
          job = await app.getCrawlStatus(started.id);
          if (["completed", "failed", "cancelled"].includes(job.status)) break;
          await new Promise((r) => setTimeout(r, 100));
        }
        if (job.status !== "completed" || !job.data?.[0]?.markdown) throw new Error("crawl " + JSON.stringify(job));
        const mapped = await app.map("https://example.com", { limit: 2 });
        if (!mapped.links?.length) throw new Error("map empty");
        const found = await app.search("widgets", { limit: 1 });
        if (!found.web?.length) throw new Error("search empty");
        const batch = await app.startBatchScrape(["https://example.com/a"], { options: { formats: ["markdown"] } });
        let page;
        while (Date.now() < deadline + 15000) {
          page = await app.getBatchScrapeStatus(batch.id);
          if (["completed", "failed", "cancelled"].includes(page.status)) break;
          await new Promise((r) => setTimeout(r, 100));
        }
        if (page.status !== "completed") throw new Error("batch " + JSON.stringify(page));
        const v1 = await app.v1.scrapeUrl("https://example.com", { formats: ["markdown"] });
        if (!String(v1.markdown || "").includes("Hi")) throw new Error("v1 markdown missing");
        console.log("ok");
    """), encoding="utf-8")
    proc = await asyncio.create_subprocess_exec(
        node, str(script), cwd=vendor, env={**os.environ, "KEY": key, "BASE": base},
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await proc.communicate()
    assert proc.returncode == 0, err.decode() + out.decode()
    assert b"ok" in out
