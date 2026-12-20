"""Strategic family cross-sell on the landing page and the signup, pricing, and API-key pages."""
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

PAGES = (
    "index.html",
    "trial.html",
    "thanks.html",
    "pricing.html",
    "plans.html",
    "dashboard.html",
)

OFFERS = (
    (
        "Apex Flow Digital",
        "Custom websites &amp; 24/7 AI Front Desk",
        "https://digital.apexflowlabs.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=digital",
    ),
    (
        "Apex Flow Shield",
        "Free website security scan &amp; hardening",
        "https://shield.apexflowlabs.com/scan/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=shield",
    ),
    (
        "Apex Flow AI Video",
        "AI social &amp; UGC video ads",
        "https://apexflowaivideogenerator.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=ai",
    ),
    (
        "Apex Flow Pulse",
        "AI search visibility tracking",
        "https://pulse.apexflowlabs.com/?utm_source=webscraper.apexflowlabs.com&utm_medium=apex_network&utm_campaign=family_crosssell&utm_content=pulse",
    ),
)


class _Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors = []

    def error(self, message):
        self.errors.append(message)


def _block(html):
    match = re.search(r'<section class="af-ecosystem"[\s\S]*?</section>', html)
    assert match, "missing cross-sell section"
    return match.group(0)


def test_cross_sell_is_on_landing_and_conversion_pages():
    for name in PAGES:
        html = (SITE / name).read_text(encoding="utf-8")
        assert html.count('class="af-ecosystem"') == 1, name
        assert 'href="/cross-sell.css"' in html, name
        block = _block(html)
        assert "Build, Protect &amp; Grow with Apex Flow" in block
        assert "utm_medium=apex_network" in block and "utm_campaign=family_crosssell" in block
        for title, offer, url in OFFERS:
            href = url.replace("&", "&amp;")
            assert title in block and offer in block and f'href="{href}"' in block, name
        lowered = block.lower()
        for banned in ("testimonial", "% off", "discount", "customers love", "limited time", "guaranteed"):
            assert banned not in lowered, (name, banned)
        parser = _Parser()
        parser.feed(block)


def test_network_standards_stay_in_place():
    index = (SITE / "index.html").read_text(encoding="utf-8")
    assert '"@type": "FAQPage"' in index or '"@type":"FAQPage"' in index
    assert 'class="afl-network-footer"' in index
    assert 'data-afl-site="webscraper"' in index
    vercel = (SITE / "vercel.json").read_text(encoding="utf-8")
    assert "Content-Security-Policy" in vercel
    assert "default-src 'self'" in vercel
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap:" in robots and "/llms.txt" in robots and "/llms-full.txt" in robots
    assert (SITE / "sitemap.xml").read_text(encoding="utf-8").count("<loc>") >= 51
    assert (SITE / "llms.txt").exists() and (SITE / "llms-full.txt").exists()
