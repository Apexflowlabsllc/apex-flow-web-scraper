"""llms.txt, pricing.md, and server.json come from one set of numbers."""
import json
from pathlib import Path

from rainbo_scrape.billing import COSTS
from rainbo_scrape.product_docs import render_llms, render_llms_full, render_pricing, render_switch_page
from rainbo_scrape.product_facts import BATCH_URLS, VERSION

ROOT = Path(__file__).resolve().parents[1]


def test_generated_docs_match_the_files_and_the_billing_tables():
    assert (ROOT / "site/llms.txt").read_text(encoding="utf-8") == render_llms()
    assert (ROOT / "site/llms-full.txt").read_text(encoding="utf-8") == render_llms_full()
    assert (ROOT / "site/pricing.md").read_text(encoding="utf-8") == render_pricing()
    assert (ROOT / "site/switch-from-firecrawl.html").read_text(encoding="utf-8") == render_switch_page()
    text = render_llms() + render_pricing() + render_switch_page()
    assert f"Product version {VERSION}" in text
    assert "0.2.0" not in render_llms()
    assert "25 more" not in text and "25 extra" not in text
    assert f"{COSTS['extract']} extra credits" in text
    assert "Proposal for the owner" in text and "4 credits" in text
    assert f"up to {BATCH_URLS} URLs" in text
    assert "audio and video" in text and "CAPTCHA" in text
    server = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    package = json.loads((ROOT / "sdk/node/package.json").read_text(encoding="utf-8"))
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert server["title"] == "Apex Flow Web Scraper" and "3D" not in server["title"]
    assert len(server["description"]) <= 100
    # Registry 0.13.3 published the optional-auth remote metadata independently.
    assert server["version"] == "0.13.3"
    assert VERSION == package["version"]
    assert f'version = "{VERSION}"' in pyproject and 'name = "apex-flow-web-scraper"' in pyproject
    assert "apex-scraper-mcp" in pyproject and not package.get("private")
    assert "apex-flow-web-scraper" in package["bin"]
    assert package["license"] == "BUSL-1.1"
    assert "Business Source License 1.1" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert server["_meta"]["io.modelcontextprotocol.registry/publisher-provided"]["license"] == "BUSL-1.1"
