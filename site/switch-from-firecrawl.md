Firecrawl-compatible API
# Switch from Firecrawl in one line.

Keep the Firecrawl SDK call. Change the base URL to [https://webscraper.apexflowlabs.com](https://webscraper.apexflowlabs.com) and send your Apex key (rs_live_…) as Authorization: Bearer.

## Python

from firecrawl import Firecrawl
app = Firecrawl(api_key="rs_live_...", api_url="https://webscraper.apexflowlabs.com")
doc = app.scrape("https://example.com", formats=["markdown"])
print(doc.markdown)

## JavaScript

import Firecrawl from "@mendable/firecrawl-js";
const app = new Firecrawl({ apiKey: "rs_live_...", apiUrl: "https://webscraper.apexflowlabs.com" });
const doc = await app.scrape("https://example.com", { formats: ["markdown"] });

## curl

curl -X POST https://webscraper.apexflowlabs.com/v2/scrape \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","formats":["markdown"]}'

## MCP

Point a remote MCP client at https://webscraper.apexflowlabs.com/v1/mcp with the same bearer key. The server lists the Apex tools and these Firecrawl names: firecrawl_scrape, firecrawl_crawl, firecrawl_map, firecrawl_search, firecrawl_batch_scrape, firecrawl_check_crawl_status, firecrawl_check_batch_status, firecrawl_cancel_crawl.

A local stdio client can run uvx --from apex-flow-web-scraper apex-scraper-mcp or npx apex-flow-web-scraper with APEX_SCRAPER_API_KEY set, after those packages are published. FIRECRAWL_API_KEY is accepted as the same key. Until the publish workflows have been run, install the server from this git repository.

## Which URL to call

/v2/… is always the Firecrawl shape. /v1/scrape, /v1/crawl, /v1/map, and /v1/search are shared with the Apex API. Official Firecrawl SDKs send an origin field, and that selects the Firecrawl response. A body that only uses Apex fields (render, outputs, recipe, fallback) keeps the Apex response, so current Apex clients do not change.

## What works

- POST /v2/scrape and POST /v1/scrape return {success, data} with markdown, links, screenshot, and json. JSON needs a schema and costs the hosted extraction price.
- maxAge, timeout up to 90 seconds, onlyMainContent true, and storeInCache.
- Actions click, scroll, wait (selector or up to 10 seconds), type, and screenshot.
- Crawl and batch webhooks (a public URL, events started, page, completed, failed) and scheduled monitors at /v1/monitor and /v2/monitor.
- Crawl start, status, cancel, and errors: limit, maxDepth, includePaths, excludePaths, scrapeOptions, sitemap include/skip/only, delay, and allowSubdomains.
- Map from robots.txt, sitemaps, and links on the start page.
- Batch scrape of up to 10 URLs, with status and cancel.
- Web search when an operator search provider is configured. Otherwise the response code is not_configured.
- Authorization: Bearer with an Apex key. Current Firecrawl Python and JavaScript SDKs need only the API base URL changed.

## What returns an error

These are rejected with HTTP 400, success: false, and code: unsupported_feature. The field is not dropped and the call is not billed as if it had worked.

- Formats html, rawHtml, summary, branding, images, audio, and video.
- includeTags and excludeTags.
- onlyMainContent set to false.
- Actions press, executeJavascript, pdf, and scrape, and any script execution.
- Full-page screenshots.
- Mobile emulation, custom request headers, country or language location, stealth or enhanced proxy, and skipping TLS verification.
- ignoreRobotsTxt and zeroDataRetention.
- News and image search sources, and a natural-language crawl prompt.
- CAPTCHA solving and bot-wall evasion, which this service does not offer.

## Credits

A plain page is 1 credit, a rendered page is 3, and JSON schema extraction is 150 more on paid plans. A nonempty map is 1 credit. Web search, when the operator has enabled it, is 70 credits. A batch accepts at most 10 URLs. Failed scrapes return the reserved credits. There is no automatic overage. A named page the live site refuses can come back as a labelled Internet Archive copy, which is the same rule as the Apex API.

Crawls and maps obey robots.txt. A page you name in a single scrape is read even where robots.txt disallows it, and the receipt says so. ignoreRobotsTxt is rejected.

[Get an Apex key →](/trial.html) [Price comparison](/firecrawl-alternative.html)
