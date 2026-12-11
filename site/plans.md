Compare plans
Plans

# Compare plans, credit by credit.

Every plan below buys the same credits at the same per-page price. Pick by volume. The Firecrawl list prices are shown beside ours with the date we read them; where they are ahead, the table says so.

## Apex plans

|  | Free trial | Project Pass | Starter | Growth | Scale |
|---|---|---|---|---|---|
| Price | $0, once | $5, once | $49 / month | $199 / month | $359 / month |
| Credits | 1,000 once | 10,000, valid 30 days | 100,000 / month | 500,000 / month | 1,000,000 / month |
| Per 1,000 plain pages | n/a | $0.50 | $0.49 | $0.40 | $0.36 |
| Simultaneous page scrapes | 2 | 6 | 6 | 12 | 20 |
| Crawl page cap | 10 | 100 | 100 | 500 | 1,000 |
| Batch size | 10 URLs | 10 URLs | 10 URLs | 10 URLs | 10 URLs |
| Subscription or renewal | No | No | Monthly, cancel any time | Monthly, cancel any time | Monthly, cancel any time |
| Charged when credits run out | Never | Never | Never | Never | Never |

Source: [pricing.md](/pricing.md), the machine-readable copy of our billing tables. The trial is limited to one per network. AI schema extraction is for paid plans only.

## What a page costs

| Request | Credits | Notes |
|---|---|---|
| Plain page, PDF or Word file | 1 | Per page returned. |
| Page rendered in a browser | 3 | Screenshots are rendered pages, so also 3. |
| Data package answer | 1 | House prices, rent, pay, mortgage rates, NPR headlines, company jobs. |
| CSS field extraction | 0 extra | Fields you pick with CSS selectors. |
| AI schema extraction | +150 (paid plans) | The published price today. Cheaper pricing is a proposal only. |
| Non-empty site map | 1 |  |
| Saved-page search | 0 | Your latest 100 scraped URLs. |
| Page that returns an error status | 0 | Measured on 5 of 5 test URLs: 404, 403, 500, a missing page, an unresolvable host. |

## Against Firecrawl list prices

Firecrawl bills credits per page as well. Prices below are from Firecrawl's public pricing page as we recorded it on 11 December 2026, at monthly billing. They change; check the page before you decide.

| Credits per month | Apex | Firecrawl | Firecrawl simultaneous requests |
|---|---|---|---|
| 5,000 (Firecrawl Hobby) | No plan this small; Project Pass is 10,000 credits for $5, once | $19 / month = $3.80 per 1,000 | 5 |
| 100,000 | Starter $49 = $0.49 per 1,000 | Standard $99 = $0.99 per 1,000 | 25 |
| 500,000 | Growth $199 = $0.40 per 1,000 | Growth $399 = $0.80 per 1,000 | 50 |
| 1,000,000 | Scale $359 = $0.36 per 1,000 | Scale $749 = $0.75 per 1,000 | 100 |

Credits are not identical units. Firecrawl charges extra credits for some formats (for example structured JSON) and lists 1 credit for a page that returns a 403 or 404 on its [billing page](https://docs.firecrawl.dev/billing). Compare your own workload.

## Where Firecrawl is ahead

- A free allowance of 1,000 credits every month. Ours is 1,000 credits once.
- More simultaneous requests on the larger plans: 100 on its Scale plan against our 20.
- SOC 2 Type II (its security page, renewal in progress when we read it). We do not have a SOC 2 report.
- A stateful browser, a larger catalogue of ready-made data sources and more SDK languages.

We have not run a controlled pass-rate or speed comparison that we are willing to publish, so this page makes no such claim. Our own measured numbers are on the [pricing page](/pricing.html).

[Get 1,000 free credits →](/trial.html) [Read the API docs](/docs.html)
