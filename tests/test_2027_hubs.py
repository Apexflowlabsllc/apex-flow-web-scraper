"""2027 answer-first hubs, schema hygiene, canonicals, and crawler files."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
HUBS = (
    "best-ai-web-scrapers-for-ai-agents-2027.html",
    "firecrawl-apify-browse-ai-alternatives-2027.html",
)


def _html(name):
    return (SITE / name).read_text(encoding="utf-8")


def test_hubs_are_answer_first_with_tables_and_snippets():
    for name in HUBS:
        html = _html(name)
        assert "<h1>" in html and "2027" in html
        answers = re.findall(r'<h2>(.*?)</h2><p class="answer">(.*?)</p>', html)
        assert len(answers) >= 5
        for _question, answer in answers:
            words = answer.split()
            assert 40 <= len(words) <= 60, (name, len(words), answer)
        assert "<table>" in html
        assert "Firecrawl-compatible" in html
        assert "/v1/mcp" in html
        assert "Python SDK" in html or "hosted_client" in html
        assert "1,500 free credits" in html
        assert "from rainbo_scrape.hosted_client import Apex" in html
        assert "api_url=\"https://webscraper.apexflowlabs.com\"" in html
        assert "invent" not in html.lower() or "does not invent" in html or "Never invent" in html or "omit" in html.lower() or "Not listed" in html
        assert 'rel="canonical" href="https://webscraper.apexflowlabs.com/' + name + '"' in html
        assert "utm_" not in re.search(r'rel="canonical" href="([^"]+)"', html).group(1)


def test_hubs_have_required_jsonld():
    for name in HUBS:
        html = _html(name)
        blocks = [json.loads(block) for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html)]
        types = {block.get("@type") for block in blocks}
        assert {"Organization", "SoftwareApplication", "FAQPage", "BreadcrumbList"} <= types
        org = next(block for block in blocks if block.get("@type") == "Organization" and block.get("@id") == "https://webscraper.apexflowlabs.com/#org")
        parent = org["parentOrganization"]
        assert parent["@id"] == "https://www.apexflowlabs.com/#organization"
        assert parent["name"] == "Apexflow Labs LLC"
        app = next(block for block in blocks if block.get("@type") == "SoftwareApplication")
        features = " ".join(app["featureList"])
        assert "Firecrawl-compatible" in features and "Remote MCP" in features


def test_every_html_page_has_clean_canonical_and_schema():
    for path in SITE.rglob("*.html"):
        html = path.read_text(encoding="utf-8")
        match = re.search(r'rel="canonical" href="([^"]+)"', html)
        assert match, path
        assert "utm_" not in match.group(1) and "?" not in match.group(1)
        assert "BreadcrumbList" in html, path
        assert "SoftwareApplication" in html, path
        assert "Apexflow Labs LLC" in html, path
        assert "/canonical.js" in html, path


def test_hubs_are_registered_for_crawlers_and_agents():
    sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    llms = (SITE / "llms.txt").read_text(encoding="utf-8")
    full = (SITE / "llms-full.txt").read_text(encoding="utf-8")
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    for name in HUBS:
        url = "https://webscraper.apexflowlabs.com/" + name
        assert url in sitemap and url in llms and name in full
    for bot in ("OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Google-Extended", "Bingbot", "Applebot-Extended"):
        assert bot in robots
    assert "Sitemap: https://webscraper.apexflowlabs.com/sitemap.xml" in robots
    assert (SITE / "27592d237dd4491aba7a29312cf1fec8.txt").read_text(encoding="utf-8").strip() == "27592d237dd4491aba7a29312cf1fec8"


def test_hub_markdown_mirrors_exist():
    for name in HUBS:
        md = (SITE / name.replace(".html", ".md")).read_text(encoding="utf-8")
        assert "2027" in md and "Apex Flow Web Scraper" in md
