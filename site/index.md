# Apex Flow Web Scraper: read the public web, keep the receipt

Hosted web scraper API and MCP server. Public pages, PDFs and Word files in, clean Markdown out. Every reply carries a source receipt (content hash, final URL, status, robots.txt result, fetch time). Keyless plain-page reads and keyless MCP. Failed pages cost nothing. Page dated 2026-12-11.

## Measured baseline (our own, not compared with any vendor)
100-URL set v1.0 (95 scored), run 11 Dec 2026, one attempt per URL, cache off, operator Scale key: 89 of 95 correct (93.7%), median 1.43 s, 95th percentile 6.64 s, 1.10 credits per successful page, error-status pages charged 0 credits. MCP lists 48 tools (11 Dec 2026).

## Data packages (real calls, 9 Dec 2026)
- Housing, Sacramento CA: FHFA house price index 407.34 (2026-Q3), +12.6% over 5 years, 1-bedroom rent $1,832 (HUD FY2026), 30-year mortgage rate 7.21% (Freddie Mac, week of 3 Dec 2026). POST /v1/packages/home
- Pay, software developer, Sacramento: median $141,030, 90th percentile $210,460, 7,410 employed (BLS May 2024). POST /v1/packages/pay
- Company jobs, Stripe: 734 open roles from its own career board. POST /v1/packages/jobs

## How we compare (Firecrawl facts read 11 Dec 2026 from their public pages)
Ahead: list price per 1,000 credits at 100,000 credits ($0.49 Starter vs $0.99 Firecrawl Standard monthly, $0.83 annual); a receipt on every reply; 0 credits on 5 of 5 error-status URLs in our run (Firecrawl's billing page: 1 credit for a returned 403/404 document); one-time $5 Project Pass; flat one-credit data packages.
Firecrawl ahead: stateful browser (Interact) and richer actions; webhooks (13+ events); SOC 2 Type II (renewal in progress), ZDR on Enterprise, SSO, public status page; 100 concurrent browsers on Scale vs 20 on ours; nine SDK languages; 1,000 free credits every month; 1 credit for a rendered page (ours 3) and +4 for JSON extraction (ours +150); cached copies, search, PII redaction, PDF layout parsing.
Not compared: pass rate, speed and cost per success head to head (not run). Not measured: login-protected pages, Cloudflare-challenged sites, crawls over 100 pages, concurrency under load. Of 61 URLs read keyless on 11 Dec 2026: 34 worked, 7 partly, 10 blocked by platform, 7 our bugs, 3 untestable.

## Pricing (USD)
| Plan | Price | Credits |
|---|---|---|
| Free trial | $0 once | 1,000 credits, no card |
| Project Pass | $5 once | 10,000 credits, 30 days |
| Starter | $49 a month | 100,000 credits a month |
| Growth | $199 a month | 500,000 credits a month |
| Scale | $359 a month | 1,000,000 credits a month |

Plain page 1 credit, rendered page 3, data package answer 1, CSS extraction free, AI schema extraction +150 on paid plans. Failed pages return their credits. No automatic overage.

## Quickstart
```
curl https://webscraper.apexflowlabs.com/v1/scrape -H "Content-Type: application/json" -d '{"url":"https://example.com","render":"never"}'
claude mcp add --transport http apex-scraper https://webscraper.apexflowlabs.com/v1/mcp
pip install apex-flow-web-scraper      # PyPI 0.13.2
npm install apex-flow-web-scraper      # npm 0.13.2
```

## Coming next (NOT live, no dates promised)
Actions parity (press, JavaScript execution), pagination and infinite scroll option, signed webhooks, OCR and tables in PDFs, typed extraction, web search provider chain, about 20 more data packages, render-required detection, signed receipts, status page, DPA and no-retention mode.

## Trust
Robots.txt obeyed on crawls and maps; robots result recorded in every receipt. No CAPTCHA solving, no proxy rotation, no disguised requests. Labelled Internet Archive fallback. No SOC 2, no SLA yet.

## FAQ
**What is Apex Flow Web Scraper?** A hosted API and MCP server that turns public web pages, PDFs and Word files into clean Markdown for developers and AI agents. It reads one page, a batch, or a whole site, and every reply carries a source receipt: content hash, final URL, HTTP status, robots.txt result and fetch time.

**How much does it cost?** You start with 1,000 free credits, once, with no card. After that it is $5 once for 10,000 credits that last 30 days, or $49, $199 or $359 a month for 100,000, 500,000 or 1,000,000 credits. A plain page costs 1 credit and a rendered JavaScript page costs 3. Failed pages return their credits, and there are no automatic overage charges.

**How does it compare with Firecrawl?** On list price a 100,000-credit plan is $49 here and $99 monthly ($83 annual) at Firecrawl, read from their pricing page on 11 December 2026. Firecrawl is ahead on a stateful browser, webhooks, SOC 2 Type II, SDK languages, concurrency at the top plan and a monthly free tier. We have not yet run both tools on the same URL set, so we publish no head-to-head speed or pass-rate claim. The full list, with dates, is in the How we compare section.

**Can my AI agent use it without signing up?** Yes for plain pages. The hosted MCP server at https://webscraper.apexflowlabs.com/v1/mcp lists 48 tools (checked 11 December 2026) and works without a key; the REST demo on this page reads 50 plain pages a day per visitor. JavaScript rendering, screenshots and extraction need a free key.

**Does it get past CAPTCHAs and bot walls?** No. It does not solve CAPTCHAs, rotate proxies or disguise requests. When a live site refuses, you can receive the most recent Internet Archive copy, labelled with its capture time. Of 61 public URLs we read keyless on 11 December 2026, 34 worked fully, 7 partly, 10 were blocked by the platform, 7 failed because of our own bugs and 3 were untestable.

**What counts as a credit?** A plain page is 1 credit. A page rendered in a browser, including screenshots, is 3. A data package answer is 1. CSS field extraction is free. AI schema extraction adds 150 credits per page on paid plans, which is more than Firecrawl's documented +4. The API reserves the maximum cost first and refunds what it does not use.

**What happens when I run out of credits?** Requests return an error with a link to buy more. Nothing is charged automatically.

**Can I cancel?** Yes. Open the dashboard, enter your API key and choose Manage billing. Stripe lets you cancel at the end of the paid period and download invoices. If you subscribed through Apple or Google Play, cancel in that store; the support page has the steps.

**Which features are not live yet?** Actions parity (press, JavaScript execution), pagination and infinite scroll as one option, webhooks, OCR and tables for PDFs, typed extraction, web search on a provider chain and about twenty more data packages are planned. They are listed under Coming next and are not available today.

Support: apexflowlabs@gmail.com, https://webscraper.apexflowlabs.com/support.html
