"""LlamaIndex reader. llama-index-core is optional until load_data() builds Document objects."""
import json
import os
import urllib.request


def scrape_markdown(url, api_key=None, base_url=None, timeout=90):
    key = api_key or os.environ.get("APEX_SCRAPER_API_KEY") or os.environ.get("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("Set APEX_SCRAPER_API_KEY")
    base = (base_url or os.environ.get("APEX_SCRAPER_API_BASE") or "https://webscraper.apexflowlabs.com").rstrip("/")
    payload = json.dumps({"url": url, "formats": ["markdown"], "origin": "python-sdk@apex-llamaindex"}).encode()
    request = urllib.request.Request(base + "/v2/scrape", data=payload, method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode())
    if not body.get("success"):
        raise RuntimeError(body.get("error") or "scrape failed")
    return body["data"]


class ApexFlowReader:
    """Read one public URL for LlamaIndex. Without llama-index-core, load_data() returns dicts."""

    def __init__(self, api_key=None, base_url=None):
        self.api_key, self.base_url = api_key, base_url

    def load_data(self, url):
        data = scrape_markdown(url, self.api_key, self.base_url)
        content = data.get("markdown") or ""
        metadata = data.get("metadata") or {"source": url}
        try:
            from llama_index.core import Document
        except ImportError:
            return [{"text": content, "metadata": metadata}]
        return [Document(text=content, metadata=metadata)]
