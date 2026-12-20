import asyncio
from email.utils import parsedate_to_datetime
import hashlib
import socket
import ssl
import time
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser
import aiohttp
import certifi
from .policy import PublicResolver, ScrapeError, check_address, check_url


def retry_delay(value):
    try:
        return max(0, min(60, float(value)))
    except (ValueError, TypeError):
        try:
            return max(0, min(60, parsedate_to_datetime(value).timestamp()-time.time()))
        except (ValueError, TypeError, OverflowError):
            return 1


class Fetcher:
    def __init__(self, settings, store=None, *, browser_slots=None):
        self.settings, self.store = settings, store
        self.browser_slots = browser_slots
        self.browser_slot_held = False
        self.session = None
        self.robots, self.locks, self.last, self.delays = {}, {}, {}, {}
        # Origins of pages the requester named by exact address. robots.txt is still read (Crawl-delay applies)
        # but a Disallow does not stop the read; every such read is listed in robots_overridden.
        self.requested_origins, self.robots_overridden = set(), set()
        self.requests = self.transferred = self.cache_hits = 0
        self.charge = None
        self._browser = self._playwright = None

    async def __aenter__(self):
        self.settings.validate_proxy()
        # Mozilla roots via certifi: the Windows store lacks many roots until a browser touches them.
        context = ssl.create_default_context(cafile=certifi.where())
        connector = aiohttp.TCPConnector(resolver=PublicResolver(self.settings.allow_test_loopback),
                                        ttl_dns_cache=0, limit=8, ssl=context)
        self.session = aiohttp.ClientSession(connector=connector, trust_env=False,
            timeout=aiohttp.ClientTimeout(total=self.settings.timeout),
            cookie_jar=aiohttp.DummyCookieJar(), headers={"User-Agent": self.settings.user_agent},
            max_line_size=65536, max_field_size=65536)
        return self

    async def __aexit__(self, *args):
        from .browser import close_browser
        try:
            await close_browser(self)
        finally:
            if self.browser_slot_held:
                self.browser_slots.release()
                self.browser_slot_held = False
            await self.session.close()

    async def _throttle(self, url, mark=True):
        # The robots.txt request itself does not start a Crawl-delay window:
        # the delay separates page fetches, so the first page is not held back.
        host = urlsplit(url).netloc
        delay = max(self.settings.host_delay, self.delays.get(host, 0))
        if self.store is not None and delay > 0:
            while wait := self.store.host_wait(host, delay, mark):
                await asyncio.sleep(wait)
            return
        lock = self.locks.setdefault(host, asyncio.Lock())
        async with lock:
            await asyncio.sleep(max(0, self.last.get(host, 0)+delay-time.monotonic()))
            if mark:
                self.last[host] = time.monotonic()

    async def allowed(self, url):
        p = urlsplit(url)
        origin = f"{p.scheme}://{p.netloc}"
        lock = self.locks.setdefault("robots:"+origin, asyncio.Lock())
        async with lock:
            if origin not in self.robots:
                response = await self.get(origin+"/robots.txt", robots=False, cache=True)
                parser = RobotFileParser(origin+"/robots.txt")
                if response["status"] in (401, 403):
                    parser.parse(["User-agent: *", "Disallow: /"])
                elif response["status"] in (404, 410):
                    parser.parse([])
                elif response["status"] >= 400:
                    raise ScrapeError("robots_unavailable", "robots.txt could not be checked")
                else:
                    parser.parse(response["body"].decode("utf-8", errors="replace").splitlines())
                delay = parser.crawl_delay("RAINBO-Scrape") or parser.crawl_delay("*") or 0
                if delay > 60:
                    raise ScrapeError("robots_delay", "Site asks for a crawl delay above this job's limit")
                self.delays[p.netloc] = delay
                self.robots[origin] = parser
            if not self.robots[origin].can_fetch("RAINBO-Scrape", url):
                raise ScrapeError("robots_denied", "Site robots.txt disallows this URL")

    async def get(self, url, *, robots=True, cache=True, max_age=None, throttle=True, cache_only=False, extra_headers=None):
        """max_age is in milliseconds like Firecrawl maxAge: None uses the default TTL, 0 always revalidates/fetches."""
        started = time.monotonic()
        url = check_url(url, self.settings.allow_test_loopback)
        original = url
        if cache_only:
            cached = self.store.cache_get(hashlib.sha256(url.encode()).hexdigest()) if self.store and cache else None
            if not cached or (max_age is not None and time.time() - cached["ts"] >= max_age / 1000):
                raise ScrapeError("cache_miss", "No matching cached response in lockdown mode")
            self.cache_hits += 1
            return {**cached, "cache": "hit", "elapsed_ms": round((time.monotonic()-started)*1000, 2)}
        # A caller-specific response must never enter the shared cache.
        cache = cache and not extra_headers
        for redirect in range(7):
            check_url(url, self.settings.allow_test_loopback)
            if robots:
                origin = "://".join(urlsplit(url)[:2])
                if redirect and "://".join(urlsplit(original)[:2]) in self.requested_origins:
                    self.requested_origins.add(origin)
                try:
                    await self.allowed(url)
                except ScrapeError as exc:
                    if exc.code != "robots_denied" or origin not in self.requested_origins:
                        raise
                    self.robots_overridden.add(origin)
            key = hashlib.sha256(url.encode()).hexdigest()
            cached = self.store.cache_get(key) if cache and self.store else None
            ttl = self.settings.cache_ttl if max_age is None else max_age/1000
            if cached and ttl > 0 and time.time()-cached["ts"] < ttl:
                self.cache_hits += 1
                return {**cached, "cache": "hit", "elapsed_ms": round((time.monotonic()-started)*1000, 2)}
            headers = dict(extra_headers or {}) if urlsplit(url)[:2] == urlsplit(original)[:2] else {}
            if cached:
                if cached["headers"].get("etag"):
                    headers["If-None-Match"] = cached["headers"]["etag"]
                if cached["headers"].get("last-modified"):
                    headers["If-Modified-Since"] = cached["headers"]["last-modified"]
            for attempt in range(3):
                if throttle:
                    await self._throttle(url, mark=robots)
                try:
                    # Resolve and validate each target directly before routing it
                    # through an optional proxy. This prevents a proxy from
                    # becoming an SSRF path to private or link-local services.
                    await self._validate_public_target(url)
                    request_options = {"headers": headers, "allow_redirects": False}
                    if self.settings.proxy_url:
                        request_options["proxy"] = self.settings.proxy_url
                    async with self.session.get(url, **request_options) as res:
                        self.requests += 1
                        safe_headers = {k.lower(): v for k, v in res.headers.items() if k.lower() in {
                            "content-type", "etag", "last-modified", "cache-control", "location", "retry-after"}}
                        if res.status in {429, 502, 503, 504}:
                            delay = retry_delay(res.headers.get("Retry-After", str(2**attempt)))
                            if attempt == 2 or delay > self.settings.timeout:
                                raise ScrapeError("rate_limited" if res.status == 429 else "upstream_error",
                                                  f"Site returned HTTP {res.status}", delay)
                            await asyncio.sleep(delay)
                            continue
                        if res.status == 304 and cached:
                            cached["headers"].update(safe_headers)
                            self.store.cache_put(key, cached)
                            self.cache_hits += 1
                            self._finish_crawl_read(url, throttle and robots)
                            return {**cached, "cache": "revalidated", "elapsed_ms": round((time.monotonic()-started)*1000, 2)}
                        if res.status in {301, 302, 303, 307, 308}:
                            if "Location" not in res.headers:
                                raise ScrapeError("redirect_invalid", "Redirect has no location")
                            url = check_url(urljoin(url, res.headers["Location"]), self.settings.allow_test_loopback)
                            break
                        data = bytearray()
                        async for chunk in res.content.iter_chunked(65536):
                            if self.charge:
                                self.charge(len(chunk))
                            self.transferred += len(chunk)
                            data.extend(chunk)
                            if len(data) > self.settings.max_body:
                                raise ScrapeError("body_limit", "Decoded response exceeds the per-page byte limit")
                        response = {"url": str(res.url), "status": res.status, "headers": safe_headers,
                                    "body": bytes(data), "cache": "miss",
                                    "elapsed_ms": round((time.monotonic()-started)*1000, 2)}
                        private = safe_headers.get("cache-control", "").lower()
                        if cache and self.store and res.status == 200 and not any(x in private for x in ("no-store", "private")):
                            self.store.cache_put(key, response)
                        self._finish_crawl_read(url, throttle and robots)
                        return response
                except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                    if attempt == 2:
                        raise ScrapeError("fetch_failed", type(exc).__name__ + ": request could not complete") from exc
                    await asyncio.sleep(0.5 * (2**attempt))
            else:
                raise ScrapeError("fetch_failed", "Request retries exhausted")
        raise ScrapeError("redirect_limit", "Too many redirects")

    def _finish_crawl_read(self, url, paced):
        # Give the origin its requested cooldown after a completed read, including
        # when a different fetcher starts the next page. Starts still reserve a slot.
        host = urlsplit(url).netloc
        delay = self.delays.get(host, 0)
        if paced and delay:
            if self.store is None:
                self.last[host] = time.monotonic()
            else:
                self.store.defer_host(host, delay)

    async def _validate_public_target(self, url):
        parsed = urlsplit(url)
        host = parsed.hostname
        if not host:
            raise ScrapeError("invalid_url", "A valid public http(s) URL is required")
        import ipaddress
        try:
            ipaddress.ip_address(host)
            # check_url already validates literal addresses.
            return
        except ValueError:
            pass
        try:
            # The proxy must not be allowed to resolve a destination that the
            # local policy has not independently checked.
            results = await asyncio.get_running_loop().getaddrinfo(
                host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            if not results:
                raise ScrapeError("dns_failed", "Host has no usable public addresses")
            for result in results:
                check_address(result[4][0], self.settings.allow_test_loopback)
        except ScrapeError:
            raise
        except Exception as exc:
            raise ScrapeError("dns_failed", "Host has no usable public addresses") from exc
