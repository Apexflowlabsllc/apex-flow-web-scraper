import argparse
import asyncio
import json
from pathlib import Path
import sys
import time


def _utf8():
    # Scraped pages carry arbitrary Unicode; a cp1252 Windows console must not crash the CLI
    # (measured 2026-11-05: `results` of a completed job raised UnicodeEncodeError).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    _utf8()
    from .policy import ScrapeError
    parser = argparse.ArgumentParser(prog="rainbo-scrape")
    parser.add_argument("command", choices=["health", "scrape", "fetch", "map", "status", "results", "jobs",
                                            "cancel", "worker", "web", "mcp", "search", "index", "crawl-web", "llms-txt", "api", "new-key", "login",
                                            "store-track", "store-rising", "store-list"])
    parser.add_argument("value", nargs="?")
    parser.add_argument("--render", choices=["auto", "never", "always"], default="auto")
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--depth", type=int, default=0)
    parser.add_argument("--port", type=int, default=8840)
    parser.add_argument("--max-age", type=int, default=None, help="cache freshness in milliseconds (0 = always fresh)")
    parser.add_argument("--limit", type=int, default=5000)
    parser.add_argument("--wait", action="store_true", help="scrape: block until the job ends, then print the result")
    parser.add_argument("--track-changes", action="store_true")
    from .billing import PLANS
    parser.add_argument("--plan", choices=PLANS, help="new-key: plan for a new account (default: free)")
    parser.add_argument("--billing-db", type=Path, help="api or new-key: override the billing database path")
    parser.add_argument("--account", help="new-key: issue another key to an existing account ID")
    parser.add_argument("--label", default="", help="new-key: saved label for the issued key")
    parser.add_argument("--internal", action="store_true", help="new-key: create an internal account eligible for the hosted API")
    parser.add_argument("--full", action="store_true", help="llms-txt: also include every page's Markdown (llms-full.txt)")
    parser.add_argument("--json", action="store_true", help="fetch: print the full result as JSON")
    parser.add_argument("--signed-in", action="store_true",
                        help="fetch: read through your own signed-in browser profile on this machine (run login first)")
    parser.add_argument("--profile", default="default", help="login / fetch --signed-in: which saved browser profile to use")
    parser.add_argument("--days", type=float, default=7, help="store-rising: how many days of changes to rank")
    args = parser.parse_args(argv)
    if args.command in {"store-track", "store-rising", "store-list"}:
        # Store watch: snapshot a Shopify store's public catalog, then rank what changed between snapshots.
        from . import storewatch
        try:
            if args.command == "store-track":
                result = asyncio.run(storewatch.track(args.value))
            else:
                watch = storewatch.open_watch()
                try:
                    result = watch.stores() if args.command == "store-list" else watch.rising(
                        storewatch.store_origin(args.value), days=args.days, limit=args.limit if args.limit != 5000 else 20)
                finally:
                    watch.close()
        except (ValueError, OSError, ScrapeError) as exc:
            sys.exit("error: " + str(exc))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.command == "mcp":
        from .mcp_server import mcp
        mcp.run()
        return
    if args.command == "worker":
        from .worker import serve
        asyncio.run(serve())
        return
    if args.command == "web":
        from .web import run
        run(port=args.port)
        return
    if args.command == "login":
        # Opens a real browser window. You sign in yourself; the session stays in a profile folder on this machine.
        from .signed_in import sign_in
        print("A browser window is opening. Sign in, then close the window.", file=sys.stderr, flush=True)
        try:
            saved = asyncio.run(sign_in(args.value, profile=args.profile))
        except (ValueError, ScrapeError) as exc:
            sys.exit("error: " + str(exc))
        print("profile=" + saved["profile"])
        print("folder=" + saved["folder"])
        return
    if args.command == "fetch" and args.signed_in:
        from .signed_in import read_signed_in
        try:
            page = asyncio.run(read_signed_in(args.value, profile=args.profile))
        except (ValueError, ScrapeError) as exc:
            sys.exit("error: " + str(exc))
        print(json.dumps(page, indent=2, ensure_ascii=False) if args.json else page.get("markdown") or page.get("text") or "")
        return
    if args.command == "fetch":
        from .client import scrape
        options = {"render": args.render}
        if args.max_age is not None:
            options["max_age"] = args.max_age
        page = scrape(args.value, **options)
        print(json.dumps(page, indent=2, ensure_ascii=False) if args.json else page.markdown)
        return
    if args.command == "api":
        from .api import run as run_api
        run_api(port=args.port if args.port != 8840 else 8850, path=args.billing_db)
        return
    if args.command == "new-key":
        from .billing import Billing
        from .settings import Settings
        if args.account and (args.value is not None or args.internal or args.plan is not None):
            parser.error("--account uses the existing account and its plan")
        if args.internal and not (args.value or "").strip():
            parser.error("--internal requires an account email or name")
        if len(args.label) > 100:
            parser.error("--label must be at most 100 characters")
        billing = Billing(args.billing_db or Settings().data_dir / "billing.db")
        try:
            account, key = billing.issue_key(email=args.value or "unnamed", plan=args.plan or "free",
                                             account=args.account, label=args.label, internal=args.internal)
        except ValueError as exc:
            parser.error(str(exc))
        finally:
            billing.db.close()
        print("account=" + account)
        print("api_key=" + key)  # shown once; only its hash is stored
        return
    if args.command == "llms-txt":
        from .llmstxt import build
        print(asyncio.run(build(args.value, limit=min(max(args.pages, 2), 200) if args.pages > 1 else 30, full=args.full)), end="")
        return
    if args.command == "map":
        from .client import map_site
        found = map_site(args.value, limit=args.limit)
        for item in found["urls"]:
            print(item["url"])
        print(f"# {found['count']} urls, {found['sitemaps_read']} sitemap files read, truncated={found['truncated']}",
              file=sys.stderr)
        return
    from .service import Service
    s = Service()
    if args.command == "crawl-web":
        # Open-web crawl: start from a seed URL, follow links to any public site (robots.txt and per-host
        # pacing still apply), and index every page. Bounded by --pages (max 1000 per job); run repeatedly to grow.
        job = s.submit({"urls": [args.value], "max_pages": min(max(args.pages, 2), 1000), "max_depth": max(args.depth, 2),
                        "render": "never", "follow_external": True, "concurrency": 4, "max_seconds": 3600})
        print("job_id=" + job["id"], flush=True)
        return
    if args.command == "index":
        # Grow the owned search index: discover a site's URLs (sitemaps + links), then crawl them in one job.
        from .client import map_site
        found = map_site(args.value, limit=min(args.pages if args.pages > 1 else 100, 100))
        job = s.submit({"urls": [u["url"] for u in found["urls"]], "max_pages": max(len(found["urls"]), 1),
                        "max_depth": 0, "render": args.render})
        print("job_id=" + job["id"], flush=True)
        while s.store.status(job["id"])["state"] in {"queued", "running"}:
            time.sleep(0.5)
        print(json.dumps(s.store.status(job["id"])["counts"]))
        return
    if args.command == "search":
        print(json.dumps(s.store.search(args.value, args.limit if args.limit != 5000 else 10), indent=2, ensure_ascii=False))
        return
    if args.command == "health":
        result = s.health()
    elif args.command == "scrape":
        request = {"urls": [args.value], "max_pages": args.pages, "max_depth": args.depth, "render": args.render,
                   "change_tracking": args.track_changes}
        if args.max_age is not None:
            request["max_age"] = args.max_age
        result = s.submit(request)
        # First line is stable and script-parseable: job_id=<16 hex characters>
        print("job_id=" + result["id"], flush=True)
        if args.wait:
            while s.store.status(result["id"])["state"] in {"queued", "running"}:
                time.sleep(0.3)
            print(json.dumps(s.store.results(result["id"]), indent=2, ensure_ascii=False))
            return
    elif args.command == "jobs":
        result = s.store.list_jobs()
    elif args.command == "status":
        result = s.store.status(args.value)
    elif args.command == "cancel":
        result = s.store.cancel(args.value)
    else:
        result = s.store.results(args.value)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
