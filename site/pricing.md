Pricing
Pricing

# Pay for pages that came back.

One credit table with three numbers that matter: a plain page is 1 credit, a rendered page is 3, and a page that returns an error status is 0. No per-site multipliers. No overage bill.

## Start small, or do not subscribe at all

| Plan | Price | Credits | Per 1,000 plain pages |
|---|---|---|---|
| Free trial | $0, once | 1,000 (one per network, no card) | n/a |
| Project Pass | $5, once | 10,000, valid 30 days, no renewal | $0.50 |
| Starter | $49 / month | 100,000 | $0.49 |
| Growth | $199 / month | 500,000 | $0.40 |
| Scale | $359 / month | 1,000,000 | $0.36 |

Side-by-side limits and the Firecrawl list-price comparison are on the [plans page](/plans.html).

## What we bill, and what we do not

| Situation | Credits charged | Evidence |
|---|---|---|
| A page that returns content | 1 (plain) or 3 (rendered) | Billing tables in [pricing.md](/pricing.md). |
| A URL that returns an error status (404, 403, 500) or cannot be reached | 0 | Measured 11 December 2026: 5 of 5 error URLs in our 100-URL test set were charged 0 credits. |
| A scrape that fails before returning anything | Reserved credits are returned | Billing rule in [pricing.md](/pricing.md). |
| Running out of credits | Requests stop; nothing is charged | No automatic overage on any plan. |

**Empty reads.** A page whose content only appears after JavaScript runs can come back thin. In the same test run, one such page (`quotes.toscrape.com/js-delayed`) was rendered, returned without its content, and was still charged 3 credits. A rule that returns these at zero credits with a clear "render required" reply is built and is not live yet, so today we do not promise that empty reads are free.

## Credits per successful page, measured

We ran the same 100 public URLs through the hosted API on 11 December 2026: one attempt per URL, fresh fetch, operator key. 95 URLs were scored (5 robots and login-wall URLs are reported separately). **88 of 95 passed our content check. The run charged 98 credits, which is 1.11 credits per page that passed.** That figure includes 3-credit renders on JavaScript pages and the 3 credits spent on the page that came back empty.

Seven URLs failed: two bot-wall refusals, two PDFs over our 100-page limit, one wrong-content page, one empty feed and the empty JavaScript page above. Operator keys have higher limits than a free trial key, so your numbers may differ. Run the same set yourself: the test harness and the per-URL results are in the repository.

## What is not on this page

- A cost estimate before you run a request and a per-request credit ceiling: planned, not live.
- A free allowance every month: planned. Today the trial is 1,000 credits once.
- A claim that Apex passes more pages or answers faster than any other service. We have not run a comparison we are willing to publish.

[Get 1,000 free credits →](/trial.html) [Read the API docs](/docs.html) [Compare plans](/plans.html)
