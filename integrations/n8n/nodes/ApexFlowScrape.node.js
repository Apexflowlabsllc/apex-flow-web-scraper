const BASE = "https://webscraper.apexflowlabs.com";

function scrapeBody(url) {
  return { url, formats: ["markdown"], origin: "n8n@apex-flow" };
}

async function scrape(url, apiKey, fetchImpl = fetch, base = BASE) {
  const response = await fetchImpl(base.replace(/\/$/, "") + "/v2/scrape", {
    method: "POST",
    headers: { Authorization: "Bearer " + apiKey, "Content-Type": "application/json" },
    body: JSON.stringify(scrapeBody(url)),
  });
  const data = await response.json();
  if (!response.ok || !data.success) {
    throw new Error(data.error || "scrape failed");
  }
  return data.data;
}

class ApexFlowScrape {
  constructor() {
    this.description = {
      displayName: "Apex Flow Web Scraper",
      name: "apexFlowScrape",
      group: ["transform"],
      version: 1,
      description: "Turn a public page into Markdown",
      defaults: { name: "Apex Flow Scrape" },
      inputs: ["main"],
      outputs: ["main"],
      credentials: [{ name: "apexFlowApi", required: true }],
      properties: [{ displayName: "URL", name: "url", type: "string", default: "", required: true }],
    };
  }

  async execute(items, apiKey, fetchImpl, base = BASE) {
    const out = [];
    for (const item of items) {
      const url = item.url || item.json?.url;
      const data = await scrape(url, apiKey, fetchImpl, base);
      out.push({ json: { markdown: data.markdown || "", metadata: data.metadata || {}, url } });
    }
    return out;
  }
}

module.exports = { ApexFlowScrape, scrape, scrapeBody };
