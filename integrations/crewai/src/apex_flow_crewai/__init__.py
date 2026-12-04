"""CrewAI tool. crewai is optional; scrape_url() always calls the hosted API."""
import json
import os
import urllib.request


def scrape_markdown(url, api_key=None, base_url=None, timeout=90):
    key = api_key or os.environ.get("APEX_SCRAPER_API_KEY") or os.environ.get("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("Set APEX_SCRAPER_API_KEY")
    base = (base_url or os.environ.get("APEX_SCRAPER_API_BASE") or "https://webscraper.apexflowlabs.com").rstrip("/")
    payload = json.dumps({"url": url, "formats": ["markdown"], "origin": "python-sdk@apex-crewai"}).encode()
    request = urllib.request.Request(base + "/v2/scrape", data=payload, method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode())
    if not body.get("success"):
        raise RuntimeError(body.get("error") or "scrape failed")
    return body["data"].get("markdown") or ""


def scrape_url(url: str) -> str:
    """Read one public page as Markdown."""
    return scrape_markdown(url)


def apex_tool():
    """Return a CrewAI tool when crewai is installed, otherwise the plain function."""
    try:
        from crewai.tools import tool
    except ImportError:
        scrape_url.name = "apex_scrape"
        return scrape_url
    return tool("apex_scrape")(scrape_url)
