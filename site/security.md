Trust · 4 December 2026
# Security

This page describes the hosted service. It is not a SOC 2 report. Apex Flow Labs has not completed a SOC 2 audit.

## Keys and accounts
API keys are stored as hashes. The service can show a key again only after a checkout or browser credential check. The direct free trial stores no email.

## Page content
The service fetches the public URL you submit and keeps the text needed to return the result and to report what changed since your last read. Page text is data, not instructions to the model. We do not solve CAPTCHAs, rotate proxies, or disguise the crawler.

## Retention
Usage rows record the time, account, kind and credit count. Change tracking keeps the previous copy for that account and URL. Send fallback none when you do not want an archive copy. There is no separate zero-data-retention flag yet.

## Sub-processors
- Stripe, for paid checkout. Card numbers stay with Stripe.
- DeepSeek and OpenRouter, only when a paid request asks for model extraction.
- Brave Search, only when the operator has set a web-search key and a request uses web search.

The privacy policy is at [/privacy.html](/privacy.html).

[Get 1,000 free credits →](/trial.html) [Read the API docs](/docs.html)
