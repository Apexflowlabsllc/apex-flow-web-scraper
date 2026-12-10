# Does a web scraper have to obey robots.txt?

*Rules we publish · updated 10 December 2026 · [HTML version](https://webscraper.apexflowlabs.com/does-a-scraper-obey-robots.html)*

Yes. A scraper should read robots.txt and stop where the site says stop, and Apex Flow Web Scraper obeys robots.txt on every crawl rather than trying to get past bot protection. In the benchmark run published on this site, 30 public URLs were attempted against 94 checks: two URLs were refused by robots.txt, which the crawl obeyed, and two were stopped by bot walls, which we do not evade. That means a page you can open in your own browser can still come back refused by the API, and that is intended behaviour rather than a bug. When a page is disallowed, the honest options are permission from the site owner, an official API, or the Internet Archive fallback that this product lists as a feature.

## What does robots.txt actually control?

robots.txt is a plain-text file at the root of a site that tells automated clients which paths they may request. It is a stated instruction from the site owner, not a technical wall, so honouring it is a choice the client makes. Apex Flow Web Scraper makes that choice per request, and the crawl reports the refusal instead of working around it.

## What happened in our own run?

Two URLs of the 30 were refused by robots.txt, and the crawl obeyed. Two more were stopped by bot protection, and we do not evade those walls either. The method and the tables are in [BENCHMARK-2026-11-05.md](https://github.com/Apexflowlabsllc/apex-flow-web-scraper/blob/main/BENCHMARK-2026-11-05.md).

## Why does a page work in my browser and fail in the API?

Your browser is one client with its own rules; a hosted API is another. A robots.txt disallow aimed at crawlers, a bot wall that challenges automated clients, or a page that needs a logged-in session will all produce a refusal for the API while the page still renders for you. The refusal is returned to you rather than hidden.

## What are the honest options when a page is disallowed?

Ask the site owner for permission, use an official API where the site publishes one, or rely on a permitted archive copy where a lawful one exists. What we do not do is dress up evasion as a feature.

[Get 1,000 free credits →](https://webscraper.apexflowlabs.com/trial.html) · [Read the API docs](https://webscraper.apexflowlabs.com/docs.html)
