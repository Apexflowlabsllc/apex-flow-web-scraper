# apex-flow-langchain

LangChain document loader for Apex Flow Web Scraper. Not published until the manual integrations workflow is run.

```python
from apex_flow_langchain import ApexFlowLoader
docs = ApexFlowLoader("https://example.com", api_key="rs_live_...").load()
```

The loader calls `POST /v2/scrape`. Install `langchain-core` to receive `Document` objects; without it, `load()` returns dicts.
