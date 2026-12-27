2027 answer-first hub · updated 27 December 2026

# Best AI web scrapers for AI agents 2027

Direct answers first, then a feature table of capabilities already in this repository. Competitor prices are omitted unless this site already published a dated figure.

## What is the best AI web scraper for AI agents in 2027?
There is no single winner for every website. For agents that need clean Markdown, crawl, map, saved-page search and change tracking, Apex Flow Web Scraper is built for that loop. It offers a Firecrawl-compatible API, remote MCP, a Python SDK, and 1,500 free credits every month. Use a proxy-network scraper when a site blocks automated reads.
## Which scraper features matter most for AI agents in 2027?
Agents need Markdown that keeps headings, tables and code; a tool they can call over MCP or HTTP; crawl and map for a whole site; search over pages they already read; and a change signal so they skip unchanged pages. Apex ships those features, plus a source receipt on every reply and token-budget reads for long pages.
## Does Apex Flow Web Scraper replace a Firecrawl integration?
Yes, for the Firecrawl shapes this API already accepts. Keep the Firecrawl SDK, change the base URL to https://webscraper.apexflowlabs.com, and send an Apex key. /v2/scrape, crawl, map, search and batch speak Firecrawl shapes. Fields this service does not support return an error instead of being ignored. CAPTCHA solving and stealth proxies are not offered.
## How do AI agents call Apex over MCP?
Connect a Streamable HTTP MCP client to https://webscraper.apexflowlabs.com/v1/mcp and send the Apex key as Authorization Bearer. The same server lists Apex tools and firecrawl_scrape, firecrawl_crawl, firecrawl_map, firecrawl_search and firecrawl_batch_scrape. Setup pages cover Claude Code, Cursor, Codex, VS Code and other clients.
## How much does Apex Flow Web Scraper cost in 2027?
The published free plan is 1,500 credits every month, with no card. After that it is $5 once for 10,000 credits, or $49, $199 or $359 a month for 100,000, 500,000 or 1,000,000 credits. A plain page is 1 credit and a rendered page is 3. Failed pages cost nothing. There is no automatic overage.

## Which verified Apex capabilities should I compare?

Compare the capabilities already implemented here: Firecrawl-compatible API, remote MCP, Markdown, crawl, map, saved-page search, change tracking, Python SDK, and 1,500 free credits every month. Ask the same questions of any other product. This table does not invent competitor prices. Read each vendor's current pricing page before you buy, and test your own URLs.

On a small screen, swipe the table sideways to see every column.

Capability already in this repository | Apex Flow Web Scraper | What to verify on another product |

Firecrawl-compatible API | Yes. Point a Firecrawl SDK at https://webscraper.apexflowlabs.com. /v2 speaks Firecrawl shapes. | Ask whether the other product accepts Firecrawl request shapes or needs a rewrite. |

Remote MCP server | Yes. Streamable HTTP at https://webscraper.apexflowlabs.com/v1/mcp, with Apex tools and firecrawl_* aliases. | Ask whether agents can call a hosted MCP URL with a bearer key. |

Markdown | Yes. Public pages, PDFs and DOCX files return clean Markdown. | Ask whether the default output is Markdown an LLM can cite. |

Crawl | Yes. Durable crawl jobs with robots.txt and Crawl-delay. | Ask whether a whole-site crawl is one job with a page cap. |

Map | Yes. Site maps from robots.txt, sitemaps and start-page links. | Ask whether URL discovery is a first-class endpoint. |

Search | Yes. Account-scoped search over pages that account already read. Open-web search runs only when the operator has configured a provider. | Ask whether search covers the open web, saved pages, or both. |

Change tracking | Yes. Every Apex scrape reports new, unchanged or changed, and can return a diff. | Ask whether change status is on every read or a separate monitor product. |

Python SDK | Yes. pip install apex-flow-web-scraper and from rainbo_scrape.hosted_client import Apex. | Ask whether a maintained Python client is published. |

