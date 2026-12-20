[Integrations](/integrations/) / Any language or tool

# Web scraping for REST API: curl, Python, Node.

No SDK needed. One POST returns a page as Markdown. Your assistant gets 27 tools for reading pages as clean Markdown, crawling sites, tracking changes and searching what it has read.

-
### Get a key
1,500 free credits every month, no card, no email. [Open the free trial](/trial.html), save the key, and put it in an environment variable named APEX_SCRAPER_API_KEY.

-
### curlCopy
curl https://webscraper.apexflowlabs.com/v1/scrape \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","render":"never"}'
-
### PythonCopy
import os, requests

r = requests.post("https://webscraper.apexflowlabs.com/v1/scrape",
    headers={"Authorization": f"Bearer {os.environ['APEX_SCRAPER_API_KEY']}"},
    json={"url": "https://example.com", "render": "never"}, timeout=60)
print(r.json()["result"]["markdown"])
-
### Node 18+Copy
const r = await fetch('https://webscraper.apexflowlabs.com/v1/scrape', {
  method: 'POST',
  headers: { Authorization: `Bearer ${process.env.APEX_SCRAPER_API_KEY}`, 'Content-Type': 'application/json' },
  body: JSON.stringify({ url: 'https://example.com', render: 'never' }),
});
console.log((await r.json()).result.markdown);

-
### Try it
- Read https://example.com/pricing and list the plans as a table.
- Map docs.example.com, then read the five pages about authentication.
- Check these three pages again and show me only what changed.
- What has the house price trend been in Sacramento, CA over five years?

Use "render":"auto" only for pages that need JavaScript: a rendered page costs 3 credits instead of 1.

Setup follows [our API reference](https://webscraper.apexflowlabs.com/docs.html).

## What your assistant can do

Tool | What it does |
scrape_page | Read one page as clean Markdown, with a source receipt and what changed since your last read. |
scrape_batch | Read up to ten pages in parallel. |
check_changes | Re-read pages and get back only the lines that changed. |
map_site | List a site's pages from its sitemaps. |
crawl_site | Start a background crawl of one site's own pages. |
crawl_status | Read a crawl's progress and its pages as Markdown. |
web_search | Search the web and return links, titles and snippets. |
search_saved | Search the pages your account has already read. No credits. |
house_prices | House price index and trend for a US metro, from federal housing data. |
home_report | House price trend, rent by bedroom count and mortgage rates for a US metro, in one answer. |
rent_prices | Monthly rent for a studio to a 4-bedroom in any US metro or county. |
job_pay | Pay for a job in a US metro: median, mean and 10th to 90th percentile. |
company_jobs | A company's open jobs from its own public job board, with pay where published. |
mortgage_rates | This week's 30- and 15-year fixed mortgage rates. |
npr_news | Latest NPR headlines for a topic, with links. |
track_store | Snapshot a Shopify store's public catalog and report what changed. |
rising_products | Rank a tracked store's products by recent change signals. |
tracked_stores | List the stores your account tracks. No credits. |
credit_balance | Remaining credits, plan, limits and where to add more. |

## QuestionsWhat does it cost?
A plain page is 1 credit and a rendered page is 3. The free plan is 1,500 credits every month, with no card. After that it is $5 once for 10,000 credits or $49 a month for 100,000. Failed pages return their credits and there are no automatic overage charges.Where do I get the key?
At webscraper.apexflowlabs.com/trial.html. The key is shown once in your browser, so save it in a password manager and put it in an environment variable or your tool's secret store.What will it not do?
It does not solve CAPTCHAs, rotate proxies or disguise requests. Crawls obey robots.txt and Crawl-delay. A page that refuses a live read comes back as a dated Internet Archive copy, labelled as such.

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)

## Other ways to connect
[Claude Code](/integrations/claude-code.html)[Claude Desktop](/integrations/claude-desktop.html)[Cursor](/integrations/cursor.html)[VS Code and GitHub Copilot](/integrations/vs-code.html)[Windsurf (Devin Local)](/integrations/windsurf.html)[Cline](/integrations/cline.html)[Codex CLI](/integrations/codex.html)[Gemini CLI](/integrations/gemini-cli.html)[Zed](/integrations/zed.html)[LM Studio](/integrations/lm-studio.html)[Roo Code](/integrations/roo-code.html)[Warp](/integrations/warp.html)[Claude API](/integrations/claude-api.html)[OpenAI Responses API](/integrations/openai-responses.html)[OpenAI Agents SDK](/integrations/openai-agents.html)[LangChain and LangGraph](/integrations/langchain.html)[Vercel AI SDK](/integrations/vercel-ai-sdk.html)[Pydantic AI](/integrations/pydantic-ai.html)[Google Agent Development Kit](/integrations/google-adk.html)[Mastra](/integrations/mastra.html)[OpenAPI: custom GPTs, Postman and API tools](/integrations/openapi.html)[n8n, Make and Zapier](/integrations/automation.html)[Agent skill file](/integrations/agent-skill.html)
Apex Flow Web Scraper, by Apex Flow Labs.[Integrations](/integrations/)[Docs](/docs.html)[Compare](/compare.html)[Terms](/terms.html)[Privacy](/privacy.html)

## Explore the Apex Flow network
Find your next store, studio, or tool from Apex Flow Labs.

Follow Apex Flow Labs[YouTube](https://www.youtube.com/@apexflowlabs)[Facebook](https://www.facebook.com/718185281388990)[Instagram](https://www.instagram.com/apexflowlabz/)[Pinterest](https://www.pinterest.com/apexflowlabz/)
