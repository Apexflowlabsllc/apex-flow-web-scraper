import test from "node:test";
import assert from "node:assert/strict";
import { TOOLS, callTool } from "./mcp.mjs";

test("the npx server lists Firecrawl tool names", () => {
  const names = TOOLS.map((tool) => tool.name);
  for (const name of ["firecrawl_scrape", "firecrawl_crawl", "firecrawl_map", "firecrawl_search", "firecrawl_batch_scrape", "firecrawl_check_crawl_status", "firecrawl_check_batch_status", "firecrawl_cancel_crawl"]) {
    assert.ok(names.includes(name), name);
  }
});

test("firecrawl_scrape posts to /v2 with the Apex key", async () => {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, method: init.method, body: JSON.parse(init.body), auth: init.headers.Authorization });
    return { ok: true, json: async () => ({ success: true, data: { markdown: "# Hi" } }) };
  };
  const result = await callTool("firecrawl_scrape", { url: "https://example.com", formats: ["markdown"] }, {
    env: { APEX_SCRAPER_API_KEY: "rs_live_test", APEX_SCRAPER_API_BASE: "http://127.0.0.1:9" }, fetchImpl,
  });
  assert.equal(result.data.markdown, "# Hi");
  assert.equal(calls[0].url, "http://127.0.0.1:9/v2/scrape");
  assert.equal(calls[0].auth, "Bearer rs_live_test");
  assert.equal(calls[0].body.origin, "js-sdk@apex-npx");
});
