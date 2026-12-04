const test = require("node:test");
const assert = require("node:assert/strict");
const { ApexFlowScrape, scrapeBody } = require("./nodes/ApexFlowScrape.node.js");

test("the node describes a URL field and calls /v2/scrape", async () => {
  const node = new ApexFlowScrape();
  assert.equal(node.description.displayName, "Apex Flow Web Scraper");
  assert.equal(scrapeBody("https://example.com").formats[0], "markdown");
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, auth: init.headers.Authorization, body: JSON.parse(init.body) });
    return { ok: true, json: async () => ({ success: true, data: { markdown: "# Hi", metadata: { title: "Hi" } } }) };
  };
  const rows = await node.execute([{ url: "https://example.com" }], "rs_live_test", fetchImpl, "http://127.0.0.1:9");
  assert.equal(calls[0].url, "http://127.0.0.1:9/v2/scrape");
  assert.equal(calls[0].auth, "Bearer rs_live_test");
  assert.equal(rows[0].json.markdown, "# Hi");
});
