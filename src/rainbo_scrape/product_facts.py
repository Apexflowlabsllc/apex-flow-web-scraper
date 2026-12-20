"""Numbers the API, the docs, and the registry share.

Plan prices and credit costs are read from billing. Do not copy them into llms.txt or pricing.md by hand.
"""
from .billing import COSTS, PLANS, price_per_1000
from .hosted_crawl import PAGE_LIMITS
from .hosted_packages import CREDITS as PACKAGE_CREDITS
from .hosted_search import CREDITS as SEARCH_CREDITS
from .hosted_stores import PAID_STORES, STORE_LIMITS

VERSION = "0.13.2"
# Owner has not accepted this as the published price. The API on this branch charges it
# so the cost can be reviewed. Plan tables stay on COSTS["extract"] (150) until then.
EXTRACT_CREDITS_PROPOSED = 4
EXTRACT_MAX_CHARS = 2500
PRODUCT = "Apex Flow Web Scraper"
BATCH_URLS = 10
RESPONSE_BYTES = 262144
MAP_LIMIT = 5000
SEARCH_LIMIT = 20
CRAWL_DEPTH = 10
SCRAPE_TIMEOUT_MS = 90_000
SITE = "https://webscraper.apexflowlabs.com"
SWITCH_PATH = "/switch-from-firecrawl.html"
SWITCH_URL = SITE + SWITCH_PATH

__all__ = ["BATCH_URLS", "COSTS", "CRAWL_DEPTH", "MAP_LIMIT", "PACKAGE_CREDITS", "PAGE_LIMITS", "PAID_STORES",
           "PLANS", "PRODUCT", "RESPONSE_BYTES", "SCRAPE_TIMEOUT_MS", "SEARCH_CREDITS", "SEARCH_LIMIT", "SITE",
           "STORE_LIMITS", "SWITCH_PATH", "SWITCH_URL", "VERSION", "price_per_1000"]
