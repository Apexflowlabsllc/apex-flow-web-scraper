"""Apply the on-site AEO files: pages, JSON-LD, Markdown mirrors, sitemap, mcp.json, llms-full.txt.

Run from the repository root: python3 scripts/aeo_build.py
"""
import asyncio
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "scripts"))

import build_llms_full  # noqa: E402

ORG = (SITE / "jsonld/organization.json").read_text(encoding="utf-8").strip()
APP = (SITE / "jsonld/software-application.json").read_text(encoding="utf-8").strip()
COMPARE_EXTRA = json.dumps({
    "@context": "https://schema.org",
    "@type": "ItemList",
    "name": "Web scraping APIs compared",
    "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Apex Flow Web Scraper", "url": "https://webscraper.apexflowlabs.com/"},
        {"@type": "ListItem", "position": 2, "name": "Firecrawl", "url": "https://www.firecrawl.dev/"},
    ],
})
DATASET = json.dumps({
    "@context": "https://schema.org",
    "@type": "Dataset",
    "name": "Apex Flow Markdown fidelity check, 5 November 2026",
    "description": "Vendor-run, one pass, hand-scored Markdown checks. Not a third-party leaderboard.",
    "datePublished": "2026-11-05",
    "url": "https://github.com/Apexflowlabsllc/apex-flow-web-scraper/blob/main/BENCHMARK-2026-11-05.md",
    "creator": {"@id": "https://webscraper.apexflowlabs.com/#org"},
})

SITEMAP = [
    ("/", "site/index.html", "1.0"),
    ("/docs.html", "site/docs.html", "0.9"),
    ("/terms.html", "site/terms.html", "0.7"),
    ("/privacy.html", "site/privacy.html", "0.7"),
    ("/compare.html", "site/compare.html", "0.9"),
    ("/trial.html", "site/trial.html", "0.7"),
    ("/firecrawl-alternative.html", "site/firecrawl-alternative.html", "0.9"),
    ("/switch-from-firecrawl.html", "site/switch-from-firecrawl.html", "0.8"),
    ("/fit-web-page-in-llm-context.html", "site/fit-web-page-in-llm-context.html", "0.7"),
    ("/track-web-page-changes-api.html", "site/track-web-page-changes-api.html", "0.7"),
    ("/scrapingbee-alternative.html", "site/scrapingbee-alternative.html", "0.7"),
    ("/scraperapi-alternative.html", "site/scraperapi-alternative.html", "0.7"),
    ("/scrapfly-alternative.html", "site/scrapfly-alternative.html", "0.7"),
    ("/zenrows-alternative.html", "site/zenrows-alternative.html", "0.7"),
    ("/apify-alternative.html", "site/apify-alternative.html", "0.7"),
    ("/shopify-store-tracker.html", "site/shopify-store-tracker.html", "0.7"),
    ("/integrations/", "site/integrations/index.html", "0.7"),
    ("/integrations/claude-code.html", "site/integrations/claude-code.html", "0.7"),
    ("/integrations/claude-desktop.html", "site/integrations/claude-desktop.html", "0.7"),
    ("/integrations/cursor.html", "site/integrations/cursor.html", "0.7"),
    ("/integrations/vs-code.html", "site/integrations/vs-code.html", "0.7"),
    ("/integrations/windsurf.html", "site/integrations/windsurf.html", "0.7"),
    ("/integrations/cline.html", "site/integrations/cline.html", "0.7"),
    ("/integrations/codex.html", "site/integrations/codex.html", "0.7"),
    ("/integrations/gemini-cli.html", "site/integrations/gemini-cli.html", "0.7"),
    ("/integrations/zed.html", "site/integrations/zed.html", "0.7"),
    ("/integrations/lm-studio.html", "site/integrations/lm-studio.html", "0.7"),
    ("/integrations/claude-api.html", "site/integrations/claude-api.html", "0.7"),
    ("/integrations/openai-responses.html", "site/integrations/openai-responses.html", "0.7"),
    ("/integrations/openai-agents.html", "site/integrations/openai-agents.html", "0.9"),
    ("/integrations/langchain.html", "site/integrations/langchain.html", "0.7"),
    ("/integrations/vercel-ai-sdk.html", "site/integrations/vercel-ai-sdk.html", "0.7"),
    ("/integrations/rest-api.html", "site/integrations/rest-api.html", "0.7"),
    ("/integrations/openapi.html", "site/integrations/openapi.html", "0.7"),
    ("/integrations/automation.html", "site/integrations/automation.html", "0.7"),
    ("/integrations/agent-skill.html", "site/integrations/agent-skill.html", "0.7"),
    ("/integrations/roo-code.html", "site/integrations/roo-code.html", "0.7"),
    ("/integrations/warp.html", "site/integrations/warp.html", "0.7"),
    ("/integrations/pydantic-ai.html", "site/integrations/pydantic-ai.html", "0.7"),
    ("/integrations/google-adk.html", "site/integrations/google-adk.html", "0.7"),
    ("/integrations/mastra.html", "site/integrations/mastra.html", "0.7"),
    ("/zillow-data-alternative.html", "site/zillow-data-alternative.html", "0.7"),
    ("/glassdoor-salary-api.html", "site/glassdoor-salary-api.html", "0.7"),
    ("/company-jobs-api.html", "site/company-jobs-api.html", "0.7"),
    ("/pulse/", "site/pulse/index.html", "0.6"),
    ("/apex-vs-firecrawl.html", "site/apex-vs-firecrawl.html", "0.9"),
    ("/migrate-from-firecrawl.html", "site/migrate-from-firecrawl.html", "0.9"),
    ("/faq.html", "site/faq.html", "0.9"),
    ("/web-scraping-api-for-ai-agents.html", "site/web-scraping-api-for-ai-agents.html", "0.9"),
    ("/best-ai-web-scrapers-for-ai-agents-2027.html", "site/best-ai-web-scrapers-for-ai-agents-2027.html", "0.9"),
    ("/firecrawl-apify-browse-ai-alternatives-2027.html", "site/firecrawl-apify-browse-ai-alternatives-2027.html", "0.9"),
    ("/security.html", "site/security.html", "0.6"),
    ("/status.html", "site/status.html", "0.6"),
    ("/changelog.html", "site/changelog.html", "0.6"),
    ("/startups.html", "site/startups.html", "0.5"),
    ("/benchmarks.html", "site/benchmarks.html", "0.6"),
    ("/llms.txt", "site/llms.txt", "0.7"),
    ("/llms-full.txt", "site/llms-full.txt", "0.7"),
    ("/pricing.md", "site/pricing.md", "0.7"),
]


