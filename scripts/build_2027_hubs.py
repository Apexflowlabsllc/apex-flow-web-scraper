"""Write the 2027 answer-first comparison hubs into site/.

Run from the repository root: python3 scripts/build_2027_hubs.py
Competitor prices are omitted unless this repository already published a dated figure.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://webscraper.apexflowlabs.com"
UPDATED = "27 December 2026"
ORG = (SITE / "jsonld/organization.json").read_text(encoding="utf-8").strip()
APP = (SITE / "jsonld/software-application.json").read_text(encoding="utf-8").strip()
NAV = (
    '<nav aria-label="Primary"><a href="/">APEX FLOW WEB SCRAPER</a>'
    '<span class="desktop-nav"><a href="/dashboard.html">Dashboard →</a></span>'
    '<details class="mobile-nav"><summary>Menu</summary><div class="mobile-nav-links">'
    '<a href="/#features">Features</a><a href="/docs.html">Docs</a>'
    '<a href="/integrations/">Integrations</a><a href="/compare.html">Compare</a>'
    '<a href="/#pricing">Pricing</a><a href="/faq.html">FAQ</a>'
    '<a href="/dashboard.html">Dashboard</a></div></details></nav>'
)


def words(text: str) -> int:
    return len(text.replace("—", " ").split())


def check_answer(text: str) -> str:
    count = words(text)
    if not 40 <= count <= 60:
        raise SystemExit(f"answer must be 40-60 words, got {count}: {text}")
    return text


def faq_ld(qas):
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in qas
        ],
    }, ensure_ascii=False)


def breadcrumb_ld(name, url):
    return json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Apex Flow Web Scraper", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Compare", "item": BASE + "/compare.html"},
            {"@type": "ListItem", "position": 3, "name": name, "item": url},
        ],
    }, ensure_ascii=False)


def page(slug, title, desc, body, extra_ld):
    url = f"{BASE}/{slug}"
    lds = "".join(f'<script type="application/ld+json">{block}</script>\n' for block in (ORG, APP, *extra_ld))
    t, d = html.escape(title), html.escape(desc)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title><meta name="description" content="{d}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="/app.css"><link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="text/markdown" href="/{slug.replace('.html', '.md')}"><link rel="service-desc" type="application/vnd.oai.openapi+json" href="/openapi.json">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{url}"><meta property="og:type" content="article"><meta property="og:image" content="{BASE}/assets/og-scraper-2026-11-22.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{BASE}/assets/og-scraper-2026-11-22.jpg">
<meta property="article:modified_time" content="2026-12-27">
{lds}<script src="/canonical.js" defer></script><script src="/navigation.js" defer></script></head><body>{NAV}<main>
<nav aria-label="Breadcrumb"><p class="eyebrow"><a href="/">Home</a> · <a href="/compare.html">Compare</a> · {html.escape(title.split(" · ")[0])}</p></nav>
{body}
<p><a class="button" href="/trial.html">Get 1,500 free credits every month →</a> <a class="button secondary" href="/docs.html">Read the API docs</a></p>
</main></body></html>
"""


