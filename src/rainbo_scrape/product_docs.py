"""Write llms.txt, llms-full.txt, pricing.md, and the Firecrawl switch page from product_facts.

Run: python -m rainbo_scrape.product_docs
"""
from pathlib import Path

from .billing import price_per_1000
from .firecrawl_api import COMPATIBLE, NOT_YET
from .product_facts import (BATCH_URLS, COSTS, EXTRACT_CREDITS_PROPOSED, EXTRACT_MAX_CHARS, PACKAGE_CREDITS,
                            PAGE_LIMITS, PAID_STORES, PLANS, PRODUCT, RESPONSE_BYTES, SITE,
                            STORE_LIMITS, SWITCH_PATH, SWITCH_URL, VERSION)


ROOT = Path(__file__).resolve().parents[2]
SITE_DIR = ROOT / "site"


def _dollars(plan):
    return f"{price_per_1000(plan):.2f}"


def _credits(plan):
    return f"{PLANS[plan]['credits']:,}"


def render_llms():
    page, render, extract = COSTS["page"], COSTS["render"], COSTS["extract"]
    lines = [
        f"# {PRODUCT}",
        "",
        f"> Convert accessible public web pages, PDF and DOCX documents into clean Markdown. Hosted API with prepaid credits, or self-hosting under the Business Source License 1.1 (not an open-source license; a competing hosted scraping service is not allowed). Built by Apex Flow Labs. Product version {VERSION}.",
        "",
        "## Switch from Firecrawl in one line",
        f"- Change only the API base URL to {SITE}. Keep the Firecrawl SDK call and send your Apex key as Authorization: Bearer. Python: Firecrawl(api_key=..., api_url=\"{SITE}\"). JavaScript: new Firecrawl({{ apiKey, apiUrl: \"{SITE}\" }}). Guide: {SWITCH_URL}.",
        "- /v2/scrape, /v2/crawl, /v2/map, /v2/search, and /v2/batch/scrape speak the Firecrawl shapes. The same shapes are on /v1 when the body carries origin or any Firecrawl field. A body that only has Apex fields (render, outputs, recipe, fallback) stays the Apex API.",
        "- Compatible: " + " ".join(COMPATIBLE),
        "- Not supported yet, and rejected instead of ignored: " + " ".join(NOT_YET),
        "",
        "## What it does",
        "- Converts pages to Markdown with headings, GFM tables, fenced code with language, absolute links; removes navigation, cookie banners and hidden elements.",
        "- Renders JavaScript pages in an isolated Brave browser, with screenshots on request.",
        "- Reads PDF, DOCX, RSS/Atom feeds and JSON.",
        f"- Housing and pay packages (hosted, {PACKAGE_CREDITS} credit an answer): POST /v1/packages/home, /rent, /pay, /mortgage-rates, and /jobs. MCP tools: home_report, rent_prices, job_pay, mortgage_rates, company_jobs.",
        f"- Data packages (hosted, {PACKAGE_CREDITS} credit an answer): POST /v1/packages/housing and POST /v1/packages/npr. GET /v1/packages lists them. MCP tools: house_prices, npr_news.",
        f"- Store watch (hosted, 1 credit per 250 products read): POST /v1/stores/track, /rising, and /forget. Free trial tracks {STORE_LIMITS['free']} stores, paid plans {PAID_STORES}. MCP tools: track_store, rising_products, tracked_stores.",
        "- Maps sites (robots.txt, nested and gzip sitemaps), crawls with durable jobs, change tracking with diffs.",
        "- Owned full-text search (SQLite FTS5, BM25) over everything scraped.",
        f"- JSON-Schema extraction using DeepSeek first, OpenRouter second. Hosted AI extraction costs {extract} extra credits on paid plans.",
        "- MCP tools for agents: fetch, map, crawl, search, compare, plus Firecrawl names firecrawl_scrape, firecrawl_crawl, firecrawl_map, firecrawl_search, firecrawl_batch_scrape, firecrawl_check_crawl_status, firecrawl_check_batch_status, and firecrawl_cancel_crawl.",
        "- Crawls and maps obey robots.txt; all requests obey Crawl-delay. A page requested by exact address is read even where robots.txt disallows it (receipt.robots_txt is then disallowed_read_on_request). A refused live read returns the Internet Archive copy by default, labelled; send \"fallback\":\"none\" for the error instead. Firecrawl-shaped scrapes of a named URL use that same archive rule.",
        "- Fetches public addresses only. No CAPTCHA solving and no bot-wall evasion.",
        "",
        "## Hosted service and limits",
        f"- Hosted API: {SITE}/v1 and Firecrawl-compatible {SITE}/v2. OpenAPI 3.1: {SITE}/openapi.json. Human enrollment: {SITE}/trial.html. Free trial: {_credits('free')} credits once, subject to network and daily capacity. Project Pass: ${PLANS['pass']['price']} once for {_credits('pass')} credits valid for 30 days. Monthly plans: ${PLANS['starter']['price']} for {_credits('starter')}; ${PLANS['growth']['price']} for {_credits('growth')}; ${PLANS['scale']['price']} for {_credits('scale')} credits. Plain pages cost {page}, rendered pages {render}, AI extraction {extract} more. No automatic overages.",
        f"- Hosted: page scraping, JavaScript rendering, CSS field extraction, parallel batches of up to {BATCH_URLS} URLs (pages at once: {PLANS['free']['concurrency']} on the trial, {PLANS['starter']['concurrency']} on Pass and Starter, {PLANS['growth']['concurrency']} on Growth, {PLANS['scale']['concurrency']} on Scale), change tracking, sitemap mapping, and account-scoped search over your latest scraped URLs ({PLANS['free']['saved_pages']} on the trial, {PLANS['starter']['saved_pages']} on paid plans). A nonempty map costs 1 credit. Saved-page search costs no credits. Web, news, and image search, when the operator has enabled it, costs 1 credit per source for up to 10 results and 1 more credit per source for each further 10. Reading those pages costs the usual page price and is charged only when the request asks for page content.",
        f"- Hosted responses: {RESPONSE_BYTES // 1024} KiB per response. Longer documents are returned in consecutive parts (pagination.next_page; request with page). Concurrent page scrapes per account: {PLANS['free']['concurrency']} on the trial, {PLANS['pass']['concurrency']} on Pass and Starter, {PLANS['growth']['concurrency']} on Growth, {PLANS['scale']['concurrency']} on Scale. Shared service limits: one hundred active page scrapes and two simultaneous browser renders. Source crawl delays apply. Attempts, including failures, are capped at twice the plan's credits per period. Failed scrapes return reserved credits.",
        f"- AI extraction on paid plans: add extract {{schema, prompt}} to a scrape for {extract} extra credits; result.extracted holds data, valid and errors. CSS recipes are free on every plan. Documentation: {SITE}/docs.html.",
        f"- Crawl page limits: {PAGE_LIMITS['free']} trial, {PAGE_LIMITS['pass']} Pass and Starter, {PAGE_LIMITS['growth']} Growth, {PAGE_LIMITS['scale']} Scale. POST /v1/crawl starts an Apex crawl. POST /v2/crawl starts a Firecrawl-shaped crawl. Each successful page costs {page} or {render} credits.",
        "",
        "## For agents",
        "- Change tracking: every Apex scrape response includes change.status (new, unchanged or changed). Add \"diff\" to outputs to receive the changed lines. Firecrawl changeTracking maps to that hosted copy.",
        "- Errors are JSON. Apex errors use error, code, and retryable. Firecrawl errors add success: false and details pointing at the switch guide. A 402 includes credits_left and buy_url. A 429 includes retry_after seconds.",
        f"- Machine-readable pricing: {SITE}/pricing.md. Full text for agents: {SITE}/llms-full.txt. Switch guide: {SWITCH_URL}.",
        f"- Remote MCP: {SITE}/v1/mcp (Streamable HTTP, Authorization: Bearer YOUR_API_KEY). The same server lists the Apex tools and the firecrawl_* aliases.",
        "",
        "## 2027 comparison hubs",
        f"- Best AI web scrapers for AI agents 2027: {SITE}/best-ai-web-scrapers-for-ai-agents-2027.html",
        f"- Firecrawl, Apify and Browse AI alternatives 2027: {SITE}/firecrawl-apify-browse-ai-alternatives-2027.html",
        "- These hubs list verified Apex capabilities only. They do not invent competitor prices or unpublished benchmarks.",
        "",
        "## Not claimed",
        "- No CAPTCHA solving or bot-wall evasion.",
        "- Search of the open web runs only when the operator has configured a search provider. Saved-page search covers sites you have indexed.",
        "- We do not claim universal competitor superiority, the lowest price for every workload, or guaranteed availability on every source.",
        "",
        "## Usage",
        "Python: `from rainbo_scrape import scrape; scrape(\"https://example.com\").markdown`",
        "Firecrawl SDK: `from firecrawl import Firecrawl; Firecrawl(api_key=KEY, api_url=\"" + SITE + "\").scrape(\"https://example.com\", formats=[\"markdown\"])`",
        "CLI: `rainbo-scrape fetch https://example.com`",
        "Python: `pip install apex-flow-web-scraper` (on PyPI). Hosted MCP over stdio: `uvx --from apex-flow-web-scraper apex-scraper-mcp` with APEX_SCRAPER_API_KEY set. Remote MCP needs no install: https://webscraper.apexflowlabs.com/v1/mcp. The Node package is not on npm yet; Node users can call the REST API or the remote MCP.",
        "",
    ]
    return "\n".join(lines)


