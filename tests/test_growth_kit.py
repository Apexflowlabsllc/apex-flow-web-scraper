"""IndexNow ownership file and the network growth kit on landing and conversion pages."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
KEY = "27592d237dd4491aba7a29312cf1fec8"
PAGES = (
    "index.html",
    "trial.html",
    "thanks.html",
    "pricing.html",
    "plans.html",
    "dashboard.html",
)
TAG = '<script src="https://www.apexflowlabs.com/af-growth.js" defer></script>'
HOSTS = (
    "www.apexflowlabs.com",
    "googletagmanager.com",
    "google-analytics.com",
    "analytics.google.com",
    "clarity.ms",
    "c.bing.com",
    "stats.g.doubleclick.net",
)
DIRECTIVES = ("script-src", "img-src", "connect-src", "frame-src")


def _csp():
    config = json.loads((SITE / "vercel.json").read_text(encoding="utf-8"))
    found = []
    for rule in config["headers"]:
        for header in rule["headers"]:
            if header["key"] == "Content-Security-Policy":
                found.append(header["value"])
    assert found, "missing Content-Security-Policy"
    return found


def test_indexnow_key_file_is_the_key_itself():
    raw = (SITE / f"{KEY}.txt").read_bytes()
    assert raw == KEY.encode("ascii")


def test_growth_kit_is_deferred_on_landing_and_conversion_pages():
    for name in PAGES:
        html = (SITE / name).read_text(encoding="utf-8")
        assert html.count(TAG) == 1, name
        assert 'href="/growth.css"' in html, name
        assert 'class="af-ecosystem"' in html, name


def test_public_csp_names_the_growth_hosts():
    for policy in _csp():
        parts = {item.split(" ", 1)[0]: item for item in policy.split("; ") if item}
        for directive in DIRECTIVES:
            clause = parts[directive]
            for host in HOSTS:
                assert host in clause, (directive, host)
        assert "default-src 'self'" in policy
