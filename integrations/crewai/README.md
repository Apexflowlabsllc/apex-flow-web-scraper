# apex-flow-crewai

License: Business Source License 1.1 (see the repository `LICENSE`).

CrewAI tool for Apex Flow Web Scraper. Not published until the manual integrations workflow is run.

```python
from apex_flow_crewai import apex_tool
tool = apex_tool()  # CrewAI tool when crewai is installed
```

`scrape_url` calls `POST /v2/scrape` with `APEX_SCRAPER_API_KEY`.
