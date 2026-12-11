# Claims register (site v3, 2026-12-12)

Rule: a sentence on a public page needs a row here. Status: **true-today** (verified in a source file or measured on the live API, evidence path given), **after-deploy** (true only once the named release step is live and checked; page text must not say it earlier), **target** (a goal; never stated as fact on a page). Banned wording: "#1", "most comprehensive", "fastest", "best", "cheapest". Numbers not in this register must not be published. Competitor facts are dated and expire; re-read before each publish.

Evidence roots: SB = `F:/apex-work/scraper-comprehensive-20261211/vs-firecrawl/scoreboard_20261212.md` (run `apex-20261212-bigbox`, 2026-12-11, 100 URLs v1.0, one attempt, fresh, operator key, posted to the live hosted API); PM = `site/pricing.md`; PP = `F:/apex-work/scraper-competitors-20261212/PAIN_POINTS.md`; SRC = `F:/apex-work/scraper-competitors-20261212/SOURCES.md`; AP = `ADVANTAGE_PLAN.md` in the same folder; DO = `F:/apex-work/scraper-merge-20261212/DEPLOY_ORDER.md`.

## A. Apex pricing and plans (pages: pricing, plans)
| ID | Claim | Evidence path | Status |
|---|---|---|---|
| A01 | Plans: trial $0 once 1,000 credits (one per network); Pass $5 once 10,000 credits 30 days; Starter $49 100k; Growth $199 500k; Scale $359 1M | PM "Plans" | true-today |
| A02 | Per 1,000 plain pages: Pass $0.50, Starter $0.49, Growth $0.40, Scale $0.36 | PM "Effective price" (49/100k etc.) | true-today |
| A03 | Credit table: plain 1, rendered 3 (screenshots included), data package 1, CSS extraction 0 extra, AI schema extraction +150 paid plans only, non-empty map 1, saved-page search 0 | PM "Credit costs"; site/index.html FAQ | true-today |
| A04 | Failed scrapes return reserved credits; no automatic overage | PM | true-today |
| A05 | Limits: simultaneous scrapes 2/6/6/12/20; crawl caps 10/100/100/500/1000; batch 10 URLs | PM "Limits" (credit_balance shows 50 concurrent for the operator key; the published table is used on the page) | true-today (published table) |
| A06 | 5 of 5 error-status URLs (404, 403, 500, missing page, unresolvable host) charged 0 credits | SB per-URL u091-u095, apex run `results/apex-apex-20261212-bigbox/results.json` credits=0 | true-today (measured 2026-12-11) |
| A07 | 88 of 95 scored URLs passed; 98 credits charged; 1.11 credits per page that passed (98/88 = 1.1136) | SB Headline (pass 88/95, credits 98, 1.114); 5 informational URLs excluded | true-today (measured; operator key, may differ for other keys) |
| A08 | The 7 failures: 2 blocked (apnews, congress.gov), 2 PDFs over 100 pages, 1 wrong content (theguardian), 1 empty feed (sitemaps.org), 1 needs_render | SB "Failure classes" and per-URL table | true-today |
| A09 | One empty JavaScript page (u015, quotes.toscrape.com/js-delayed) was charged 3 credits | SB u015 cr=3 (apex_run.log) | true-today |
| A10 | Empty reads and render_required replies charged 0 credits | AP P14; DO step 1 | after-deploy (step 1) |
| A11 | Free cost estimate endpoint, per-request max_credits, per-key spend caps, alerts | AP P03b, P07 | target |
| A12 | Free monthly allowance (3,000 to 10,000 credits) | AP section 2 | target |
| A13 | Credits per successful page lower than Firecrawl | SB shows Firecrawl 5.058, but its run had 7 quota_or_rate_limit failures and a 356-credit PDF row, and ran through an MCP hop | **withheld** (not like-for-like; not published) |
| A14 | Any head-to-head pass-rate or latency claim vs Firecrawl | SB (Firecrawl 86/95 with 7 quota errors; p50 via MCP hop) | **withheld**; HONESTY_RULES.md rule 3 and gate table |

