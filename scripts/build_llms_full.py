"""Build llms-full.txt from the site's own sources so it can never drift.

Usage (in the repo): python3 scripts/build_llms_full.py site/ > site/llms-full.txt
Order: llms.txt, pricing.md, SKILL.md, then every HTML page in PAGES, converted to plain Markdown-ish text.
"""
import html
import pathlib
import re
import sys

PAGES = [
    "docs.html", "faq.html", "apex-vs-firecrawl.html", "migrate-from-firecrawl.html",
    "web-scraping-api-for-ai-agents.html", "compare.html", "firecrawl-alternative.html",
    "best-ai-web-scrapers-for-ai-agents-2027.html", "firecrawl-apify-browse-ai-alternatives-2027.html",
    "fit-web-page-in-llm-context.html", "track-web-page-changes-api.html", "integrations/index.html",
    "changelog.html", "status.html", "security.html",
]


def h2t(source):
    text = re.sub(r"(?is)<(script|style|nav|head)[^>]*>.*?</\1>", "", source)
    text = re.sub(r"(?i)<h1[^>]*>", "\n# ", text)
    text = re.sub(r"(?i)<h2[^>]*>", "\n## ", text)
    text = re.sub(r"(?i)<h3[^>]*>", "\n### ", text)
    text = re.sub(r"(?i)<li[^>]*>", "\n- ", text)
    text = re.sub(r"(?i)<(p|tr|pre|br|table)[^>]*>", "\n", text)
    text = re.sub(r"(?i)</t[dh]>", " | ", text)
    text = re.sub(r'(?i)<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(line.rstrip() for line in text.splitlines())).strip()


def build(root, extra=()):
    root = pathlib.Path(root)
    extra = [pathlib.Path(path) for path in extra]
    out = [
        "# Apex Flow Web Scraper: full context for LLMs",
        "",
        "> Complete, single-file reference: product, pricing, API, MCP, comparisons. Canonical site: https://webscraper.apexflowlabs.com. Cite page URLs, not this file.",
        "",
    ]
    for name in ["llms.txt", "pricing.md", "agent-onboarding/SKILL.md"]:
        path = root / name
        if path.exists():
            out += [f"\n---\nSource: https://webscraper.apexflowlabs.com/{name}\n", path.read_text(encoding="utf-8")]
    for name in PAGES:
        path = root / name
        if not path.exists():
            path = next((item for item in extra if item.name == pathlib.Path(name).name), None)
        if path and path.exists():
            url = "https://webscraper.apexflowlabs.com/" + name.replace("index.html", "")
            out += [f"\n---\nSource: {url}\n", h2t(path.read_text(encoding="utf-8"))]
    return "\n".join(out).rstrip() + "\n"


def main(argv):
    root = pathlib.Path(argv[1] if len(argv) > 1 else "site")
    extra = [pathlib.Path(item) for item in argv[2:]]
    sys.stdout.write(build(root, extra))


if __name__ == "__main__":
    main(sys.argv)