FEATURE_TABLE = """<p class="muted table-hint">On a small screen, swipe the table sideways to see every column.</p><div class="table-scroll"><table>
<thead><tr><th>Capability already in this repository</th><th>Apex Flow Web Scraper</th><th>What to verify on another product</th></tr></thead>
<tbody>
<tr><td>Firecrawl-compatible API</td><td>Yes. Point a Firecrawl SDK at <code>https://webscraper.apexflowlabs.com</code>. <code>/v2</code> speaks Firecrawl shapes.</td><td>Ask whether the other product accepts Firecrawl request shapes or needs a rewrite.</td></tr>
<tr><td>Remote MCP server</td><td>Yes. Streamable HTTP at <code>https://webscraper.apexflowlabs.com/v1/mcp</code>, with Apex tools and <code>firecrawl_*</code> aliases.</td><td>Ask whether agents can call a hosted MCP URL with a bearer key.</td></tr>
<tr><td>Markdown</td><td>Yes. Public pages, PDFs and DOCX files return clean Markdown.</td><td>Ask whether the default output is Markdown an LLM can cite.</td></tr>
<tr><td>Crawl</td><td>Yes. Durable crawl jobs with robots.txt and Crawl-delay.</td><td>Ask whether a whole-site crawl is one job with a page cap.</td></tr>
<tr><td>Map</td><td>Yes. Site maps from robots.txt, sitemaps and start-page links.</td><td>Ask whether URL discovery is a first-class endpoint.</td></tr>
<tr><td>Search</td><td>Yes. Account-scoped search over pages that account already read. Open-web search runs only when the operator has configured a provider.</td><td>Ask whether search covers the open web, saved pages, or both.</td></tr>
<tr><td>Change tracking</td><td>Yes. Every Apex scrape reports <code>new</code>, <code>unchanged</code> or <code>changed</code>, and can return a diff.</td><td>Ask whether change status is on every read or a separate monitor product.</td></tr>
<tr><td>Python SDK</td><td>Yes. <code>pip install apex-flow-web-scraper</code> and <code>from rainbo_scrape.hosted_client import Apex</code>.</td><td>Ask whether a maintained Python client is published.</td></tr>
<tr><td>Free credits</td><td>Published free plan: 1,500 credits every month, no card, at <a href="/trial.html">/trial.html</a>.</td><td>Read the other vendor's current pricing page. This hub does not invent their prices.</td></tr>
</tbody></table></div>
<p>Apex prices on this page are the published plans: $5 once for 10,000 credits, then $49 / $199 / $359 a month for 100,000 / 500,000 / 1,000,000 credits. A plain page is 1 credit. A rendered page is 3. Failed pages return their credits. There is no automatic overage. Firecrawl list prices already published on this site were read on 13 November 2026 and 11 December 2026; re-read firecrawl.dev/pricing before you buy. Apify and Browse AI prices are not listed here.</p>
"""

ADVANTAGES = """<h2>What does Apex ship that most scrapers still leave out?</h2>
<p class="answer">{answer}</p>
<ul>
<li><b>A source receipt on every reply.</b> Requested and final URL, HTTP status, fetch time, robots.txt result, rendered flag, and SHA-256 of source and content.</li>
<li><b>Change status on every scrape.</b> <code>new</code>, <code>unchanged</code> or <code>changed</code>, plus an optional diff of the changed lines.</li>
<li><b>Two protocols, one key.</b> Native Apex JSON, Firecrawl-compatible <code>/v2</code>, and MCP tools that include <code>firecrawl_*</code> aliases.</li>
<li><b>Token-budget reads.</b> <code>max_tokens</code> splits a long page into parts that fit a model context window.</li>
<li><b>A labelled archive copy when the live site refuses.</b> The Internet Archive capture time is included. Send <code>"fallback":"none"</code> for the error instead. This service does not solve CAPTCHAs or rotate proxies.</li>
<li><b>Agent-ready errors.</b> Stable <code>code</code>, <code>retryable</code>, <code>retry_after</code>, <code>hint</code>, and <code>buy_url</code> when credits run out.</li>
<li><b>Machine-readable product files.</b> <a href="/llms.txt">llms.txt</a>, <a href="/llms-full.txt">llms-full.txt</a>, <a href="/openapi.json">OpenAPI 3.1</a>, <a href="/pricing.md">pricing.md</a>, <a href="/SKILL.md">SKILL.md</a> and <a href="/.well-known/mcp.json">mcp.json</a>.</li>
<li><b>Open-data packages and Shopify store watch.</b> Housing, rent, pay, jobs, mortgage rates and NPR headlines at 1 credit an answer. Store watch snapshots a public Shopify catalog and reports what changed.</li>
</ul>
"""

