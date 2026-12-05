import json, html, pathlib
BASE="https://webscraper.apexflowlabs.com"
NAV='''<nav aria-label="Primary"><a href="/">APEX FLOW WEB SCRAPER</a><span class="desktop-nav"><a href="/dashboard.html">Dashboard →</a></span><details class="mobile-nav"><summary>Menu</summary><div class="mobile-nav-links"><a href="/#features">Features</a><a href="/docs.html">Docs</a><a href="/integrations/">Integrations</a><a href="/compare.html">Compare</a><a href="/#pricing">Pricing</a><a href="/faq.html">FAQ</a><a href="/dashboard.html">Dashboard</a></div></details></nav>'''
HERE = pathlib.Path(__file__).resolve().parent
SITE = HERE.parent / "site"
ORG=(SITE / "jsonld/organization.json").read_text().strip()
APP=(SITE / "jsonld/software-application.json").read_text().strip()
def faq_ld(qas): return json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qas]})
def page(slug,title,desc,body,extra_ld=()):
    url=f"{BASE}/{slug}"
    lds="".join(f'<script type="application/ld+json">{x}</script>\n' for x in (ORG,APP,*extra_ld))
    t=html.escape(title); d=html.escape(desc)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title><meta name="description" content="{d}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="/app.css"><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="text/markdown" href="{url.replace('.html','.md')}"><link rel="service-desc" type="application/vnd.oai.openapi+json" href="/openapi.json">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{url}"><meta property="og:type" content="article"><meta property="og:image" content="{BASE}/assets/og-scraper-2026-11-22.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{BASE}/assets/og-scraper-2026-11-22.jpg">
