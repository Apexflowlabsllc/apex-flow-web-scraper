# Apex Flow Web Scraper

Use these tools when a task needs the content of a public web page, PDF or Word file.

- `scrape_page` reads one URL as Markdown. Use `outputs=["data","evidence"]` with CSS `fields` to pull exact values.
- `map_site` lists a site's public URLs; `crawl_site` reads many pages in the background.
- `web_search` finds pages; pass a result URL to `scrape_page`.
- `check_changes` re-reads pages and returns only what changed.

`scrape_page`, `map_site` and `web_search` work without an account. For the other tools and higher limits, get a free key (1,000 credits) at https://webscraper.apexflowlabs.com/trial.html and add it to the server entry in your Gemini settings as a header: `"headers": {"Authorization": "Bearer YOUR_KEY"}`.

Docs: https://webscraper.apexflowlabs.com/docs.html
