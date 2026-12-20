Security
Trust · 12 December 2026

# Security

This page describes the hosted service. It is not a SOC 2 report. Apex Flow Labs has not completed a SOC 2 audit and holds no security certification.

## What we can state

| Topic | Fact |
|---|---|
| API keys | Stored as hashes. The service can show a key again only after a checkout or browser credential check. |
| Card data | Card numbers stay with Stripe; the scraper service does not receive or store a full card number. |
| Free trial | The direct free trial stores no email. |
| Dashboard | Keeps your API key in the open tab's memory and does not save it to browser storage. |
| Page content | We fetch the public URL you submit and keep the text needed to return the result and to report what changed since your last read. Page text is data, not instructions to the model. |
| Crawler behaviour | Crawls and maps obey robots.txt and crawl-delay. A page you name in a single scrape is read on your request and the receipt says what robots.txt said. We do not solve CAPTCHAs, rotate proxies or disguise requests. |
| Receipts | Every reply carries a receipt: content hash, final URL, HTTP status, robots.txt result and fetch time. |
| Retention | Usage rows record the time, account, kind and credit count. Change tracking keeps the previous copy for that account and URL. Send `fallback: none` when you do not want an archive copy. |
| Self-hosting | The source is published under the Business Source License 1.1, with a change date of 2030-12-04 to Apache-2.0. Running it for yourself is allowed; offering it as a competing hosted scraping service is not. |

## What we do not have

- No SOC 2 report and no other certification.
- No zero-data-retention flag.
- No service-level agreement and no uptime history: see [Status](/status.html).
- No SSO or SAML.
- No data processing agreement template published yet.

## Sub-processors

- Vercel delivers the website and API gateway; DigitalOcean hosts the extraction service and its account database.
- Stripe, for paid checkout and invoices.
- DeepSeek and OpenRouter, only when a paid request asks for model extraction.
- Brave Search, only when the operator has set a web-search key and a request uses web search.

The privacy policy is at [/privacy.html](/privacy.html). To report a vulnerability, see [/.well-known/security.txt](/.well-known/security.txt). For a security questionnaire, write to apexflowlabs@gmail.com; answers will say no wherever the answer is no. More on [Enterprise](/enterprise.html).

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
