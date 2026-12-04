"""LangChain loader. langchain-core is optional until load() builds Document objects."""
import json
import os
import urllib.request


def scrape_markdown(url, api_key=None, base_url=None, timeout=90):
    key = api_key or os.environ.get("APEX_SCRAPER_API_KEY") or os.environ.get("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("Set APEX_SCRAPER_API_KEY")
    base = (base_url or os.environ.get("APEX_SCRAPER_API_BASE") or "https://webscraper.apexflowlabs.com").rstrip("/")
    payload = json.dumps({"url": url, "formats": ["markdown"], "origin": "python-sdk@apex-langchain"}).encode()
    request = urllib.request.Request(base + "/v2/scrape", data=payload, method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode())
    if not body.get("success"):
        raise RuntimeError(body.get("error") or "scrape failed")
    return body["data"]


class ApexFlowLoader:
    """Load one public URL as a LangChain document. Without langchain-core, load() returns dicts."""

    def __init__(self, url, api_key=None, base_url=None):
        self.url, self.api_key, self.base_url = url, api_key, base_url

    def load(self):
        data = scrape_markdown(self.url, self.api_key, self.base_url)
        content = data.get("markdown") or ""
        metadata = data.get("metadata") or {"source": self.url}
        try:
            from langchain_core.documents import Document
        except ImportError:
            return [{"page_content": content, "metadata": metadata}]
        return [Document(page_content=content, metadata=metadata)]