## B. Competitor facts on plans page (dated; re-read before publish)
| ID | Claim | Evidence | Status |
|---|---|---|---|
| B01 | Firecrawl list: Hobby $19 / 5,000 credits ($3.80 per 1k); Standard $99 / 100k ($0.99); Growth $399 / 500k ($0.80); Scale $749 / 1M ($0.75); free 1,000/month; concurrency 5/25/50/100 | PM "Compared with Firecrawl" (read 2026-11-13), site/index.html compare block (read 2026-12-11), AP FF1/FF2 | true-today (dated vendor fact) |
| B02 | Firecrawl bills 1 credit for a page that returns 403/404 | https://docs.firecrawl.dev/billing read 2026-12-11 (AP table); PM | true-today (dated vendor fact) |
| B03 | Firecrawl has SOC 2 Type II (renewal in progress per its page), more SDK languages, stateful browser, larger data catalogue | AP section 3; STRENGTHS.md; HONESTY_RULES.md | true-today (dated vendor fact) |
| B04 | Competitor price lines on switch pages: ScrapingBee $0.10/1k on $99 plan; ScraperAPI $0.15/1k on $149 plan and $49/100k entry; Scrapfly $0.15/1k on $30 plan; Zyte plain HTTP $0.06 to $1.27 per 1k; Bright Data $1.50 per 1k records | site/scrapingbee-alternative.md, scraperapi-alternative.md, scrapfly-alternative.md (read 2026-11-13); STRENGTHS.md (Zyte, Bright Data, read 2026-12) | true-today (dated vendor facts). Note: AP lists ScrapingBee Startup $0.099/1k and ScraperAPI Startup $0.149/1k, consistent with the above. |

## C. Switch pages: documented pains (page text paraphrases; counts are G2 AI-tagged theme counts)
| ID | Claim (page) | Evidence | Status |
|---|---|---|---|
| C01 | Firecrawl: credits run out 284, subscription expensive 273, cost differs 160, free tier small 116, wants PAYG 93 (G2, 1,891 reviews) | PP rows P01, P02a, P03a, P04, P05; https://www.g2.com/products/firecrawl/reviews | true-today (read 2026-11/12) |
| C02 | Firecrawl MCP local install issues #18, #36, #133 | PP P21a; GitHub URLs in PP | true-today |
| C03 | Apify: high usage costs 85, unpredictable run cost 71, learning curve 84, unreliable Actors 60, dashboard 54; praise: ease 170, Actor range 155 (G2, 744) | PP P02a, P03a, P24, P12, P25; STRENGTHS.md | true-today |
| C04 | Bright Data: errors 8, dashboard 7, expensive 6, cost differs 5; support praise 69; MCP issue #126 (G2 356) | PP P12, P25, P02a, P03a, P33; STRENGTHS.md | true-today |
| C05 | Zyte: expensive at scale 8, unpredictable usage 5, dashboard 5, failure reasons 3; strengths 16/16 (G2 122) | PP P02a, P03a, P25, P26; STRENGTHS.md | true-today |
| C06 | Oxylabs: expensive small teams 73, learning curve 22+19, plans inflexible 16, dashboard 16; strengths 111/91/70 (G2 425) | PP P02a/P24/P05/P25; STRENGTHS.md | true-today |
| C07 | ScraperAPI multipliers and pause-without-auto-upgrade (secondary: Toolradar) | PP P09, P10 | true-today (secondary source, flagged on page) |
| C08 | ScrapingBee JS rendering 5 credits (vendor); stealth 75 (secondary, Prospeo, flagged) | site/scrapingbee-alternative.md; PP P09 | true-today (secondary flagged) |
| C09 | Scrapfly screenshot 60, Pro overage $3.50 per 10k (Toolradar, verified 2026-12-10); JS 5 / 25 with residential (vendor, 2026-11-13) | PP P09, P10, P27; site/scrapfly-alternative.md | true-today |
| C10 | "What Apex does today" cells: flat credit table, one-time Pass, no overage, 0 credits on error pages, hosted MCP URL, receipt on every reply | A01-A06; site/index.html FAQ (receipt, MCP) | true-today |
| C11 | "A new dashboard is in preview; no claim until it is live" | section F | true-today (wording only) |
| C12 | Apex lacks proxies, CAPTCHA solving; trial is once not monthly; no concurrency lead; agent pay-per-call not live | AP sections 2-3; PP P33 | true-today |

