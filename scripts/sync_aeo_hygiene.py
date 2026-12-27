"""Strengthen server-rendered schema, canonicals, breadcrumbs and agent files.

Run from the repository root: python3 scripts/sync_aeo_hygiene.py
Does not regenerate llms.txt from billing tables.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://webscraper.apexflowlabs.com"
ORG = (SITE / "jsonld/organization.json").read_text(encoding="utf-8").strip()
APP = (SITE / "jsonld/software-application.json").read_text(encoding="utf-8").strip()
CANONICAL_JS = '<script src="/canonical.js" defer></script>'
TODAY = "2026-12-27"
HUBS = (
    ("/best-ai-web-scrapers-for-ai-agents-2027.html", "0.9"),
    ("/firecrawl-apify-browse-ai-alternatives-2027.html", "0.9"),
)

ORG_SCRIPT = re.compile(
    r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"Organization","@id":"https://webscraper.apexflowlabs.com/#org".*?</script>',
    re.S,
)
APP_SCRIPT = re.compile(
    r'<script type="application/ld\+json">\{"@context":"https://schema.org","@type":"SoftwareApplication","@id":"https://webscraper.apexflowlabs.com/#app".*?</script>',
    re.S,
)
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)">')


def clean_canonical(href: str) -> str:
    href = href.split("#", 1)[0]
    if "?" not in href:
        return href
    base, query = href.split("?", 1)
    kept = [part for part in query.split("&") if part and not part.lower().startswith("utm_")]
    return base + (("?" + "&".join(kept)) if kept else "")


def page_name(path: Path, html: str) -> str:
    match = re.search(r"<title>(.*?)</title>", html, re.I | re.S)
    if match:
        return re.sub(r"\s+", " ", match.group(1)).split(" · ")[0].strip()
    return path.stem.replace("-", " ")


def canonical_for(path: Path, html: str) -> str:
    match = CANONICAL.search(html)
    if match:
        return clean_canonical(match.group(1))
    rel = path.relative_to(SITE).as_posix()
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return BASE + "/" + rel[: -len("index.html")]
    return BASE + "/" + rel


def breadcrumb_block(path: Path, html: str, canon: str) -> str:
    name = page_name(path, html)
    items = [{"@type": "ListItem", "position": 1, "name": "Apex Flow Web Scraper", "item": BASE + "/"}]
    rel = path.relative_to(SITE).as_posix()
    if rel != "index.html":
        if rel.startswith("integrations/") and rel != "integrations/index.html":
            items.append({"@type": "ListItem", "position": 2, "name": "Integrations", "item": BASE + "/integrations/"})
            items.append({"@type": "ListItem", "position": 3, "name": name, "item": canon})
        elif "2027" in rel or rel in {"compare.html", "faq.html"}:
            items.append({"@type": "ListItem", "position": 2, "name": "Compare", "item": BASE + "/compare.html"})
            items.append({"@type": "ListItem", "position": 3, "name": name, "item": canon})
        else:
            items.append({"@type": "ListItem", "position": 2, "name": name, "item": canon})
    payload = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False)
    return f'<script type="application/ld+json">{payload}</script>'


def upsert_schema(html: str, path: Path) -> str:
    canon = canonical_for(path, html)
    if CANONICAL.search(html):
        html = CANONICAL.sub(f'<link rel="canonical" href="{canon}">', html, count=1)
    else:
        html = html.replace("</title>", f'</title><link rel="canonical" href="{canon}">', 1)

    org_tag = f'<script type="application/ld+json">{ORG}</script>'
    app_tag = f'<script type="application/ld+json">{APP}</script>'
    if ORG_SCRIPT.search(html):
        html = ORG_SCRIPT.sub(org_tag, html, count=1)
    elif '"@id":"https://webscraper.apexflowlabs.com/#org"' not in html and '"@id": "https://webscraper.apexflowlabs.com/#org"' not in html:
        html = html.replace("</head>", org_tag + "</head>", 1)
    if APP_SCRIPT.search(html):
        html = APP_SCRIPT.sub(app_tag, html, count=1)
    elif '"@id":"https://webscraper.apexflowlabs.com/#app"' not in html and '"@id": "https://webscraper.apexflowlabs.com/#app"' not in html:
        html = html.replace("</head>", app_tag + "</head>", 1)

    crumb = breadcrumb_block(path, html, canon)
    if '"@type":"BreadcrumbList"' in html or '"@type": "BreadcrumbList"' in html:
        html = re.sub(
            r'<script type="application/ld\+json">\{"@context":\s*"https://schema.org",\s*"@type":\s*"BreadcrumbList".*?</script>',
            crumb,
            html,
            count=1,
            flags=re.S,
        )
    else:
        html = html.replace("</head>", crumb + "</head>", 1)

    if CANONICAL_JS not in html:
        html = html.replace("</head>", CANONICAL_JS + "</head>", 1)

    html = html.replace(
        '"parentOrganization": {"@type": "Organization", "@id": "https://www.apexflowlabs.com/#organization", "name": "Apex Flow Labs"',
        '"parentOrganization": {"@type": "Organization", "@id": "https://www.apexflowlabs.com/#organization", "name": "Apexflow Labs LLC"',
    )
    html = html.replace(
        '"parentOrganization":{"@type":"Organization","@id":"https://www.apexflowlabs.com/#organization","name":"Apex Flow Labs"',
        '"parentOrganization":{"@type":"Organization","@id":"https://www.apexflowlabs.com/#organization","name":"Apexflow Labs LLC"',
    )
    return html


def write_markdown(path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_llms_full", ROOT / "scripts" / "build_llms_full.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path.with_suffix(".md").write_text(module.h2t(path.read_text(encoding="utf-8")) + "\n", encoding="utf-8")


def update_sitemap():
    text = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    for loc, priority in HUBS:
        url = BASE + loc
        row = f"  <url><loc>{url}</loc><lastmod>{TODAY}</lastmod><priority>{priority}</priority></url>"
        if url in text:
            text = re.sub(rf"  <url><loc>{re.escape(url)}</loc>.*?</url>", row, text)
        else:
            text = text.replace("</urlset>", row + "\n</urlset>")
    (SITE / "sitemap.xml").write_text(text, encoding="utf-8")


def update_llms():
    path = SITE / "llms.txt"
    text = path.read_text(encoding="utf-8")
    block = (
        "\n## 2027 comparison hubs\n"
        "- Best AI web scrapers for AI agents 2027: https://webscraper.apexflowlabs.com/best-ai-web-scrapers-for-ai-agents-2027.html\n"
        "- Firecrawl, Apify and Browse AI alternatives 2027: https://webscraper.apexflowlabs.com/firecrawl-apify-browse-ai-alternatives-2027.html\n"
        "- These hubs list verified Apex capabilities only. They do not invent competitor prices or unpublished benchmarks.\n"
    )
    if "best-ai-web-scrapers-for-ai-agents-2027.html" not in text:
        text = text.rstrip() + "\n" + block
        path.write_text(text, encoding="utf-8")


def update_llms_full():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_llms_full", ROOT / "scripts" / "build_llms_full.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    (SITE / "llms-full.txt").write_text(module.build(SITE), encoding="utf-8")


def main():
    for path in sorted(SITE.rglob("*.html")):
        original = path.read_text(encoding="utf-8")
        updated = upsert_schema(original, path)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
        if path.name in {
            "best-ai-web-scrapers-for-ai-agents-2027.html",
            "firecrawl-apify-browse-ai-alternatives-2027.html",
        }:
            write_markdown(path)
    update_sitemap()
    update_llms()
    update_llms_full()
    print("hygiene synced")


if __name__ == "__main__":
    main()
