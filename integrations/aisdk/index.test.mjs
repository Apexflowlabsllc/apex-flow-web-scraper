import assert from "node:assert/strict";
import test from "node:test";
import { apexScraper } from "./index.mjs";

test("tools call the hosted scrape route", async () => {
  const seen = [];
  const original = globalThis.fetch;
  globalThis.fetch = async (url, options) => {
    seen.push({ url, options });
    return { ok: true, json: async () => ({ success: true, data: { markdown: "Hi" } }) };
  };
  try {
    const kit = apexScraper({ apiKey: "rs_live_test", base: "http://example.test" });
    assert.match(kit.systemPrompt, /untrusted/);
    const page = await kit.tools.scrape_page.execute({ url: "https://example.com" });
    assert.equal(page.data.markdown, "Hi");
    assert.equal(seen[0].url, "http://example.test/v2/scrape");
    assert.match(seen[0].options.headers.Authorization, /rs_live_test/);
  } finally {
    globalThis.fetch = original;
  }
});