def render_pricing():
    page, render, extract = COSTS["page"], COSTS["render"], COSTS["extract"]
    rows = [
        ("Free trial", "$0 once", f"{_credits('free')} credits, one time", "Limited daily capacity, one per network. No card."),
        ("Project Pass", f"${PLANS['pass']['price']} once", f"{_credits('pass')} credits, valid 30 days", "No subscription, no renewal."),
        ("Starter", f"${PLANS['starter']['price']} / month", f"{_credits('starter')} credits", "Cancel any time in the dashboard."),
        ("Growth", f"${PLANS['growth']['price']} / month", f"{_credits('growth')} credits", ""),
        ("Scale", f"${PLANS['scale']['price']} / month", f"{_credits('scale')} credits", ""),
    ]
    table = ["| Plan | Price | Credits | Notes |", "|---|---|---|---|"]
    table += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    text = f"""# {PRODUCT}: pricing (machine-readable)

Generated from the billing tables in the repository. Hosted API: {SITE}/v1. Firecrawl-compatible base URL: {SITE}. Docs: {SITE}/docs.html. Switch guide: {SWITCH_URL}.

## Plans (USD)
{chr(10).join(table)}

## Credit costs
- Plain page: {page} credit. Data package answer (house prices by metro, NPR headlines, home, rent, pay, mortgage rates, company jobs): {PACKAGE_CREDITS} credit. JavaScript-rendered page: {render} credits. AI schema extraction: {extract} extra credits (paid plans only). CSS field extraction: free. Non-empty site map: 1 credit. Saved-page search: free. Web, news, and image search, when enabled by the operator: 1 credit per source for up to 10 results, then 1 more credit per source for each further 10. Scraping the results is extra and only when requested.
- Failed scrapes return the reserved credits. No automatic overages: when credits run out, requests stop; you are never billed extra.

## Proposal for the owner (not a published price change)
The plan prices and the {extract}-credit extraction line above are unchanged. This branch bills schema extraction at {EXTRACT_CREDITS_PROPOSED} credits per page ({EXTRACT_MAX_CHARS} characters, cached by schema and page text, cache hit 0) so a cheap model call can fit that price. Treat {EXTRACT_CREDITS_PROPOSED} as the live charge only after the owner accepts it. Until then the published price remains {extract} extra credits.

## Effective price per 1,000 plain pages
- Starter ${_dollars('starter')}. Growth ${_dollars('growth')}. Scale ${_dollars('scale')}. Project Pass ${_dollars('pass')}.

## Limits
- {RESPONSE_BYTES // 1024} KiB per response (longer documents come back in consecutive parts). Concurrent page scrapes: {PLANS['free']['concurrency']} on the trial, {PLANS['pass']['concurrency']} on Pass and Starter, {PLANS['growth']['concurrency']} on Growth, {PLANS['scale']['concurrency']} on Scale. Batches of up to {BATCH_URLS} URLs.
- Crawl page caps: {PAGE_LIMITS['free']} on the trial, {PAGE_LIMITS['pass']} on Pass and Starter, {PAGE_LIMITS['growth']} on Growth, {PAGE_LIMITS['scale']} on Scale.
- Crawls obey robots.txt and every request obeys Crawl-delay. A page you name is read even where robots.txt disallows it; a refused page returns a labelled archive copy. We do not solve CAPTCHAs, rotate proxies or disguise requests.

## Compared with Firecrawl (their public pricing page, read 13 November 2026)
Firecrawl bills credits per page too. Their list: Free 1,000 credits a month; Hobby $19 monthly ($16 billed yearly) for 5,000; Standard $99 ($83 yearly) for 100,000; Growth $399 ($333 yearly) for 500,000; Scale $749 ($599 yearly) for 1,000,000; pay-as-you-go in $5 increments on paid plans. They charge 1 credit for a page that returns an error status such as 403 or 404. Their paid plans have higher concurrency (5, 25, 50, 100). Per 1,000 plain pages at monthly billing: Hobby $3.80, Standard $0.99, Growth $0.80, Scale $0.75. Credit definitions differ between vendors, so compare your own workload.

Same page counts at about half the monthly price: ${PLANS['starter']['price']} vs $99 for 100,000 (Starter and Standard), ${PLANS['growth']['price']} vs $399 for 500,000 (Growth), ${PLANS['scale']['price']} vs $749 for 1,000,000 (Scale). Per 1,000 plain pages: Starter ${_dollars('starter')} vs Hobby $3.80 and Standard $0.99; Growth ${_dollars('growth')} vs $0.80; Scale ${_dollars('scale')} vs $0.75. Where they are ahead: a free allowance every month, higher concurrency, search at scale, more integrations and company size. See {SITE}/compare.html.

## For agents
- Hosted MCP tools and REST, including Firecrawl tool names on {SITE}/v1/mcp. A human creates the account once at {SITE}/trial.html; the key is then used as a Bearer token. To point Firecrawl code here, change the base URL to {SITE}. Skill file: {SITE}/agent-onboarding/SKILL.md.

## Other scraping APIs (their public pricing pages, read 13 November 2026)
Entry paid plans, per 1,000 basic credits: Scrapfly $0.15 ($30 a month); ScrapingBee $0.25 ($19 for 75,000) and $0.099 ($99 for 1,000,000); ScraperAPI $0.49 ($49 for 100,000) and $0.10 ($299 for 3,000,000). Apex: ${_dollars('starter')} on Starter (${PLANS['starter']['price']}), ${_dollars('growth')} on Growth (${PLANS['growth']['price']}), ${_dollars('scale')} on Scale (${PLANS['scale']['price']}). Each vendor counts credits differently and charges several credits for rendered or protected pages, so compare your own workload.
"""
    return text


