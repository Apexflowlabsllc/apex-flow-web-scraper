Migration guide · about 5 minutes · ships with the Firecrawl-compatible API

# Switch from Firecrawl to Apex in one line

Apex accepts Firecrawl-shaped requests at the same paths. Keep the official Firecrawl SDK or MCP server, change the base URL and the key, and pay $49 a month for 100,000 plain pages instead of $99, with failed pages free.

## Python
from firecrawl import Firecrawl
app = Firecrawl(api_key="APEX_KEY", api_url="https://webscraper.apexflowlabs.com")
doc = app.scrape("https://example.com", formats=["markdown"])

## Node.js
import Firecrawl from "firecrawl"; // npm install firecrawl (the older @mendable/firecrawl-js works the same)
const app = new Firecrawl({ apiKey: process.env.APEX_KEY, apiUrl: "https://webscraper.apexflowlabs.com" });
const doc = await app.scrape("https://example.com", { formats: ["markdown"] });

## curl
curl https://webscraper.apexflowlabs.com/v2/scrape \
  -H "Authorization: Bearer $APEX_KEY" -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","formats":["markdown"]}'

## firecrawl-mcp (Claude, Cursor, Windsurf)
{ "mcpServers": { "web": { "command": "npx", "args": ["-y", "firecrawl-mcp"],
  "env": { "FIRECRAWL_API_KEY": "APEX_KEY", "FIRECRAWL_API_URL": "https://webscraper.apexflowlabs.com" } } } }

Or use the native Apex MCP server: https://webscraper.apexflowlabs.com/v1/mcp with Authorization: Bearer APEX_KEY. It adds change tracking, token-budget reads and archive fallback.

## LangChain, LlamaIndex, CrewAI, n8n
Their Firecrawl loaders accept an api_url. Set it to https://webscraper.apexflowlabs.com. Native Apex packages: see [integrations](/integrations/).

## What maps 1:1

Firecrawl | Apex |

POST /v2/scrape · formats markdown, links, screenshot, json | Supported |

POST /v2/batch/scrape, /v2/crawl, GET status, DELETE | Supported. A synchronous batch is 10 URLs; a larger async batch is a separate job. |

POST /v2/map | Supported |

POST /v2/search | Supported for web results when the operator has set a search provider. Otherwise the code is not_configured. |

maxAge, onlyMainContent true, fastMode false, actions click/scroll/wait/type/screenshot | Supported |

html, rawHtml, summary, branding, audio, video, ignoreRobotsTxt, enhanced proxy, CAPTCHA solving | Rejected with success false and code unsupported_feature. Nothing is silently ignored. This service does not solve CAPTCHAs or rotate proxies. |

## What gets better
- Failed pages are free. Firecrawl bills 403 and 404 pages.
- No overage: requests stop when credits run out.
- Every scrape reports what changed since your last read.
- Every result carries a receipt of how the page was read.

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