<meta property="article:modified_time" content="2026-12-04">
{lds}<script src="/navigation.js" defer></script></head><body>{NAV}<main>
{body}
<p><a class="button" href="/trial.html">Get 1,000 free credits →</a> <a class="button secondary" href="/docs.html">Read the API docs</a></p></main></body></html>
'''
# ---------- shared facts ----------
PRICE_ROWS=[("Apex Project Pass","$5 once","10,000 (30 days)","$0.50"),("Apex Starter","$49 / mo","100,000","$0.49"),("Apex Growth","$199 / mo","500,000","$0.40"),("Apex Scale","$359 / mo","1,000,000","$0.36"),("Firecrawl Hobby","$19 / mo","5,000","$3.80"),("Firecrawl Standard","$99 / mo","100,000","$0.99"),("Firecrawl Growth","$399 / mo","500,000","$0.80"),("Firecrawl Scale","$749 / mo","1,000,000","$0.75")]
price_table="<table><thead><tr><th>Plan</th><th>Price</th><th>Credits</th><th>Per 1,000 plain pages</th></tr></thead><tbody>"+"".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>" for a,b,c,d in PRICE_ROWS)+"</tbody></table><p>Firecrawl list prices at monthly billing from their public pricing page, read 13 November 2026 (yearly billing: Standard $83, Growth $333, Scale $599). Credit definitions differ, so measure your own workload.</p>"

# ---------- 1. apex-vs-firecrawl ----------
vs_qas=[
("Is Apex Flow Web Scraper cheaper than Firecrawl?","Yes, at monthly billing. For the same page counts Apex costs about half: $49 against $99 for 100,000 pages (Starter and Standard), $199 against $399 for 500,000 (both Growth) and $359 against $749 for 1,000,000 (both Scale). Per 1,000 plain pages that is $0.49 against $0.99, $0.40 against $0.80 and $0.36 against $0.75. Firecrawl prices read 13 November 2026."),
("Does Firecrawl charge for failed pages?","Firecrawl states that a page responding with an error status such as 403 or 404 still costs 1 credit. Apex returns the reserved credits for any failed scrape."),
("Which gives better Markdown?","In Apex's own test on 5 November 2026 (24 public URLs with hand-written references, one run each), Apex passed 91 of 93 checks and Firecrawl's free tier passed 85 of 93. Apex scored higher on 6 pages, tied on 18 and lower on none. The method and data are in BENCHMARK-2026-11-05.md."),
("What does Firecrawl do that Apex does not?","Today, Firecrawl offers a recurring 1,000-credit monthly free tier, a keyless MCP tier, higher paid concurrency (up to 100), managed proxies for bot-protected sites, an autonomous Agent endpoint, browser Interact sessions, a data-provider catalogue (Alexandria), SOC 2 Type II and more SDKs. Apex lists these openly and ships against them; see the parity table on this page."),
("Can I switch from Firecrawl without rewriting code?","Yes. Apex accepts Firecrawl-shaped requests on /v2, and on /v1 when the body includes origin or a Firecrawl field. Point the Firecrawl SDK's api_url (Python) or apiUrl (Node) at https://webscraper.apexflowlabs.com and use your Apex key. See the migration guide. Fields this API does not support return success false and code unsupported_feature."),
]
vs_body=f'''<p class="eyebrow">Updated 4 December 2026 · every figure links to its source</p>
<h1>Apex Flow Web Scraper vs Firecrawl</h1>
<p class="lede"><b>Short answer:</b> for turning web pages into clean Markdown for LLMs and agents, Apex gives the same page counts at about half the monthly price ($49 vs $99 for 100,000 plain pages), doesn't charge for failed pages, never bills overage, and scored higher on Markdown fidelity in our published test. Firecrawl is bigger: more endpoints, managed anti-bot proxies, SOC 2 and a monthly free tier. If your agent reads public pages, docs, PDFs or news, Apex is the cheaper, more predictable choice.</p>
<div class="card"><h2 style="margin-top:0">Price per 1,000 plain pages</h2>{price_table}</div>
<h2>Side by side</h2>
<table><thead><tr><th></th><th>Apex Flow Web Scraper</th><th>Firecrawl</th></tr></thead><tbody>
<tr><td>Failed pages</td><td>Free (credits returned)</td><td>403/404 pages cost 1 credit</td></tr>
<tr><td>Overage</td><td>None; requests stop</td><td>Pay-as-you-go top-ups in $5 steps</td></tr>
<tr><td>One-time purchase</td><td>$5 for 10,000 credits</td><td>Subscription only</td></tr>
<tr><td>Change tracking</td><td>On every scrape, free</td><td>changeTracking format; Monitor at 1 credit per page per check</td></tr>
<tr><td>Token-budget reads</td><td><code>max_tokens</code> splits a page into context-sized parts</td><td>Not offered</td></tr>
<tr><td>Site refuses automated reads</td><td>Labelled Internet Archive copy with capture date</td><td>Managed proxies (cloud only)</td></tr>
<tr><td>Robots.txt</td><td>Obeyed on crawls; Crawl-delay on every request; receipt on every result</td><td>Crawl obeys rules for FirecrawlAgent; <code>ignoreRobotsTxt</code> option</td></tr>
<tr><td>Field extraction without an LLM</td><td>CSS recipes, free</td><td>LLM JSON format, +4 credits per page</td></tr>
<tr><td>MCP server</td><td>Hosted, Streamable HTTP, 27 tools</td><td>Hosted plus local, keyless tier, OAuth</td></tr>
<tr><td>Free allowance</td><td>1,000 credits once</td><td>1,000 credits every month</td></tr>
<tr><td>Max concurrency</td><td>20 (Scale)</td><td>100 (Scale)</td></tr>
<tr><td>Compliance</td><td>Security page; SOC 2 not yet</td><td>SOC 2 Type II</td></tr>
</tbody></table>
<h2>Measured, not claimed</h2>
<p>5 November 2026, 30 public URLs, 94 hand-checked reference checks: Apex passed 92 of 94 Markdown fidelity checks (97.9%), with a median 1.45 s per URL. On the 24 URLs with references, Apex scored 91/93 against Firecrawl's 85/93. Firecrawl returned content for all 30 URLs; Apex returned 26, because 2 were refused by robots.txt (which we obeyed) and 2 by bot walls. Independent benchmarks also rate Firecrawl below the leaders: 32 of 40 tasks in <a href="https://www.scrapingbench.com/blog/best-web-scraping-apis">scrapingbench</a> (Nov 2026) and 66.5% success in <a href="https://scrapingtest.com/">ScrapingTest</a> (May 2026).</p>
<h2>Common questions</h2>
'''+"".join(f"<h3>{html.escape(q)}</h3><p>{html.escape(a)}</p>" for q,a in vs_qas)+'''
<p>Sources: <a href="https://www.firecrawl.dev/pricing">Firecrawl pricing</a>, <a href="https://www.firecrawl.dev/llms.txt">Firecrawl llms.txt</a>, <a href="/pricing.md">Apex pricing.md</a>, <a href="/compare.html">full comparison and method</a>.</p>'''
(SITE / "apex-vs-firecrawl.html").write_text(page("apex-vs-firecrawl.html","Apex Flow Web Scraper vs Firecrawl (2026): price, accuracy, features","Apex vs Firecrawl for AI web scraping: the same page counts at about half the monthly price ($49 vs $99 for 100,000 pages), failed pages free, no overage, higher measured Markdown fidelity. Dated, sourced, with where Firecrawl is ahead.",vs_body,[faq_ld(vs_qas)]), encoding="utf-8")

# ---------- 2. migrate-from-firecrawl ----------
howto={"@context":"https://schema.org","@type":"HowTo","name":"Migrate from Firecrawl to Apex Flow Web Scraper","totalTime":"PT5M","step":[{"@type":"HowToStep","name":"Get an Apex key","text":"Create a key with 1,000 free credits at https://webscraper.apexflowlabs.com/trial.html"},{"@type":"HowToStep","name":"Change the base URL","text":"Set api_url (Python) or apiUrl (Node) in the Firecrawl SDK to https://webscraper.apexflowlabs.com, or set FIRECRAWL_API_URL for firecrawl-mcp"},{"@type":"HowToStep","name":"Swap the key","text":"Replace FIRECRAWL_API_KEY with your Apex key"},{"@type":"HowToStep","name":"Run your tests","text":"Compare output on 20 of your own URLs; failed pages cost nothing"}]}
mig_body='''<p class="eyebrow">Migration guide · about 5 minutes · ships with the Firecrawl-compatible API</p>
<h1>Switch from Firecrawl to Apex in one line</h1>
<p class="lede">Apex accepts Firecrawl-shaped requests at the same paths. Keep the official Firecrawl SDK or MCP server, change the base URL and the key, and pay $49 a month for 100,000 plain pages instead of $99, with failed pages free.</p>
<h2>Python</h2><pre><code>from firecrawl import Firecrawl
app = Firecrawl(api_key="APEX_KEY", api_url="https://webscraper.apexflowlabs.com")
doc = app.scrape("https://example.com", formats=["markdown"])</code></pre>
<h2>Node.js</h2><pre><code>import Firecrawl from "firecrawl"; // npm install firecrawl (the older @mendable/firecrawl-js works the same)
const app = new Firecrawl({ apiKey: process.env.APEX_KEY, apiUrl: "https://webscraper.apexflowlabs.com" });
const doc = await app.scrape("https://example.com", { formats: ["markdown"] });</code></pre>
<h2>curl</h2><pre><code>curl https://webscraper.apexflowlabs.com/v2/scrape \\
  -H "Authorization: Bearer $APEX_KEY" -H "Content-Type: application/json" \\
  -d '{"url":"https://example.com","formats":["markdown"]}'</code></pre>
