Data packages
# Housing data for any US metro, in one call.
Zillow's terms forbid automated reading and reuse of its pages, so scraping it is a dead end for a product. Our home package answers the same questions from data you may use and resell: the house price trend, monthly rent for a studio to a 4-bedroom, and this week's mortgage rates.
Copy
curl https://webscraper.apexflowlabs.com/v1/packages/home \
  -H "Authorization: Bearer $APEX_SCRAPER_API_KEY" -H "Content-Type: application/json" \
  -d '{"region":"Phoenix, AZ"}'

## Part of the reply (rents, real data)
{
  "region": "Phoenix-Mesa-Chandler, AZ MSA",
  "year": "FY2026",
  "monthly_rent": {
    "studio": 1457,
    "1_bedroom": 1583,
    "2_bedroom": 1839,
    "3_bedroom": 2452,
    "4_bedroom": 2720
  }
}

## What comes back

Field | Detail | Source |
House price trend | Latest quarter, 1-year and 5-year change, quarterly series | Federal Housing Finance Agency (public domain) |
Rent by bedroom count | Studio to 4 bedrooms, every metro and county area | HUD Fair Market Rents FY2026 (public domain) |
Mortgage rates | 30- and 15-year fixed, this week, a year ago, last 8 weeks | Freddie Mac PMMS (used with attribution) |

Separate calls: /v1/packages/housing, /v1/packages/rent, /v1/packages/mortgage-rates. MCP tools: home_report, rent_prices, mortgage_rates, house_prices. Every answer names its source and attribution.

## QuestionsCan I scrape Zillow with it?
A Zillow page you name is fetched like any page, but Zillow's terms forbid automated use and reuse, and it often refuses automated readers. The home package gives you the numbers people go to Zillow for, from sources whose terms allow it.Is this a Zestimate?
No. The house price figure is an index of how prices in the metro moved (compare periods), not a value for one house. Rents are dollar figures by bedroom count.What does it cost?
One credit an answer: about $0.00049 on the $49 Starter plan. A list of possible place names, when your question matches more than one, is free.

[Get 1,500 free credits every month →](/trial.html) [Read the package docs](/docs.html#packages)
Apex Flow Web Scraper, by Apex Flow Labs.[Integrations](/integrations/)[Docs](/docs.html)[Compare](/compare.html)[Terms](/terms.html)[Privacy](/privacy.html)

## Explore the Apex Flow network
Find your next store, studio, or tool from Apex Flow Labs.

Follow Apex Flow Labs[YouTube](https://www.youtube.com/@apexflowlabs)[Facebook](https://www.facebook.com/718185281388990)[Instagram](https://www.instagram.com/apexflowlabz/)[Pinterest](https://www.pinterest.com/apexflowlabz/)
