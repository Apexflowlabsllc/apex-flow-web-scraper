Changelog
Changelog

# Changelog

RSS: [/changelog.xml](/changelog.xml). Entries describe source that is merged. A release step goes live only after it is deployed and checked on the live API; do not read an entry as a deploy log.

## 12 December 2026: release steps 1 to 4

Four steps, each its own release, in this order.

## Step 1: render_required

- On the keyless tier, a page whose content only appears after JavaScript runs returns a clear `render_required` reply at 0 credits instead of a thin 200, so you can retry with rendering (3 credits).
- Additive: no existing reply changes shape.

## Step 2: strict robots and platform notices

- Robots.txt handling follows RFC 9309 by default. The earlier operator override is off; the refusal code is renamed from `robots_denied` to `blocked_by_robots`.
- Platform notices: for sites that block automated reads, the reply says so and points to an official API or a labelled archive copy where one exists. We still do not evade blocks.

## Step 3: actions, webhooks, typed extraction, pagination, OCR

- Browser actions on scrape.
- Signed webhooks for crawl and batch events, with redelivery.
- Typed extraction against a JSON schema.
- Pagination and `scroll_until_stable` for infinite pages.
- PDF text extraction with OCR for scanned pages. Browser-bound pieces are verified on the live box after deploy, not before.

## Step 4: 19 open-data packages

- 19 new packages at 1 credit each, each reply with source URLs, licence and fetch time: SEC EDGAR (company lookup, filings, annual facts, insider forms), USGS earthquakes, National Weather Service alerts and forecasts, openFDA (recalls, drug labels, adverse events), World Bank indicators, Crossref papers, Wikidata entities, ECB exchange rates, US Treasury (rates, debt, exchange), USAspending agency totals and BLS economic series.
- `GET /v1/packages` lists them next to the seven existing packages.

Not part of these four steps: platform connectors and bring-your-own platform keys (step 5), a cost estimate endpoint, per-key spend caps and a monthly free allowance.

## 4 December 2026

- Source-available Business Source License 1.1 replaces MIT.
- Firecrawl-compatible /v1 and /v2 for scrape, crawl, map, batch and search. Unsupported fields return an error.
- Web search, cheaper schema extraction (proposed, not a published price change), browser actions, crawl webhooks and monitors.
- Machine-readable site files: robots.txt names AI crawlers, sitemap lastmod dates, llms-full.txt, /.well-known/mcp.json, /SKILL.md, and Markdown mirrors.

## 22 November 2026

Product version 0.13.0 listed in the MCP registry.

## 6 November 2026

Hosted launch of the public API.

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