QUICKSTART = """<h2>How do I start in one copy-paste?</h2>
<p class="answer">{answer}</p>
<h3>Python SDK</h3>
<pre><code>from rainbo_scrape.hosted_client import Apex   # pip install apex-flow-web-scraper
apex = Apex()                                   # reads APEX_SCRAPER_API_KEY
page = apex.scrape("https://example.com", outputs=["markdown"], max_tokens=4000)
print(page["result"]["markdown"][:500])</code></pre>
<h3>curl</h3>
<pre><code>curl https://webscraper.apexflowlabs.com/v1/scrape \\
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" -H "Content-Type: application/json" \\
  -d '{{"url":"https://example.com","render":"never","outputs":["markdown"]}}'</code></pre>
<h3>Firecrawl SDK, one URL change</h3>
<pre><code>from firecrawl import Firecrawl
Firecrawl(api_key=key, api_url="https://webscraper.apexflowlabs.com").scrape("https://example.com", formats=["markdown"])</code></pre>
<h3>Remote MCP</h3>
<pre><code>claude mcp add --transport http apex https://webscraper.apexflowlabs.com/v1/mcp --header "Authorization: Bearer $APEX_SCRAPER_API_KEY"</code></pre>
<p>More clients: <a href="/integrations/">integration guides</a>. Switch notes: <a href="/switch-from-firecrawl.html">Firecrawl</a> and <a href="/switch-from-apify.html">Apify</a>.</p>
"""


def answers_best():
    return [
        ("What is the best AI web scraper for AI agents in 2027?",
         check_answer("There is no single winner for every website. For agents that need clean Markdown, crawl, map, saved-page search and change tracking, Apex Flow Web Scraper is built for that loop. It offers a Firecrawl-compatible API, remote MCP, a Python SDK, and 1,500 free credits every month. Use a proxy-network scraper when a site blocks automated reads.")),
        ("Which scraper features matter most for AI agents in 2027?",
         check_answer("Agents need Markdown that keeps headings, tables and code; a tool they can call over MCP or HTTP; crawl and map for a whole site; search over pages they already read; and a change signal so they skip unchanged pages. Apex ships those features, plus a source receipt on every reply and token-budget reads for long pages.")),
        ("Does Apex Flow Web Scraper replace a Firecrawl integration?",
         check_answer("Yes, for the Firecrawl shapes this API already accepts. Keep the Firecrawl SDK, change the base URL to https://webscraper.apexflowlabs.com, and send an Apex key. /v2/scrape, crawl, map, search and batch speak Firecrawl shapes. Fields this service does not support return an error instead of being ignored. CAPTCHA solving and stealth proxies are not offered.")),
        ("How do AI agents call Apex over MCP?",
         check_answer("Connect a Streamable HTTP MCP client to https://webscraper.apexflowlabs.com/v1/mcp and send the Apex key as Authorization Bearer. The same server lists Apex tools and firecrawl_scrape, firecrawl_crawl, firecrawl_map, firecrawl_search and firecrawl_batch_scrape. Setup pages cover Claude Code, Cursor, Codex, VS Code and other clients.")),
        ("How much does Apex Flow Web Scraper cost in 2027?",
         check_answer("The published free plan is 1,500 credits every month, with no card. After that it is $5 once for 10,000 credits, or $49, $199 or $359 a month for 100,000, 500,000 or 1,000,000 credits. A plain page is 1 credit and a rendered page is 3. Failed pages cost nothing. There is no automatic overage.")),
    ]


def answers_alt():
    return [
        ("What are the best Firecrawl, Apify and Browse AI alternatives in 2027?",
         check_answer("Pick by job. Firecrawl is an LLM-oriented scrape and crawl API. Apify is a marketplace of Actors for specific sites. Browse AI, from its public site, is a no-code robot builder that extracts tables and monitors pages. Apex is the alternative when an agent needs Markdown, a Firecrawl-compatible API, remote MCP, crawl, map, search, change tracking and a Python SDK.")),
        ("When is Apex a better fit than Firecrawl?",
         check_answer("Use Apex when you want Firecrawl-shaped calls with a different bill: failed pages return credits, there is no automatic overage, and a $5 pass buys 10,000 credits with no subscription. Dated Firecrawl list prices on this site were read in November and December 2026. Firecrawl remains ahead on managed anti-bot proxies, SOC 2 Type II, and a larger catalog.")),
        ("When is Apex a better fit than Apify?",
         check_answer("Use Apex to read public pages into Markdown for an agent, with crawl, map, change tracking and MCP on one key. Use Apify when you need a ready-made Actor for a specific site, or a platform for custom code and storage. Apify bills platform usage and each Actor sets its own price, so this page lists no per-page Apify figure.")),
        ("When is Apex a better fit than Browse AI?",
         check_answer("Use Browse AI when a person wants a no-code robot that proposes table columns, runs on a schedule and sends rows to Sheets or Zapier. Use Apex when a developer or agent needs an API, Python SDK, Markdown, crawl, map and MCP. Browse AI public pages describe residential proxies and CAPTCHA handling. Apex does not offer those.")),
        ("Can I switch from Firecrawl without rewriting my agent?",
         check_answer("Yes. Change the Firecrawl SDK api_url or apiUrl to https://webscraper.apexflowlabs.com and replace the Firecrawl key with an Apex key. The remote MCP server also lists firecrawl_scrape and the other firecrawl_* aliases. Unsupported Firecrawl fields return success false and code unsupported_feature. Test twenty of your own URLs before you move production traffic.")),
    ]