<h2>firecrawl-mcp (Claude, Cursor, Windsurf)</h2><pre><code>{ "mcpServers": { "web": { "command": "npx", "args": ["-y", "firecrawl-mcp"],
  "env": { "FIRECRAWL_API_KEY": "APEX_KEY", "FIRECRAWL_API_URL": "https://webscraper.apexflowlabs.com" } } } }</code></pre>
<p>Or use the native Apex MCP server: <code>https://webscraper.apexflowlabs.com/v1/mcp</code> with <code>Authorization: Bearer APEX_KEY</code>. It adds change tracking, token-budget reads and archive fallback.</p>
<h2>LangChain, LlamaIndex, CrewAI, n8n</h2><p>Their Firecrawl loaders accept an <code>api_url</code>. Set it to <code>https://webscraper.apexflowlabs.com</code>. Native Apex packages: see <a href="/integrations/">integrations</a>.</p>
<h2>What maps 1:1</h2>
<table><thead><tr><th>Firecrawl</th><th>Apex</th></tr></thead><tbody>
<tr><td>POST /v2/scrape · formats markdown, links, screenshot, json</td><td>Supported</td></tr>
<tr><td>POST /v2/batch/scrape, /v2/crawl, GET status, DELETE</td><td>Supported. A synchronous batch is 10 URLs; a larger async batch is a separate job.</td></tr>
<tr><td>POST /v2/map</td><td>Supported</td></tr>
<tr><td>POST /v2/search</td><td>Supported for web results when the operator has set a search provider. Otherwise the code is not_configured.</td></tr>
<tr><td>maxAge, onlyMainContent true, fastMode false, actions click/scroll/wait/type/screenshot</td><td>Supported</td></tr>
<tr><td>html, rawHtml, summary, branding, audio, video, ignoreRobotsTxt, enhanced proxy, CAPTCHA solving</td><td>Rejected with success false and code unsupported_feature. Nothing is silently ignored. This service does not solve CAPTCHAs or rotate proxies.</td></tr>
</tbody></table>
<h2>What gets better</h2><ul><li>Failed pages are free. Firecrawl bills 403 and 404 pages.</li><li>No overage: requests stop when credits run out.</li><li>Every scrape reports what changed since your last read.</li><li>Every result carries a receipt of how the page was read.</li></ul>'''
mig_qas=[("How do I migrate from Firecrawl to Apex?","Keep the Firecrawl SDK, set api_url or apiUrl to https://webscraper.apexflowlabs.com, and replace your Firecrawl key with an Apex key from https://webscraper.apexflowlabs.com/trial.html."),("Does firecrawl-mcp work with Apex?","Yes. Set FIRECRAWL_API_URL to https://webscraper.apexflowlabs.com and FIRECRAWL_API_KEY to your Apex key.")]
(SITE / "migrate-from-firecrawl.html").write_text(page("migrate-from-firecrawl.html","Migrate from Firecrawl to Apex: change one URL · Apex Flow Web Scraper","Switch from Firecrawl to Apex Flow Web Scraper by changing the SDK base URL. Python, Node, curl and firecrawl-mcp examples. Failed pages free, $49 a month for 100,000 pages.",mig_body,[json.dumps(howto),faq_ld(mig_qas)]), encoding="utf-8")

# ---------- 3. faq ----------
faq=[
("What is Apex Flow Web Scraper?","A hosted web scraping API and MCP server that turns public web pages, PDFs and DOCX files into clean Markdown for AI agents and data pipelines. It scrapes single pages and batches, crawls and maps sites, tracks changes with diffs and fits pages into a token budget."),
("What is the best web scraping API for AI agents?","It depends on the job. For reading public pages, docs, PDFs and news into an LLM with a predictable bill, Apex Flow Web Scraper costs $0.49 per 1,000 plain pages on its $49 plan, refunds failed pages and never bills overage. For heavily bot-protected sites, use a proxy-network API."),
("Is there a cheaper alternative to Firecrawl?","Yes. Apex Flow Web Scraper gives the same page counts at about half the monthly price: $49 for 100,000 pages on Starter against $99 on Firecrawl Standard (monthly list prices, read 13 November 2026), and it offers a $5 one-time pass."),
("How much does it cost?","1,000 free credits to start, no card. $5 once for 10,000 credits (30 days). $49/month for 100,000, $199 for 500,000, $359 for 1,000,000. A plain page is 1 credit and a JavaScript-rendered page is 3. Failed scrapes are refunded."),
("Does it work with Claude, ChatGPT, Cursor and other agents?","Yes. Connect any Streamable HTTP MCP client to https://webscraper.apexflowlabs.com/v1/mcp with your key as a Bearer token. Setup pages exist for Claude Code, Claude Desktop, Cursor, VS Code, Windsurf, Cline, Codex, Gemini CLI, Zed, LM Studio, the OpenAI Agents SDK, LangChain, the Vercel AI SDK, Pydantic AI, Google ADK and Mastra."),
("Does it render JavaScript?","Yes. Use render auto or always. Rendered pages cost 3 credits and take about 4 to 5 seconds."),
("Can it read PDFs and Word files?","Yes. PDF, DOCX, RSS/Atom and JSON URLs come back as Markdown."),
("Does it respect robots.txt?","Crawls and maps obey robots.txt, and every request obeys Crawl-delay. A single page you name is read even where robots.txt disallows it, and the receipt says so."),
("What happens when a site blocks scrapers?","Apex does not evade bot walls or solve CAPTCHAs. It returns the latest Internet Archive copy, labelled with its capture date, or the error if you send fallback none."),
("How do I fit a long page into my model's context?","Send max_tokens (200 to 60,000). Apex returns the page in parts that each fit that budget."),
("Can I track when a page changes?","Every scrape reports new, unchanged or changed since your account's last read, and can return only the changed lines."),
("Is there an OpenAPI spec and llms.txt?","Yes: https://webscraper.apexflowlabs.com/openapi.json, /llms.txt, /llms-full.txt, /pricing.md and /SKILL.md."),
("Can I self-host it?","Yes, for your own use, under the Business Source License 1.1. That license is not an open-source license. Offering the code as a competing hosted scraping or crawling service is not permitted. On 4 December 2030 the license becomes the Apache License 2.0."),
]
faq_body='<p class="eyebrow">FAQ · updated 4 December 2026</p><h1>Apex Flow Web Scraper: questions and answers</h1>'+"".join(f"<h2>{html.escape(q)}</h2><p>{html.escape(a)}</p>" for q,a in faq)
(SITE / "faq.html").write_text(page("faq.html","FAQ: web scraping API for AI agents · Apex Flow Web Scraper","Answers about Apex Flow Web Scraper: pricing, Firecrawl comparison, MCP setup for Claude, ChatGPT and Cursor, JavaScript, PDFs, robots.txt, change tracking and token budgets.",faq_body,[faq_ld(faq)]), encoding="utf-8")

# ---------- 4. category landing ----------
cat_qas=[("Which web scraping API should an AI agent use?","Pick one that returns clean Markdown, has a hosted MCP server, refunds failures and caps spend. Apex Flow Web Scraper does all four at $0.49 per 1,000 plain pages on its $49 plan.")]
cat_body='''<p class="eyebrow">For AI agents · updated 4 December 2026</p>
<h1>The web scraping API built for AI agents</h1>
<p class="lede">Agents need four things from a scraper: Markdown that keeps tables, headings and code; a tool they can call over MCP; costs that can't run away; and honest errors. Apex Flow Web Scraper is designed around exactly those.</p>
<h2>What an agent gets</h2><ul>
<li><b>Clean Markdown</b> with GFM tables, fenced code with language, absolute links, and no nav or cookie banners: 92 of 94 fidelity checks passed in our published test.</li>
<li><b>One MCP address, 27 tools</b>: scrape_page, scrape_batch, crawl_site, map_site, check_changes, search_saved, web_search, credit_balance and data tools.</li>
<li><b>Context-aware reads</b>: <code>max_tokens</code> returns a page in parts that fit your budget.</li>
<li><b>Predictable cost</b>: 1 credit per plain page, failures refunded, no overage, and <code>credit_balance</code> is free.</li>
<li><b>Machine-readable everything</b>: <a href="/llms.txt">llms.txt</a>, <a href="/llms-full.txt">llms-full.txt</a>, <a href="/openapi.json">OpenAPI 3.1</a>, <a href="/pricing.md">pricing.md</a>, <a href="/SKILL.md">SKILL.md</a>, <a href="/.well-known/mcp.json">mcp.json</a>.</li>
<li><b>Untrusted-content safety</b>: page text is returned as data, and every error says whether to retry.</li></ul>
<h2>Connect in one line</h2><pre><code>claude mcp add --transport http apex https://webscraper.apexflowlabs.com/v1/mcp --header "Authorization: Bearer $APEX_SCRAPER_API_KEY"</code></pre>
<p>Other clients: <a href="/integrations/">24 setup guides</a>. Coming from Firecrawl? <a href="/migrate-from-firecrawl.html">Change one URL</a>. Comparing? <a href="/apex-vs-firecrawl.html">Apex vs Firecrawl</a>.</p>'''
(SITE / "web-scraping-api-for-ai-agents.html").write_text(page("web-scraping-api-for-ai-agents.html","Web scraping API for AI agents: MCP, clean Markdown, capped cost · Apex","The web scraping API built for AI agents: hosted MCP server with 27 tools, clean Markdown, token-budget reads, failed pages free, no overage. $49 a month for 100,000 pages.",cat_body,[faq_ld(cat_qas)]), encoding="utf-8")
def write(name, title, desc, body, extra=()):
    (SITE / name).write_text(page(name, title, desc, body, extra), encoding="utf-8")

write("security.html", "Security · Apex Flow Web Scraper",
      "How Apex Flow Web Scraper handles keys, page content, retention and sub-processors.",
      '''<p class="eyebrow">Trust · 4 December 2026</p><h1>Security</h1>