def git_date(path):
    try:
        out = subprocess.check_output(
            ["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT, stderr=subprocess.DEVNULL, text=True
        ).strip()
    except subprocess.CalledProcessError:
        out = ""
    return out or date.today().isoformat()


def h2t(source):
    return build_llms_full.h2t(source)


def markdown_for(html_path):
    return h2t(html_path.read_text(encoding="utf-8")) + "\n"


def inject(html, rel_url):
    md_href = rel_url[:-5] + ".md" if rel_url.endswith(".html") else rel_url + ".md"
    if 'rel="alternate" type="text/markdown"' not in html:
        html = html.replace("</head>", f'<link rel="alternate" type="text/markdown" href="{md_href}"></head>', 1)
    if "https://webscraper.apexflowlabs.com/#org" not in html:
        block = (
            f'<script type="application/ld+json">{ORG}</script>'
            f'<script type="application/ld+json">{APP}</script>'
        )
        html = html.replace("</head>", block + "</head>", 1)
    if rel_url.endswith("compare.html") and '"@type": "Dataset"' not in html and '"@type":"Dataset"' not in html:
        html = html.replace(
            "</head>",
            f'<script type="application/ld+json">{COMPARE_EXTRA}</script>'
            f'<script type="application/ld+json">{DATASET}</script></head>',
            1,
        )
    if html.startswith("<!doctype html>"):
        pass
    # Replace the short SoftwareApplication on the home page with the full pair, once.
    short = re.search(
        r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"SoftwareApplication","name":"Apex Flow Web Scraper","applicationCategory":"DeveloperApplication","operatingSystem":"Windows, macOS, Linux".*?</script>',
        html,
    )
    if short and "#app" not in short.group(0):
        html = html.replace(short.group(0), "", 1)
    return html


def write_sitemap(date_of=git_date):
    rows = []
    for loc, path, priority in SITEMAP:
        when = date_of(path)
        rows.append(
            f"  <url><loc>https://webscraper.apexflowlabs.com{loc}</loc>"
            f"<lastmod>{when}</lastmod><priority>{priority}</priority></url>"
        )
    text = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )
    (SITE / "sitemap.xml").write_text(text, encoding="utf-8")
    return text


