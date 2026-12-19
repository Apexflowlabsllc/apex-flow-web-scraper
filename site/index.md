# Apex Flow Web Scraper: read the public web, keep the receipt

Hosted web scraper API and MCP server. Public pages, PDFs and Word files in, clean Markdown out. Every reply carries a source receipt (content hash, final URL, status, robots.txt result, fetch time). Keyless plain-page reads and keyless MCP. Failed pages cost nothing. Page dated 2026-12-19.

## Measured, with the misses (19 Dec 2026)
19 December 2026, our own run on the live hosted API: 100-URL set v1.0, 95 scored, one attempt per URL, cache off. 92 of 95 read correctly (96.8%). Median 0.87 s per page, 95th percentile 6.9 s. 100 credits charged, 1.09 per page that passed. The 3 misses: 2 news sites that refused automated reads and 1 page whose content appears only after a long script delay. Sites that refuse, and the Internet Archive fallback, can take 10 to 25 seconds. We publish no head-to-head pass rate or speed against any vendor. Older benchmark (5 Nov 2026): 92 of 94 fidelity checks, 26 of 30 URLs, 1.45 s median per URL.

## How it works
1. Get a key: free access opens in your browser, 1,500 credits every month, no card. Plain pages also work with no key.
2. Send a URL: POST /v1/scrape, or add https://webscraper.apexflowlabs.com/v1/mcp to your assistant.
3. Use the Markdown, chunks or named fields, plus a receipt. Failed pages return their credits.

## What it reads
Web pages (plain 1 credit, rendered and screenshots 3; batch, crawl, site map, change tracking), PDF and Word files (PDFs over 100 pages are not read yet), data packages, and 24 integrations (https://webscraper.apexflowlabs.com/integrations/).

## Data packages (real calls, 9 Dec 2026)
- Housing, Sacramento CA: FHFA house price index 407.34 (2026-Q3), +12.6% over 5 years, 1-bedroom rent $1,832 (HUD FY2026), 30-year mortgage rate 7.21% (Freddie Mac, week of 3 Dec 2026). POST /v1/packages/home
- Pay, software developer, Sacramento: median $141,030, 90th percentile $210,460, 7,410 employed (BLS May 2024). POST /v1/packages/pay
- Company jobs, Stripe: 734 open roles from its own career board. POST /v1/packages/jobs

## How we compare (Firecrawl facts read 11 Dec 2026 from their public pages)
List price for 100,000 credits: $49 a month here, $99 Firecrawl Standard. Firecrawl bills 1 credit for a returned 403 or 404; we charged 0 on 5 of 5 error pages. Firecrawl is ahead on a stateful browser, SOC 2 Type II (renewal in progress), more SDK languages and a monthly free tier. We have no proxies and no CAPTCHA solving. We publish no head-to-head pass rate or speed. Full lists: /compare.html. Switch guides: /switch.html (Firecrawl, Apify, Bright Data, ScrapingBee, ScraperAPI, Scrapfly, Zyte, Oxylabs).

## Pricing (USD)
| Plan | Price | Credits |
|---|---|---|
| Free trial | $0 once | 1,500 credits every month, no card |
| Project Pass | $5 once | 10,000 credits, 30 days |
| Starter | $49 a month | 100,000 credits a month |
| Growth | $199 a month | 500,000 credits a month |
| Scale | $359 a month | 1,000,000 credits a month |

Plain page 1 credit, rendered page 3, data package answer 1, CSS extraction free, AI schema extraction +150 on paid plans. Failed pages return their credits. No automatic overage.

## Quickstart
```
curl https://webscraper.apexflowlabs.com/v1/scrape -H "Content-Type: application/json" -d '{"url":"https://example.com","render":"never"}'
claude mcp add --transport http apex-scraper https://webscraper.apexflowlabs.com/v1/mcp
```

## Build, Protect & Grow with Apex Flow
Four other Apex Flow products, each on its own site.
- [Apex Flow Digital](https://digital.apexflowlabs.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=digital): Custom websites & 24/7 AI Front Desk
- [Apex Flow Shield](https://shield.apexflowlabs.com/scan/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=shield): Free website security scan & hardening
- [Apex Flow AI Video](https://apexflowaivideogenerator.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=ai): AI social & UGC video ads
- [Apex Flow Pulse](https://pulse.apexflowlabs.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=pulse): AI search visibility tracking

## More pages
Pricing: /pricing.html. Plans: /plans.html. Compare: /compare.html. Status: /status.html (no uptime percentage or SLA published). Changelog: /changelog.html. Security: /security.html. Enterprise: /enterprise.html. Dashboard: /dashboard.html.

## Trust
Robots.txt obeyed on crawls and maps; the robots result is recorded in every receipt. No CAPTCHA solving, no proxy rotation, no disguised requests. Labelled Internet Archive fallback. No SOC 2, no SLA yet.

## FAQ
**What is Apex Flow Web Scraper?** A hosted API and MCP server that turns public web pages, PDFs and Word files into clean Markdown for developers and AI agents. It reads one page, a batch, or a whole site, and every reply carries a source receipt: content hash, final URL, HTTP status, robots.txt result and fetch time.

**How much does it cost?** You start with 1,500 free credits every month, once, with no card. After that it is $5 once for 10,000 credits that last 30 days, or $49, $199 or $359 a month for 100,000, 500,000 or 1,000,000 credits. A plain page costs 1 credit and a rendered JavaScript page costs 3. Failed pages return their credits, and there are no automatic overage charges.

**How does it compare with Firecrawl?** On list price a 100,000-credit plan is $49 here and $99 monthly ($83 annual) at Firecrawl, read from their pricing page on 11 December 2026. Firecrawl is ahead on a stateful browser, webhooks, SOC 2 Type II, SDK languages, concurrency at the top plan and a monthly free tier. We publish no head-to-head speed or pass-rate claim. The full list, with dates, is in the How we compare section.

**Can my AI agent use it without signing up?** Yes for plain pages. The hosted MCP server at https://webscraper.apexflowlabs.com/v1/mcp works without a key; the REST demo on this page reads 50 plain pages a day per visitor. JavaScript rendering, screenshots and extraction need a free key.

**Does it get past CAPTCHAs and bot walls?** No. It does not solve CAPTCHAs, rotate proxies or disguise requests. When a live site refuses, you can receive the most recent Internet Archive copy, labelled with its capture time. A page rendered in a browser, including screenshots, is 3. A data package answer is 1. CSS field extraction is free. AI schema extraction adds 150 credits per page on paid plans, which is more than Firecrawl's documented +4. The API reserves the maximum cost first and refunds what it does not use.

**What happens when I run out of credits?** Requests return an error with a link to buy more. Nothing is charged automatically.

**Can I cancel?** Yes. Open the dashboard, enter your API key and choose Manage billing. Stripe lets you cancel at the end of the paid period and download invoices. If you subscribed through Apple or Google Play, cancel in that store; the support page has the steps.
