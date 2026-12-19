Measured 19 December 2026
# Benchmarks

These numbers are from our own run. They are not a third-party leaderboard entry.

- 19 December 2026, our own run on the live hosted API: 100-URL set v1.0, 95 scored, one attempt per URL, cache off. 92 of 95 read correctly (96.8%). Median 0.87 s per page, 95th percentile 6.9 s. 100 credits charged, 1.09 per page that passed. The 3 misses: 2 news sites that refused automated reads and 1 page whose content appears only after a long script delay. Sites that refuse, and the Internet Archive fallback, can take 10 to 25 seconds.
- 5 November 2026, 24 public URLs with hand-written references, one run each: Apex passed 91 of 93 checks. Firecrawl's free tier, on the same URLs, passed 85 of 93. Apex scored higher on 6 pages, tied on 18, and lower on none.
- A wider pass of 30 URLs and 94 checks is described in the comparison: 92 of 94 Markdown fidelity checks, median 1.45 seconds. Two URLs were refused by robots.txt, which the crawl obeyed, and two by bot walls. We do not evade those walls.

Method and tables: [BENCHMARK-2026-11-05.md](https://github.com/Apexflowlabsllc/apex-flow-web-scraper/blob/main/BENCHMARK-2026-11-05.md). Re-run that file when you want a newer number. This page should be updated in the same change.

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
