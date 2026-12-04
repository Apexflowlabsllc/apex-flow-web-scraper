// Stdio MCP server for the hosted Apex Flow Web Scraper API.
// Speaks Firecrawl tool names and the Apex tools. No third-party dependencies.
const DEFAULT_BASE = "https://webscraper.apexflowlabs.com";

export const TOOLS = [
  { name: "firecrawl_scrape", description: "Scrape one public URL as Markdown. formats: markdown, links, screenshot, json. Unsupported formats return an error.", inputSchema: { type: "object", properties: { url: { type: "string" }, formats: { type: "array", items: { type: "string" } }, onlyMainContent: { type: "boolean" } }, required: ["url"] } },
  { name: "firecrawl_map", description: "List public URLs from robots.txt, sitemaps, and the start page.", inputSchema: { type: "object", properties: { url: { type: "string" }, limit: { type: "integer" }, search: { type: "string" } }, required: ["url"] } },
  { name: "firecrawl_search", description: "Web search when the operator has enabled it. One credit covers up to 10 results. Otherwise not_configured.", inputSchema: { type: "object", properties: { query: { type: "string" }, limit: { type: "integer" } }, required: ["query"] } },
  { name: "firecrawl_crawl", description: "Start a crawl that obeys robots.txt. Poll with firecrawl_check_crawl_status.", inputSchema: { type: "object", properties: { url: { type: "string" }, limit: { type: "integer" }, maxDepth: { type: "integer" } }, required: ["url"] } },
  { name: "firecrawl_check_crawl_status", description: "Status and pages for a crawl id.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] } },
  { name: "firecrawl_cancel_crawl", description: "Cancel a crawl or batch id.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] } },
  { name: "firecrawl_batch_scrape", description: "Scrape up to 10 URLs. Poll with firecrawl_check_batch_status.", inputSchema: { type: "object", properties: { urls: { type: "array", items: { type: "string" } }, formats: { type: "array", items: { type: "string" } } }, required: ["urls"] } },
  { name: "firecrawl_check_batch_status", description: "Status and pages for a batch id.", inputSchema: { type: "object", properties: { id: { type: "string" } }, required: ["id"] } },
  { name: "scrape_page", description: "Apex scrape. render is auto, always, or never.", inputSchema: { type: "object", properties: { url: { type: "string" }, render: { type: "string" } }, required: ["url"] } },
  { name: "credit_balance", description: "Remaining credits, plan, and limits.", inputSchema: { type: "object", properties: {} } },
];

function settings(env = process.env) {
  const key = env.APEX_SCRAPER_API_KEY || env.FIRECRAWL_API_KEY;
  const base = (env.APEX_SCRAPER_API_BASE || DEFAULT_BASE).replace(/\/$/, "");
  if (!key) throw new Error("Set APEX_SCRAPER_API_KEY or FIRECRAWL_API_KEY.");
  return { key, base };
}

async function call(path, { method = "POST", body, env, fetchImpl = fetch } = {}) {
  const { key, base } = settings(env);
  const response = await fetchImpl(base + path, {
    method,
    headers: { Authorization: "Bearer " + key, "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || `HTTP ${response.status}`);
    error.body = data;
    throw error;
  }
  return data;
}

export async function callTool(name, args = {}, opts = {}) {
  const origin = "js-sdk@apex-npx";
  if (name === "firecrawl_scrape") return call("/v2/scrape", { ...opts, body: { ...args, origin } });
  if (name === "firecrawl_map") return call("/v2/map", { ...opts, body: { ...args, origin } });
  if (name === "firecrawl_search") return call("/v2/search", { ...opts, body: { ...args, origin } });
  if (name === "firecrawl_crawl") return call("/v2/crawl", { ...opts, body: { ...args, origin } });
  if (name === "firecrawl_check_crawl_status") return call("/v2/crawl/" + args.id, { ...opts, method: "GET" });
  if (name === "firecrawl_cancel_crawl") return call("/v2/crawl/" + args.id, { ...opts, method: "DELETE" });
  if (name === "firecrawl_batch_scrape") return call("/v2/batch/scrape", { ...opts, body: { ...args, origin } });
  if (name === "firecrawl_check_batch_status") return call("/v2/batch/scrape/" + args.id, { ...opts, method: "GET" });
  if (name === "scrape_page") return call("/v1/scrape", { ...opts, body: { url: args.url, render: args.render || "auto" } });
  if (name === "credit_balance") return call("/v1/usage", { ...opts, method: "GET" });
  throw new Error("Unknown tool " + name);
}

export function toolResult(value, isError = false) {
  return { content: [{ type: "text", text: typeof value === "string" ? value : JSON.stringify(value) }], isError };
}