async def mcp_document():
    from rainbo_scrape.hosted_mcp import mcp
    listed = await mcp.list_tools()
    tools = [{"name": tool.name, "description": (tool.description or "").split("\n")[0][:240]} for tool in listed]
    return {
        "name": "Apex Flow Web Scraper",
        "description": "Web data for AI agents: scrape any public page, PDF or DOCX into clean Markdown, batch and crawl sites, map URLs, track changes with diffs, fit pages into a token budget, and read labelled archive copies when a site refuses. Failed pages are free.",
        "homepage": "https://webscraper.apexflowlabs.com",
        "documentation": "https://webscraper.apexflowlabs.com/docs.html",
        "llms": "https://webscraper.apexflowlabs.com/llms.txt",
        "openapi": "https://webscraper.apexflowlabs.com/openapi.json",
        "pricing": "https://webscraper.apexflowlabs.com/pricing.md",
        "skill": "https://webscraper.apexflowlabs.com/SKILL.md",
        "registry": "io.github.Apexflowlabsllc/apex-flow-web-scraper",
        "remote": {
            "url": "https://webscraper.apexflowlabs.com/v1/mcp",
            "transport": "streamable-http",
            "authentication": {
                "bearer_methods_supported": ["header"],
                "api_key": {
                    "description": "Send your key as `Authorization: Bearer <key>`. Get 1,500 free credits every month, no card, at https://webscraper.apexflowlabs.com/trial.html",
                    "required": True,
                },
            },
        },
        "firecrawl_compatible": {
            "api_v1": "https://webscraper.apexflowlabs.com/v1",
            "api_v2": "https://webscraper.apexflowlabs.com/v2",
            "tool_aliases": [
                "firecrawl_scrape", "firecrawl_crawl", "firecrawl_map", "firecrawl_search",
                "firecrawl_batch_scrape", "firecrawl_check_crawl_status",
                "firecrawl_check_batch_status", "firecrawl_cancel_crawl",
            ],
        },
        "tools": tools,
    }


def main():
    import build_aeo_pages  # writes the new HTML pages
    assert build_aeo_pages.SITE == SITE
    (SITE / "status.json").write_text(json.dumps({
        "state": "unmonitored",
        "detail": "An external uptime monitor is not connected in this repository. The owner attaches one and updates this file.",
        "updated": "2026-12-04",
    }, indent=2) + "\n", encoding="utf-8")
    (SITE / "changelog.xml").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Apex Flow Web Scraper changelog</title>
<link>https://webscraper.apexflowlabs.com/changelog.html</link>
<description>Source changes. Not a production deploy log.</description>
<item><title>4 December 2026</title><link>https://webscraper.apexflowlabs.com/changelog.html</link><pubDate>Fri, 04 Dec 2026 00:00:00 GMT</pubDate><description>Business Source License, Firecrawl-compatible API in review, and machine-readable site files.</description></item>
</channel></rss>
""", encoding="utf-8")
    skill = (SITE / "agent-onboarding/SKILL.md").read_text(encoding="utf-8")
    (SITE / "SKILL.md").write_text(skill, encoding="utf-8")
    from rainbo_scrape.product_docs import write as write_docs
    write_docs(SITE)
    for path in SITE.rglob("*.html"):
        rel = "/" + path.relative_to(SITE).as_posix()
        original = path.read_text(encoding="utf-8")
        updated = inject(original, rel)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
        path.with_suffix(".md").write_text(markdown_for(path), encoding="utf-8")
    (SITE / "llms-full.txt").write_text(build_llms_full.build(SITE), encoding="utf-8")
    write_sitemap()
    document = asyncio.run(mcp_document())
    (SITE / ".well-known/mcp.json").write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"sitemap urls: {len(SITEMAP)}")
    print("mcp tools:", len(document["tools"]))


if __name__ == "__main__":
    main()
