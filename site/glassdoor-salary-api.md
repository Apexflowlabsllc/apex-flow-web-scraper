Data packages
# Pay for any job, in any US metro.
Glassdoor sits behind a bot wall and its terms forbid scraping. Our pay package returns pay for about 800 jobs in every US metro from the government's own employer survey, which you may use and resell: median, mean, the 10th to 90th percentile and how many people do the job.
Copy
curl https://webscraper.apexflowlabs.com/v1/packages/pay \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" -H "Content-Type: application/json" \
  -d '{"job":"software developer","region":"Seattle, WA"}'

## Part of the reply (real data)
{
  "region": "Seattle-Tacoma-Bellevue, WA",
  "jobs": [
    {
      "title": "Software Developers",
      "employed": 72730,
      "annual": {
        "median": 169340,
        "mean": 181040,
        "p10": 105060,
        "p25": 136010,
        "p75": 211590,
        "p90": "239200+"
      }
    }
  ]
}

## What comes back

Field | Detail | Source |
Annual pay | Median, mean, 10th, 25th, 75th and 90th percentile | BLS OEWS, May 2024 (public domain) |
Hourly median | For every job with a published figure | BLS OEWS, May 2024 |
Jobs in the metro | How many people hold the job there | BLS OEWS, May 2024 |

Endpoint: /v1/packages/pay with job, region and optional limit (up to 20 closest job titles). MCP tool: job_pay. Every answer names its source and attribution.

## QuestionsIs this the same as Glassdoor salaries?
No. Glassdoor collects reports from employees; this is a survey of about 1.1 million employers run by the U.S. Bureau of Labor Statistics. It covers every metro and is not limited by how many people posted.How current is it?
May 2024, the latest release. The government publishes a new year every spring and we update the table when it does.What does it cost?
One credit an answer. A list of possible metro names, when your question matches more than one, is free.

[Get 1,500 free credits every month →](/trial.html) [Read the package docs](/docs.html#packages)
Apex Flow Web Scraper, by Apex Flow Labs.[Integrations](/integrations/)[Docs](/docs.html)[Compare](/compare.html)[Terms](/terms.html)[Privacy](/privacy.html)

## Explore the Apex Flow network
Find your next store, studio, or tool from Apex Flow Labs.

Follow Apex Flow Labs[YouTube](https://www.youtube.com/@apexflowlabs)[Facebook](https://www.facebook.com/718185281388990)[Instagram](https://www.instagram.com/apexflowlabz/)[Pinterest](https://www.pinterest.com/apexflowlabz/)