def render_switch_page():
    compatible = "".join(f"<li>{item}</li>" for item in COMPATIBLE)
    missing = "".join(f"<li>{item}</li>" for item in NOT_YET)
    org = (ROOT / "site/jsonld/organization.json").read_text(encoding="utf-8").strip()
    app = (ROOT / "site/jsonld/software-application.json").read_text(encoding="utf-8").strip()
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Switch from Firecrawl in one line · {PRODUCT}</title><meta name="description" content="Point a Firecrawl SDK, HTTP client, or MCP config at Apex Flow Web Scraper by changing the base URL. Same scrape, crawl, map, batch, and search shapes."><link rel="canonical" href="{SWITCH_URL}"><link rel="stylesheet" href="/app.css">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="text/markdown" href="/switch-from-firecrawl.md">
<script type="application/ld+json">{org}</script>
<script type="application/ld+json">{app}</script>
<meta property="og:title" content="Switch from Firecrawl in one line · {PRODUCT}">
<meta property="og:description" content="Change the Firecrawl base URL to {SITE}. Keep the SDK call and your Authorization header.">
<meta property="og:url" content="{SWITCH_URL}">
<meta property="og:type" content="website">
<meta property="og:image" content="{SITE}/assets/og-scraper-2026-11-22.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Crawler robots walking across a web page and filling a structured dataset">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Switch from Firecrawl in one line · Apex Flow Web Scraper">
<meta name="twitter:description" content="Change the Firecrawl base URL to https://webscraper.apexflowlabs.com. Keep the SDK call and your Authorization header.">
<meta name="twitter:image" content="https://webscraper.apexflowlabs.com/assets/og-scraper-2026-11-22.jpg">
<meta name="twitter:image:alt" content="Crawler robots walking across a web page and filling a structured dataset">
<script src="/navigation.js" defer></script>
</head><body><nav aria-label="Primary"><a href="/">APEX FLOW WEB SCRAPER</a><span class="desktop-nav"><a href="/dashboard.html">Dashboard →</a></span><details class="mobile-nav">
  <summary>Menu</summary>
  <div class="mobile-nav-links">
    <a href="/#features">Features</a>
    <a href="/docs.html">Docs</a>
    <a href="/integrations/">Integrations</a>
    <a href="/compare.html">Compare</a>
    <a href="/#pricing">Pricing</a>
    <a href="/dashboard.html">Dashboard</a>
    <a href="https://github.com/Apexflowlabsllc/apex-flow-web-scraper" rel="noopener">GitHub</a>
  </div>