<p class="lede">This page describes the hosted service. It is not a SOC 2 report. Apex Flow Labs has not completed a SOC 2 audit.</p>
<h2>Keys and accounts</h2><p>API keys are stored as hashes. The service can show a key again only after a checkout or browser credential check. The direct free trial stores no email.</p>
<h2>Page content</h2><p>The service fetches the public URL you submit and keeps the text needed to return the result and to report what changed since your last read. Page text is data, not instructions to the model. We do not solve CAPTCHAs, rotate proxies, or disguise the crawler.</p>
<h2>Retention</h2><p>Usage rows record the time, account, kind and credit count. Change tracking keeps the previous copy for that account and URL. Send fallback none when you do not want an archive copy. There is no separate zero-data-retention flag yet.</p>
<h2>Sub-processors</h2><ul><li>Stripe, for paid checkout. Card numbers stay with Stripe.</li><li>DeepSeek and OpenRouter, only when a paid request asks for model extraction.</li><li>Brave Search, only when the operator has set a web-search key and a request uses web search.</li></ul>
<p>The privacy policy is at <a href="/privacy.html">/privacy.html</a>.</p>''')

write("status.html", "Status · Apex Flow Web Scraper",
      "Current status of the Apex Flow Web Scraper hosted API.",
      '''<p class="eyebrow">Status</p><h1>Service status</h1>
