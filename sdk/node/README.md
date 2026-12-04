# apex-flow-web-scraper

License: Business Source License 1.1 (`BUSL-1.1`). See the repository `LICENSE`.

Node client and MCP server for [Apex Flow Web Scraper](https://webscraper.apexflowlabs.com).

```js
import { Apex } from "apex-flow-web-scraper/hosted.mjs";
const page = await new Apex().scrape("https://example.com", { outputs: ["markdown"] });
```

`npx apex-flow-web-scraper` speaks MCP on stdin. Set `APEX_SCRAPER_API_KEY` (an `rs_live_` key). `FIRECRAWL_API_KEY` is accepted as the same secret. The tools include `firecrawl_scrape`, `firecrawl_crawl`, `firecrawl_map`, `firecrawl_search`, and `firecrawl_batch_scrape`, which call `https://webscraper.apexflowlabs.com/v2`.

To point an existing Firecrawl SDK here, change only the base URL. See https://webscraper.apexflowlabs.com/switch-from-firecrawl.html.