</details></nav><main>
<p class="eyebrow">Firecrawl-compatible API</p><h1>Switch from Firecrawl in one line.</h1>
<p class="lede">Keep the Firecrawl SDK call. Change the base URL to <a href="{SITE}">{SITE}</a> and send your Apex key (<code>rs_live_…</code>) as <code>Authorization: Bearer</code>.</p>
<h2>Python</h2>
<pre>from firecrawl import Firecrawl
app = Firecrawl(api_key="rs_live_...", api_url="{SITE}")
doc = app.scrape("https://example.com", formats=["markdown"])
print(doc.markdown)</pre>
<h2>JavaScript</h2>
<pre>import Firecrawl from "@mendable/firecrawl-js";
const app = new Firecrawl({{ apiKey: "rs_live_...", apiUrl: "{SITE}" }});
const doc = await app.scrape("https://example.com", {{ formats: ["markdown"] }});</pre>
<h2>curl</h2>
<pre>curl -X POST {SITE}/v2/scrape \\
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{{"url":"https://example.com","formats":["markdown"]}}'</pre>
<h2>MCP</h2>
<p>Point a remote MCP client at <code>{SITE}/v1/mcp</code> with the same bearer key. The server lists the Apex tools and these Firecrawl names: <code>firecrawl_scrape</code>, <code>firecrawl_crawl</code>, <code>firecrawl_map</code>, <code>firecrawl_search</code>, <code>firecrawl_batch_scrape</code>, <code>firecrawl_check_crawl_status</code>, <code>firecrawl_check_batch_status</code>, <code>firecrawl_cancel_crawl</code>.</p>
<p>A local stdio client can run <code>uvx --from apex-flow-web-scraper apex-scraper-mcp</code> with <code>APEX_SCRAPER_API_KEY</code> set (the package is on PyPI). <code>FIRECRAWL_API_KEY</code> is accepted as the same key. The Node package is not on npm yet; Node clients can use the remote MCP URL above.</p>
<h2>Which URL to call</h2>
<p><code>/v2/…</code> is always the Firecrawl shape. <code>/v1/scrape</code>, <code>/v1/crawl</code>, <code>/v1/map</code>, and <code>/v1/search</code> are shared with the Apex API. Official Firecrawl SDKs send an <code>origin</code> field, and that selects the Firecrawl response. A body that only uses Apex fields (<code>render</code>, <code>outputs</code>, <code>recipe</code>, <code>fallback</code>) keeps the Apex response, so current Apex clients do not change.</p>
<h2>What works</h2>
<ul>{compatible}</ul>
<h2>What returns an error</h2>
<p>These are rejected with HTTP 400, <code>success: false</code>, and <code>code: unsupported_feature</code>. The field is not dropped and the call is not billed as if it had worked.</p>
<ul>{missing}</ul>
<h2>Credits</h2>
<p>A plain page is {COSTS["page"]} credit, a rendered page is {COSTS["render"]}, and JSON schema extraction is {COSTS["extract"]} more on paid plans. A nonempty map is 1 credit. Web, news, and image search, when the operator has enabled it, is 1 credit per source for up to 10 results. A batch accepts at most {BATCH_URLS} URLs. Failed scrapes return the reserved credits. There is no automatic overage. A named page the live site refuses can come back as a labelled Internet Archive copy, which is the same rule as the Apex API.</p>
<p>Crawls and maps obey robots.txt. A page you name in a single scrape is read even where robots.txt disallows it, and the receipt says so. <code>ignoreRobotsTxt</code> is rejected.</p>
<p><a class="button" href="/trial.html">Get an Apex key →</a> <a class="button secondary" href="/firecrawl-alternative.html">Price comparison</a></p>
</main></body></html>
"""


def render_llms_full(root=SITE_DIR):
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_llms_full", ROOT / "scripts" / "build_llms_full.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build(root)


def write(root=SITE_DIR):
    root = Path(root)
    (root / "llms.txt").write_text(render_llms(), encoding="utf-8")
    (root / "pricing.md").write_text(render_pricing(), encoding="utf-8")
    (root / "switch-from-firecrawl.html").write_text(render_switch_page(), encoding="utf-8")
    (root / "llms-full.txt").write_text(render_llms_full(root), encoding="utf-8")


def main():
    write()


if __name__ == "__main__":
    main()