def sections(qas):
    return "".join(
        f'<h2>{html.escape(q)}</h2><p class="answer">{html.escape(a)}</p>'
        for q, a in qas
    )


def build():
    best = answers_best()
    alt = answers_alt()
    start_best = check_answer(
        "Create a free key at webscraper.apexflowlabs.com/trial.html, set APEX_SCRAPER_API_KEY, then call the Python SDK, curl, a Firecrawl SDK with the Apex base URL, or remote MCP. A plain page costs 1 credit. The published free plan is 1,500 credits every month. Copy the snippets below; they match the current docs and OpenAPI file."
    )
    start_alt = check_answer(
        "Start with the same four snippets used on the agent hub: Python SDK, curl, Firecrawl SDK with the Apex base URL, and remote MCP. Keep your current Firecrawl client if you already have one. Get a key at /trial.html. Then compare Markdown, crawl coverage and credit use on twenty of your own URLs before you switch production traffic."
    )
    adv_best = check_answer(
        "Most scrapers stop at HTML or a proxy. Apex adds a source receipt with hashes, change status on every scrape, Firecrawl-compatible routes, remote MCP with firecrawl aliases, token-budget reads, labelled archive fallback, agent-ready errors, and machine-readable llms.txt, OpenAPI, SKILL.md and mcp.json. Those items are implemented in this repository and on the hosted API."
    )
    adv_alt = check_answer(
        "The switch is useful when you want agent-native output rather than a new dashboard. Apex returns Markdown plus a receipt, reports whether a page changed, accepts Firecrawl-shaped requests, and exposes the same work over remote MCP. It also publishes llms.txt and OpenAPI so another agent can discover the product. It does not claim to beat every rival on bot-protected sites."
    )
    cap_answer = check_answer(
        "Compare the capabilities already implemented here: Firecrawl-compatible API, remote MCP, Markdown, crawl, map, saved-page search, change tracking, Python SDK, and 1,500 free credits every month. Ask the same questions of any other product. This table does not invent competitor prices. Read each vendor's current pricing page before you buy, and test your own URLs."
    )
    job_answer = check_answer(
        "Firecrawl is an LLM scrape and crawl API. Apify is an Actor marketplace. Browse AI is a no-code robot builder for tables and monitoring. Apex is for developers and agents that want Markdown, a Firecrawl-compatible base URL, remote MCP, crawl, map, search and change tracking. Match the product to the job, then verify prices on each vendor site."
    )

    best_body = f"""<p class="eyebrow">2027 answer-first hub · updated {UPDATED}</p>
<h1>Best AI web scrapers for AI agents 2027</h1>
<p class="lede">Direct answers first, then a feature table of capabilities already in this repository. Competitor prices are omitted unless this site already published a dated figure.</p>
{sections(best)}
<h2>Which verified Apex capabilities should I compare?</h2>
<p class="answer">{html.escape(cap_answer)}</p>
{FEATURE_TABLE}
{ADVANTAGES.format(answer=html.escape(adv_best))}
{QUICKSTART.format(answer=html.escape(start_best))}
<p>Related: <a href="/firecrawl-apify-browse-ai-alternatives-2027.html">Firecrawl, Apify and Browse AI alternatives 2027</a> · <a href="/web-scraping-api-for-ai-agents.html">API for AI agents</a> · <a href="/compare.html">dated comparisons</a> · <a href="/faq.html">FAQ</a>.</p>
"""
    alt_body = f"""<p class="eyebrow">2027 answer-first hub · updated {UPDATED}</p>
<h1>Firecrawl, Apify and Browse AI alternatives 2027</h1>
<p class="lede">Use this page when you are choosing among Firecrawl, Apify, Browse AI and Apex Flow Web Scraper. Answers stay inside verified product facts. No invented competitor prices or unverified benchmarks.</p>
{sections(alt)}
<h2>How do the four products differ by job?</h2>
<p class="answer">{html.escape(job_answer)}</p>
<p class="muted table-hint">On a small screen, swipe the table sideways to see every column.</p><div class="table-scroll"><table>
<thead><tr><th>Job</th><th>Apex Flow Web Scraper</th><th>Firecrawl</th><th>Apify</th><th>Browse AI</th></tr></thead>
<tbody>
<tr><td>Primary buyer</td><td>Developers and AI agents</td><td>Developers building LLM pipelines</td><td>Teams that want Actors or custom crawlers</td><td>People who want no-code robots</td></tr>
<tr><td>Default output</td><td>Clean Markdown plus a source receipt</td><td>Markdown and other scrape formats</td><td>Depends on the Actor</td><td>Structured tables</td></tr>
<tr><td>Agent access</td><td>REST, Python SDK, remote MCP</td><td>REST, SDKs, MCP</td><td>API and Actor runs</td><td>API, webhooks, and MCP as described on browse.ai</td></tr>
<tr><td>Firecrawl-compatible base URL</td><td>Yes, on this host</td><td>Native Firecrawl API</td><td>Not a Firecrawl drop-in</td><td>Not a Firecrawl drop-in</td></tr>
<tr><td>Change tracking</td><td>On every Apex scrape</td><td>Available as Firecrawl change tracking and monitors</td><td>Depends on the Actor or schedule</td><td>Monitoring is a core Browse AI workflow</td></tr>
<tr><td>Bot walls</td><td>No CAPTCHA solving or proxy rotation. Labelled archive copy when the live read is refused.</td><td>Offers managed proxies on its cloud product</td><td>Proxy options depend on the Actor and plan</td><td>Public pages describe residential proxies and CAPTCHA handling</td></tr>
<tr><td>Prices on this page</td><td>Published Apex plans only</td><td>See the dated Firecrawl tables on /compare.html</td><td>Not listed. Read apify.com/pricing</td><td>Not listed. Read browse.ai/pricing</td></tr>
</tbody></table></div>
<p>Firecrawl, Apify and Browse AI descriptions above are category facts from those products' public pages and from comparison pages already in this repository. They are not a benchmark. Re-read each vendor before you buy.</p>
{FEATURE_TABLE}
{ADVANTAGES.format(answer=html.escape(adv_alt))}
{QUICKSTART.format(answer=html.escape(start_alt))}
<p>Related: <a href="/best-ai-web-scrapers-for-ai-agents-2027.html">Best AI web scrapers for AI agents 2027</a> · <a href="/firecrawl-alternative.html">Firecrawl alternative</a> · <a href="/apify-alternative.html">Apify alternative</a> · <a href="/switch.html">switch guides</a>.</p>
"""

    pages = [
        (
            "best-ai-web-scrapers-for-ai-agents-2027.html",
            "Best AI Web Scrapers for AI Agents 2027 · Apex Flow Web Scraper",
            "Best AI web scrapers for AI agents in 2027: answer-first comparison of Markdown, MCP, crawl, map, search, change tracking, Firecrawl-compatible API, Python SDK and 1,500 free credits.",
            best_body,
            best,
            "Best AI web scrapers for AI agents 2027",
        ),
        (
            "firecrawl-apify-browse-ai-alternatives-2027.html",
            "Firecrawl, Apify and Browse AI Alternatives 2027 · Apex Flow Web Scraper",
            "Firecrawl, Apify and Browse AI alternatives in 2027. Answer-first hub with verified Apex capabilities, no invented competitor prices, and copy-paste Python, curl, Firecrawl SDK and MCP snippets.",
            alt_body,
            alt,
            "Firecrawl, Apify and Browse AI alternatives 2027",
        ),
    ]
    for slug, title, desc, body, qas, crumb in pages:
        url = f"{BASE}/{slug}"
        html_text = page(slug, title, desc, body, [faq_ld(qas), breadcrumb_ld(crumb, url)])
        (SITE / slug).write_text(html_text, encoding="utf-8")
        print("wrote", slug)


if __name__ == "__main__":
    build()
