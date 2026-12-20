For AI agents · updated 4 December 2026

# The web scraping API built for AI agents

Agents need four things from a scraper: Markdown that keeps tables, headings and code; a tool they can call over MCP; costs that can't run away; and honest errors. Apex Flow Web Scraper is designed around exactly those.

## What an agent gets

- Clean Markdown with GFM tables, fenced code with language, absolute links, and no nav or cookie banners: 92 of 94 fidelity checks passed in our published test.

- One MCP address, 27 tools: scrape_page, scrape_batch, crawl_site, map_site, check_changes, search_saved, web_search, credit_balance and data tools.

- Context-aware reads: max_tokens returns a page in parts that fit your budget.

- Predictable cost: 1 credit per plain page, failures refunded, no overage, and credit_balance is free.

- Machine-readable everything: [llms.txt](/llms.txt), [llms-full.txt](/llms-full.txt), [OpenAPI 3.1](/openapi.json), [pricing.md](/pricing.md), [SKILL.md](/SKILL.md), [mcp.json](/.well-known/mcp.json).

- Untrusted-content safety: page text is returned as data, and every error says whether to retry.

## Connect in one line
claude mcp add --transport http apex https://webscraper.apexflowlabs.com/v1/mcp --header "Authorization: Bearer $APEX_SCRAPER_API_KEY"

Other clients: [24 setup guides](/integrations/). Coming from Firecrawl? [Change one URL](/migrate-from-firecrawl.html). Comparing? [Apex vs Firecrawl](/apex-vs-firecrawl.html).

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
