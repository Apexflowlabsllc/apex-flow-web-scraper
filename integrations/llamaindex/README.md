# apex-flow-llamaindex

License: Business Source License 1.1 (see the repository `LICENSE`).

LlamaIndex reader for Apex Flow Web Scraper. Not published until the manual integrations workflow is run.

```python
from apex_flow_llamaindex import ApexFlowReader
docs = ApexFlowReader(api_key="rs_live_...").load_data("https://example.com")
```

Calls `POST /v2/scrape`. Install `llama-index-core` for `Document` objects.