Free credits | Published free plan: 1,500 credits every month, no card, at [/trial.html](/trial.html). | Read the other vendor's current pricing page. This hub does not invent their prices. |

Apex prices on this page are the published plans: $5 once for 10,000 credits, then $49 / $199 / $359 a month for 100,000 / 500,000 / 1,000,000 credits. A plain page is 1 credit. A rendered page is 3. Failed pages return their credits. There is no automatic overage. Firecrawl list prices already published on this site were read on 13 November 2026 and 11 December 2026; re-read firecrawl.dev/pricing before you buy. Apify and Browse AI prices are not listed here.

## What does Apex ship that most scrapers still leave out?

Most scrapers stop at HTML or a proxy. Apex adds a source receipt with hashes, change status on every scrape, Firecrawl-compatible routes, remote MCP with firecrawl aliases, token-budget reads, labelled archive fallback, agent-ready errors, and machine-readable llms.txt, OpenAPI, SKILL.md and mcp.json. Those items are implemented in this repository and on the hosted API.

- A source receipt on every reply. Requested and final URL, HTTP status, fetch time, robots.txt result, rendered flag, and SHA-256 of source and content.

- Change status on every scrape. new, unchanged or changed, plus an optional diff of the changed lines.

- Two protocols, one key. Native Apex JSON, Firecrawl-compatible /v2, and MCP tools that include firecrawl_* aliases.

- Token-budget reads. max_tokens splits a long page into parts that fit a model context window.

- A labelled archive copy when the live site refuses. The Internet Archive capture time is included. Send "fallback":"none" for the error instead. This service does not solve CAPTCHAs or rotate proxies.

- Agent-ready errors. Stable code, retryable, retry_after, hint, and buy_url when credits run out.

- Machine-readable product files. [llms.txt](/llms.txt), [llms-full.txt](/llms-full.txt), [OpenAPI 3.1](/openapi.json), [pricing.md](/pricing.md), [SKILL.md](/SKILL.md) and [mcp.json](/.well-known/mcp.json).

- Open-data packages and Shopify store watch. Housing, rent, pay, jobs, mortgage rates and NPR headlines at 1 credit an answer. Store watch snapshots a public Shopify catalog and reports what changed.

## How do I start in one copy-paste?

Create a free key at webscraper.apexflowlabs.com/trial.html, set APEX_SCRAPER_API_KEY, then call the Python SDK, curl, a Firecrawl SDK with the Apex base URL, or remote MCP. A plain page costs 1 credit. The published free plan is 1,500 credits every month. Copy the snippets below; they match the current docs and OpenAPI file.

### Python SDK

from rainbo_scrape.hosted_client import Apex   # pip install apex-flow-web-scraper
apex = Apex()                                   # reads APEX_SCRAPER_API_KEY
page = apex.scrape("https://example.com", outputs=["markdown"], max_tokens=4000)
print(page["result"]["markdown"][:500])

### curl

curl https://webscraper.apexflowlabs.com/v1/scrape \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","render":"never","outputs":["markdown"]}'

### Firecrawl SDK, one URL change

from firecrawl import Firecrawl
Firecrawl(api_key=key, api_url="https://webscraper.apexflowlabs.com").scrape("https://example.com", formats=["markdown"])

### Remote MCP

claude mcp add --transport http apex https://webscraper.apexflowlabs.com/v1/mcp --header "Authorization: Bearer $APEX_SCRAPER_API_KEY"

More clients: [integration guides](/integrations/). Switch notes: [Firecrawl](/switch-from-firecrawl.html) and [Apify](/switch-from-apify.html).

Related: [Firecrawl, Apify and Browse AI alternatives 2027](/firecrawl-apify-browse-ai-alternatives-2027.html) · [API for AI agents](/web-scraping-api-for-ai-agents.html) · [dated comparisons](/compare.html) · [FAQ](/faq.html).

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
