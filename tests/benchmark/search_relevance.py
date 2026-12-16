"""Opt-in Apex-vs-Firecrawl search benchmark; each live request can consume credits.

Run against a staging Apex endpoint first. The script refuses to issue requests
without --run-live. Output URLs/latencies, plus target hit@5 and reciprocal rank.
Targets are official sources for specific navigational questions, not a judgment
of every relevant result. Inspect full rankings manually before declaring a win.
"""
import argparse
import json
import os
import statistics
import time
import urllib.request
from urllib.parse import urlsplit

CASES = [
    ("Stripe Python webhook signature verification endpoint signing secret", "docs.stripe.com", "/webhooks"),
    ("Next.js App Router route handlers route.ts documentation", "nextjs.org", "/docs"),
    ("Supabase Row Level Security policies Postgres auth.uid documentation", "supabase.com", "/docs"),
    ("GitHub REST API create pull request endpoint documentation", "docs.github.com", "/rest/pulls"),
    ("Python asyncio timeout context manager docs", "docs.python.org", "/library/asyncio-task"),
    ("Apple App Store Connect app review guidelines", "developer.apple.com", "/app-store/review/guidelines"),
    ("Google Play Billing subscription purchase verification developer documentation", "developer.android.com", "/google/play/billing"),
    ("Vercel environment variables deployment documentation", "vercel.com", "/docs"),
    ("Expo React Native push notifications setup documentation", "docs.expo.dev", "/push-notifications"),
    ("Brave Search API web search reference", "api-dashboard.search.brave.com", "/api-reference"),
    ("PostgreSQL full text search ranking ts_rank official documentation", "postgresql.org", "/docs"),
    ("SQLite FTS5 bm25 ranking documentation", "sqlite.org", "/fts5"),
]


def fetch(base, key, query):
    url = base.rstrip("/") + "/v2/search"
    request = urllib.request.Request(url, method="POST",
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        data=json.dumps({"query": query, "limit": 5}).encode())
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=45) as response:
        body = json.load(response)
    if not body.get("success"):
        raise RuntimeError("search provider reported a failure")
    rows = body.get("data")
    if isinstance(rows, dict):
        rows = rows.get("web", [])
    if not isinstance(rows, list):
        raise RuntimeError("unexpected search response")
    return rows[:5], round(time.monotonic() - start, 3)


def target_rank(rows, domain, prefix):
    for rank, item in enumerate(rows, 1):
        p = urlsplit(item.get("url", ""))
        host = (p.hostname or "").removeprefix("www.")
        if host == domain and p.path.startswith(prefix):
            return rank
    return 0


def run(base, key):
    cases = []
    for query, host, path in CASES:
        try:
            rows, seconds = fetch(base, key, query)
            rank = target_rank(rows, host, path)
            cases.append({"query": query, "target": host + path, "rank": rank, "seconds": seconds,
                          "results": [{"url": r.get("url"), "title": r.get("title")} for r in rows]})
        except Exception as exc:
            cases.append({"query": query, "target": host + path, "rank": 0, "error": type(exc).__name__})
    times = [c["seconds"] for c in cases if "seconds" in c]
    return {"cases": cases, "queries": len(cases), "errors": sum("error" in c for c in cases),
            "target_hit_at_5": sum(c["rank"] > 0 for c in cases) / len(cases),
            "mrr_at_5": sum(1/c["rank"] if c["rank"] else 0 for c in cases)/len(cases),
            "median_seconds": statistics.median(times) if times else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-live", action="store_true", help="explicitly authorize up to 12 search requests per service")
    args = parser.parse_args()
    if not args.run_live:
        parser.error("Live search can consume credits; supply --run-live to proceed")
    base, apex, firecrawl = (os.environ.get(k) for k in ("APEX_BENCHMARK_BASE_URL", "APEX_API_KEY", "FIRECRAWL_API_KEY"))
    if not all((base, apex, firecrawl)):
        parser.error("Set APEX_BENCHMARK_BASE_URL, APEX_API_KEY and FIRECRAWL_API_KEY")
    if urlsplit(base).scheme != "https":
        parser.error("Use an HTTPS Apex endpoint")
    print(json.dumps({"apex": run(base, apex), "firecrawl": run("https://api.firecrawl.dev", firecrawl)}, indent=2))


if __name__ == "__main__":
    main()
