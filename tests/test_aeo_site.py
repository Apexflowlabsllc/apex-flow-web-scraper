"""On-site files answer engines fetch: robots, sitemap, llms-full, mcp.json, mirrors."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_robots_names_ai_crawlers_and_points_at_llms():
    text = (SITE / "robots.txt").read_text(encoding="utf-8")
    for name in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "CCBot"):
        assert name in text
    assert "Content-Signal: ai-train=yes, search=yes, ai-input=yes" in text
    assert "/llms-full.txt" in text and "Sitemap:" in text
    assert "Disallow: /v1/" in text and "Disallow: /v2/" in text


def test_sitemap_dates_every_url_including_the_new_pages():
    text = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>(.*?)</loc>", text)
    mods = re.findall(r"<lastmod>(\d{4}-\d{2}-\d{2})</lastmod>", text)
    assert len(locs) >= 51 and len(locs) == len(mods)
    for slug in ("/faq.html", "/apex-vs-firecrawl.html", "/migrate-from-firecrawl.html",
                 "/web-scraping-api-for-ai-agents.html", "/llms-full.txt",
                 "/best-ai-web-scrapers-for-ai-agents-2027.html",
                 "/firecrawl-apify-browse-ai-alternatives-2027.html"):
        assert "https://webscraper.apexflowlabs.com" + slug in locs
    assert "SHIP-GATE" not in (SITE / "apex-vs-firecrawl.html").read_text(encoding="utf-8")
    assert "SHIP-GATE" not in (SITE / "migrate-from-firecrawl.html").read_text(encoding="utf-8")


def test_markdown_mirror_and_mcp_card_and_skill_copy():
    docs = (SITE / "docs.md").read_text(encoding="utf-8")
    assert docs.startswith("# ") or "\n# " in docs[:400]
    assert 'rel="alternate" type="text/markdown"' in (SITE / "docs.html").read_text(encoding="utf-8")
    assert (SITE / "SKILL.md").read_text(encoding="utf-8") == (SITE / "agent-onboarding/SKILL.md").read_text(encoding="utf-8")
    card = json.loads((SITE / ".well-known/mcp.json").read_text(encoding="utf-8"))
    names = {tool["name"] for tool in card["tools"]}
    assert {"scrape_page", "map_site", "firecrawl_scrape"} <= names
    assert card["firecrawl_compatible"]["api_v2"].endswith("/v2")
    vercel = (SITE / "vercel.json").read_text(encoding="utf-8")
    assert '"/SKILL.md"' in vercel and "text/markdown" in vercel and '"/faq"' in vercel
    assert '"/v2/:path*"' in vercel and "159.223.109.53" in vercel
    for path in ("/apex-vs-firecrawl", "/migrate-from-firecrawl", "/security", "/benchmarks", "/switch-from-firecrawl",
                 "/best-ai-web-scrapers-for-ai-agents-2027", "/firecrawl-apify-browse-ai-alternatives-2027"):
        assert path in vercel
        assert path + ".html" in vercel


def test_site_does_not_call_itself_mit_or_open_source():
    blob = "\n".join(path.read_text(encoding="utf-8", errors="ignore") for path in SITE.rglob("*") if path.suffix in {".html", ".txt", ".md", ".xml"})
    assert "MIT licence" not in blob and "MIT license" not in blob and "Open source engine" not in blob
    # mcp-remote is a separate project. Firecrawl's own license is not described here.
    assert "open-source edition" not in blob