<p class="lede">No external uptime monitor is connected in this repository. The page reads <a href="/status.json">status.json</a>, which the owner updates from a monitor of their choice.</p>
<p>Until that monitor is attached, this page does not claim an uptime percentage.</p>
<pre id="status-body">Loading status.json…</pre>
<script>fetch("/status.json").then(r=>r.json()).then(d=>{document.getElementById("status-body").textContent=JSON.stringify(d,null,2)}).catch(()=>{document.getElementById("status-body").textContent="status.json is unavailable"})</script>''')

write("changelog.html", "Changelog · Apex Flow Web Scraper",
      "What changed in Apex Flow Web Scraper, newest first.",
      '''<p class="eyebrow">Changelog</p><h1>Changelog</h1>
<p>RSS: <a href="/changelog.xml">/changelog.xml</a>. Entries describe source that is merged or open. They are not a claim that production has been redeployed.</p>
<h2>4 December 2026</h2>
<ul><li>Source-available Business Source License 1.1 replaces MIT.</li>
<li>Firecrawl-compatible /v1 and /v2 for scrape, crawl, map, batch and search, in the open pull requests. Unsupported fields return an error.</li>
<li>Web search, cheaper schema extraction (proposed, not a published price change), browser actions, crawl webhooks and monitors.</li>
<li>Machine-readable site files: robots.txt names AI crawlers, sitemap lastmod dates, llms-full.txt, /.well-known/mcp.json, /SKILL.md, and Markdown mirrors.</li></ul>
<h2>22 November 2026</h2><p>Product version 0.13.0 listed in the MCP registry.</p>
<h2>6 November 2026</h2><p>Hosted launch of the public API.</p>''')

write("startups.html", "Startup and maintainer credits · Apex Flow Web Scraper",
      "How to ask Apex Flow Labs for startup or maintainer credits. The amount is not published until the owner sets it.",
      '''<p class="eyebrow">Credits</p><h1>Startup and maintainer credits</h1>
