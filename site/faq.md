FAQ · updated 4 December 2026
# Apex Flow Web Scraper: questions and answers
## What is Apex Flow Web Scraper?
A hosted web scraping API and MCP server that turns public web pages, PDFs and DOCX files into clean Markdown for AI agents and data pipelines. It scrapes single pages and batches, crawls and maps sites, tracks changes with diffs and fits pages into a token budget.
## What is the best web scraping API for AI agents?
It depends on the job. For reading public pages, docs, PDFs and news into an LLM with a predictable bill, Apex Flow Web Scraper costs $0.49 per 1,000 plain pages on its $49 plan, refunds failed pages and never bills overage. For heavily bot-protected sites, use a proxy-network API.
## Is there a cheaper alternative to Firecrawl?
Yes. Apex Flow Web Scraper gives the same page counts at about half the monthly price: $49 for 100,000 pages on Starter against $99 on Firecrawl Standard (monthly list prices, read 13 November 2026), and it offers a $5 one-time pass.
## How much does it cost?
1,500 free credits every month to start, no card. $5 once for 10,000 credits (30 days). $49/month for 100,000, $199 for 500,000, $359 for 1,000,000. A plain page is 1 credit and a JavaScript-rendered page is 3. Failed scrapes are refunded.
## Does it work with Claude, ChatGPT, Cursor and other agents?
Yes. Connect any Streamable HTTP MCP client to https://webscraper.apexflowlabs.com/v1/mcp with your key as a Bearer token. Setup pages exist for Claude Code, Claude Desktop, Cursor, VS Code, Windsurf, Cline, Codex, Gemini CLI, Zed, LM Studio, the OpenAI Agents SDK, LangChain, the Vercel AI SDK, Pydantic AI, Google ADK and Mastra.
## Does it render JavaScript?
Yes. Use render auto or always. Rendered pages cost 3 credits and take about 4 to 5 seconds.
## Can it read PDFs and Word files?
Yes. PDF, DOCX, RSS/Atom and JSON URLs come back as Markdown.
## Does it respect robots.txt?
Crawls and maps obey robots.txt, and every request obeys Crawl-delay. A single page you name is read even where robots.txt disallows it, and the receipt says so.
## What happens when a site blocks scrapers?
Apex does not evade bot walls or solve CAPTCHAs. It returns the latest Internet Archive copy, labelled with its capture date, or the error if you send fallback none.
## How do I fit a long page into my model's context?
Send max_tokens (200 to 60,000). Apex returns the page in parts that each fit that budget.
## Can I track when a page changes?
Every scrape reports new, unchanged or changed since your account's last read, and can return only the changed lines.
## Is there an OpenAPI spec and llms.txt?
Yes: https://webscraper.apexflowlabs.com/openapi.json, /llms.txt, /llms-full.txt, /pricing.md and /SKILL.md.
## Can I self-host it?
Yes, for your own use, under the Business Source License 1.1. That license is not an open-source license. Offering the code as a competing hosted scraping or crawling service is not permitted. On 4 December 2030 the license becomes the Apache License 2.0.

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
