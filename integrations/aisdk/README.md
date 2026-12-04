# apex-scraper-aisdk

License: Business Source License 1.1. See the repository `LICENSE`.

```js
import { tool } from "ai";
import { apexScraper } from "apex-scraper-aisdk";

const apex = apexScraper({ apiKey: process.env.APEX_SCRAPER_API_KEY });
const tools = Object.fromEntries(Object.entries(apex.tools).map(([name, spec]) => [name, tool(spec)]));
```

Not published. The owner runs the integrations workflow after adding this package to it.
