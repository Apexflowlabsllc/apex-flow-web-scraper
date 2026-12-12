Data packages
# Every open job at a company, straight from its own board.
LinkedIn and Indeed wall off their listings and forbid scraping. Most tech companies publish their open roles on a Greenhouse or Lever job board that is offered as a public feed for anyone to read, and the jobs package reads that feed: title, team, location, link, and pay where the company lists it.
Copy
curl https://webscraper.apexflowlabs.com/v1/packages/jobs \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" -H "Content-Type: application/json" \
  -d '{"company":"stripe","query":"engineer","location":"New York"}'

## Part of the reply (real board, read 22 November 2026)
{
  "company": "stripe",
  "board": "greenhouse",
  "open_jobs_total": 777,
  "jobs": [
    {
      "title": "Abuse Investigator",
      "location": "Seattle, San Francisco, New York City",
      "url": "https://stripe.com/jobs/search?gh_jid=8172510"
    }
  ]
}

## What comes back

Field | Detail | Source |
Open jobs | Title, team, location and the company's own link | The company's Greenhouse or Lever board |
Pay | Range and currency where the company publishes it (Lever boards often do) | The company's board |
Filters | Words in the title and a location | Applied by us; the full count is reported |

Endpoint: /v1/packages/jobs with company and optional query, location, limit (up to 100). MCP tool: company_jobs. Pair it with [the pay package](/glassdoor-salary-api.html) for what the job pays in that city. Every answer names its source and attribution.

## QuestionsWhich companies work?
Any company whose careers page runs on Greenhouse or Lever, which covers a large share of tech companies. Use the name in the board address, such as "stripe" in boards.greenhouse.io/stripe.Does it read LinkedIn or Indeed?
No. Those sites forbid scraping. This reads the company's own public board, which is where those sites copy listings from.What does it cost?
One credit when jobs come back. A name with no board, or a filter with no matches, costs nothing.

[Get 1,500 free credits every month →](/trial.html) [Read the package docs](/docs.html#packages)
Apex Flow Web Scraper, by Apex Flow Labs.[Integrations](/integrations/)[Docs](/docs.html)[Compare](/compare.html)[Terms](/terms.html)[Privacy](/privacy.html)

## Explore the Apex Flow network
Find your next store, studio, or tool from Apex Flow Labs.

Follow Apex Flow Labs[YouTube](https://www.youtube.com/@apexflowlabs)[Facebook](https://www.facebook.com/718185281388990)[Instagram](https://www.instagram.com/apexflowlabz/)[Pinterest](https://www.pinterest.com/apexflowlabz/)