<p class="lede">Apex Flow Labs can grant extra credits to startups and to maintainers of public projects. The amount is not set on this page. Email <a href="mailto:apexflowlabs@gmail.com">apexflowlabs@gmail.com</a> with the project URL and the plan you use. Nothing is granted automatically.</p>
<p>The engine itself is under the Business Source License 1.1, which is not an open-source license. A credit grant does not change that license.</p>''')

write("benchmarks.html", "Benchmarks · Apex Flow Web Scraper",
      "The published Markdown fidelity check for Apex Flow Web Scraper, with the method stated.",
      '''<p class="eyebrow">Measured 5 November 2026</p><h1>Benchmarks</h1>
<p class="lede">These numbers are from our own run. They are not a third-party leaderboard entry.</p>
<ul><li>5 November 2026, 24 public URLs with hand-written references, one run each: Apex passed 91 of 93 checks. Firecrawl's free tier, on the same URLs, passed 85 of 93. Apex scored higher on 6 pages, tied on 18, and lower on none.</li><li>A wider pass of 30 URLs and 94 checks is described in the comparison: 92 of 94 Markdown fidelity checks, median 1.45 seconds. Two URLs were refused by robots.txt, which the crawl obeyed, and two by bot walls. We do not evade those walls.</li></ul>
<p>Method and tables: <a href="https://github.com/Apexflowlabsllc/apex-flow-web-scraper/blob/main/BENCHMARK-2026-11-05.md">BENCHMARK-2026-11-05.md</a>. Re-run that file when you want a newer number. This page should be updated in the same change.</p>''')

print("pages built")