## D. Status page (status.html, status-live.js)
| ID | Claim | Evidence | Status |
|---|---|---|---|
| D01 | `GET /api/status` returns `{"ok":true,"checkout":true,"version":"0.13.2"}` after a DB `SELECT 1` | live curl 2026-12-11 (HTTP 200); `src/rainbo_scrape/hosted.py` lines 192-195 | true-today (live-measured) |
| D02 | `/health` on the site is a 404 (the real health route is /api/status) | live curl 2026-12-11 | true-today |
| D03 | No uptime percentage, incident history or SLA published; history box reads status.json and shows "Unmonitored" unless an external monitor writes numbers there | `site/status.json` (state unmonitored, updated 2026-12-04) | true-today |

## E. Security and enterprise (security.html, enterprise.html)
| ID | Claim | Evidence | Status |
|---|---|---|---|
| E01 | No SOC 2 report, no certification, no ZDR flag, no SLA, no SSO, no DPA template published | HONESTY_RULES.md rule 6; old security.html; AP P32 (ZDR/DPA to build) | true-today |
| E02 | API keys hashed; trial stores no email; card data with Stripe; dashboard key in tab memory | old security.html; privacy.html | true-today |
| E03 | Crawls and maps obey robots.txt and crawl-delay; named single page read on request with robots result in receipt; no CAPTCHA/proxy/disguise | PM "Limits"; switch-from-firecrawl.html | true-today (strict RFC 9309 default is after-deploy step 2) |
| E04 | Sub-processors: Vercel, DigitalOcean, Stripe, DeepSeek/OpenRouter (paid extraction only), Brave (when enabled) | old security.html; privacy.html | true-today |
| E05 | Source under BSL 1.1, change date 2030-12-04 to Apache-2.0 | `LICENSE` | true-today |
| E06 | Declared crawler user agent and a public bot page with opt-out | source default `RAINBO-Scrape/0.7 (+https://webscraper.apexflowlabs.com)` in settings.py; live UA and bot page not verified | **not published** (target until verified on the box) |
| E07 | ZDR on every paid plan, SOC 2 path | AP P32 | target |

## F. Dashboard (dashboard.html/.css/.js/.md)
| ID | Claim | Evidence | Status |
|---|---|---|---|
| F01 | v2 dashboard replaces the old one; calls only existing routes (/api/account, /api/portal, /api/trial, /api/claim, /api/status, /v1/*, /v2/search/status) | `F:/apex-work/scraper-site-v2-20261212/dashboard/dashboard.js` | true-today (file merged; routes /v1/packages, /v1/webhooks/deliveries, /v1/monitor depend on the box deploy: after-deploy steps 3-4 for webhooks and packages) |

## G. Changelog (changelog.html, changelog.xml)
| ID | Claim | Evidence | Status |
|---|---|---|---|
| G01 | Step 1 render_required, keyless tier, 0 credits | DO step 1; AP P14 | after-deploy |
| G02 | Step 2 strict robots (RFC 9309 default, `blocked_by_robots`), platform notices | DO step 2; MERGE_REPORT decision 2 | after-deploy |
| G03 | Step 3 actions, signed webhooks with redelivery, typed extraction, pagination and scroll_until_stable, PDF OCR | DO step 3; tree commits | after-deploy (browser-bound parts unverified until live) |
| G04 | Step 4: **19** new open-data packages at 1 credit each, with receipts | DO step 4 ("open-data packages (19)"); `opendata_packages.SPECS` has 19 entries; `tests/fixtures/opendata` | after-deploy |
| G05 | The brief said 24 packages; the tree has 19 new (26 with the 7 existing) | DO, SPECS count, AP "7 live flat-price packages" | **discrepancy**: page says 19; change only if the owner confirms a different count |

## H. Banned or unverified (never on a page)
"#1", "most comprehensive", "fastest", "best", "cheapest"; any claim that Apex passes more pages or is faster than Firecrawl; SOC 2; uptime percentage; "98 percent" success target; estimate endpoint; search price line; monthly free credits; ZDR; 40 quickstarts; SDK counts for Apex beyond what docs show.
