"""Isolated installed-Brave rendering; every resource goes through our guarded fetcher.

One browser process is started lazily per Fetcher and reused for every page in
the job (warm browser). Each page still gets its own isolated context.
"""
import asyncio
import time
from urllib.parse import urlsplit
from .policy import ScrapeError, check_url
from .settings import brave_path

HIDDEN_REMOVAL = """() => {
  const skip = new Set(['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','SVG','HEAD','META','LINK','TITLE']);
  const gone = [];
  for (const el of document.body ? document.body.querySelectorAll('*') : []) {
    if (skip.has(el.tagName) || el.closest('details')) continue;
    try { if (!el.checkVisibility({visibilityProperty: true})) gone.push(el); } catch (e) {}
  }
  for (const el of gone) if (el.isConnected) el.remove();
  return gone.length;
}"""


async def get_browser(fetcher):
    if getattr(fetcher, "_browser", None):
        return fetcher._browser
    from playwright.async_api import async_playwright
    executable = brave_path()
    if not executable:
        raise ScrapeError("brave_missing", "Installed Brave is required for rendered pages")
    if fetcher.browser_slots is not None and not fetcher.browser_slot_held:
        await fetcher.browser_slots.acquire()
        fetcher.browser_slot_held = True
    fetcher._playwright = await async_playwright().start()
    fetcher._browser = await fetcher._playwright.chromium.launch(
        executable_path=executable, headless=True,
        args=["--disable-background-networking", "--disable-component-update", "--disable-sync",
              "--disable-features=MediaRouter", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
    return fetcher._browser


async def close_browser(fetcher):
    browser, manager = getattr(fetcher, "_browser", None), getattr(fetcher, "_playwright", None)
    fetcher._browser = fetcher._playwright = None
    if browser:
        await browser.close()
    if manager:
        await manager.stop()


def validate_actions(actions):
    """Click, scroll, wait, type, and screenshot. No scripts and no navigation to a new origin."""
    if not isinstance(actions, list) or not 1 <= len(actions) <= 20:
        raise ValueError("actions must be a list of 1–20 steps")
    cleaned = []
    for action in actions:
        if not isinstance(action, dict) or action.get("type") not in {"wait", "scroll", "click", "type", "write", "screenshot"}:
            raise ValueError("Each action type must be wait, scroll, click, type, write, or screenshot")
        step = {"type": "type" if action["type"] == "write" else action["type"]}
        selector = action.get("selector")
        if selector is not None:
            if not isinstance(selector, str) or not selector.strip() or len(selector) > 300 or "\n" in selector or "javascript:" in selector.lower():
                raise ValueError("action selector must be a CSS selector of at most 300 characters")
            step["selector"] = selector.strip()
        if step["type"] in {"click", "type"} and "selector" not in step:
            raise ValueError(step["type"] + " needs a CSS selector")
        if step["type"] == "type":
            text = action.get("text")
            if not isinstance(text, str) or len(text) > 2000:
                raise ValueError("type needs text of at most 2000 characters")
            step["text"] = text
        if step["type"] == "wait" and "selector" not in step:
            ms = action.get("milliseconds", 0)
            if isinstance(ms, bool) or not isinstance(ms, int) or not 0 <= ms <= 10000:
                raise ValueError("wait milliseconds must be from 0 to 10000, or pass a CSS selector")
            step["milliseconds"] = ms
        if step["type"] == "scroll":
            direction = action.get("direction", "down")
            if direction not in ("up", "down"):
                raise ValueError("scroll direction must be up or down")
            step["direction"] = direction
        cleaned.append(step)
    return cleaned


async def _run_actions(page, actions):
    done = []
    for action in actions or []:
        kind = action["type"]
        try:
            if kind == "wait":
                if action.get("selector"):
                    await page.locator(action["selector"]).first.wait_for(state="visible", timeout=8000)
                else:
                    await page.wait_for_timeout(action.get("milliseconds") or 0)
            elif kind == "scroll":
                direction = -1 if action["direction"] == "up" else 1
                if action.get("selector"):
                    await page.locator(action["selector"]).first.evaluate("(el, sign) => el.scrollBy(0, sign * (el.clientHeight || 400))", direction)
                else:
                    await page.evaluate("sign => window.scrollBy(0, sign * window.innerHeight)", direction)
                await page.wait_for_timeout(200)
            elif kind == "click":
                await page.locator(action["selector"]).first.click(timeout=8000)
            elif kind == "type":
                await page.locator(action["selector"]).first.fill(action["text"], timeout=8000)
            elif kind == "screenshot":
                done.append({"type": kind, "ok": True, "screenshot": True})
                continue
            else:
                raise ScrapeError("unsupported_action", f"Action {kind} is not supported")
            done.append({"type": kind, "ok": True})
        except ScrapeError:
            raise
        except Exception as exc:
            raise ScrapeError("action_failed", f"Action {kind} failed ({type(exc).__name__})") from exc
    return done


async def render(fetcher, url, wait_selector=None, scrolls=0, screenshot=False, actions=None, mobile=False, extra_headers=None,
                 screenshot_options=None):
    started = time.monotonic()
    count = transferred = 0
    failures = []
    browser = await get_browser(fetcher)
    context_options = {"service_workers": "block", "accept_downloads": False, "user_agent": fetcher.settings.user_agent}
    if mobile:
        context_options.update(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    if screenshot_options and screenshot_options.get("viewport"):
        context_options["viewport"] = screenshot_options["viewport"]
    context = await browser.new_context(**context_options)
    try:
        async def guarded(route):
            nonlocal count, transferred
            request = route.request
            if request.method not in {"GET", "HEAD"} or request.resource_type in {"image", "media", "font"}:
                await route.abort()
                return
            count += 1
            if count > fetcher.settings.max_browser_requests or transferred >= fetcher.settings.max_browser_bytes:
                failures.append("resource_budget")
                await route.abort()
                return
            try:
                check_url(request.url, fetcher.settings.allow_test_loopback)
                own_origin = urlsplit(request.url)[:2] == urlsplit(url)[:2]
                response = await fetcher.get(request.url, throttle=request.is_navigation_request(),
                                             extra_headers=extra_headers if own_origin else None)
                transferred += len(response["body"])
                if transferred > fetcher.settings.max_browser_bytes:
                    raise ScrapeError("resource_budget", "Browser response budget reached")
                await route.fulfill(status=response["status"], body=response["body"],
                                    headers={"content-type": response["headers"].get("content-type", "text/plain")})
            except Exception as exc:
                failures.append(getattr(exc, "code", type(exc).__name__))
                await route.abort()
        await context.route("**/*", guarded)
        await context.route_web_socket("**/*", lambda ws: ws.close())
        page = await context.new_page()
        page.set_default_timeout(8000)
        inflight = 0

        def started_request(_):
            nonlocal inflight
            inflight += 1

        def ended_request(_):
            nonlocal inflight
            inflight = max(0, inflight - 1)
        page.on("request", started_request)
        page.on("requestfinished", ended_request)
        page.on("requestfailed", ended_request)
        async with asyncio.timeout(fetcher.settings.timeout):
            await page.goto(url, wait_until="domcontentloaded")
            if wait_selector:
                await page.locator(wait_selector).first.wait_for(state="attached")
            else:
                # Network-quiet wait: done when nothing is in flight for 350 ms (max 4 s).
                quiet_since, deadline = time.monotonic(), time.monotonic() + 4
                while time.monotonic() < deadline:
                    await asyncio.sleep(0.05)
                    if inflight:
                        quiet_since = time.monotonic()
                    elif time.monotonic() - quiet_since >= 0.35:
                        break
                # Content-settle wait: apps that paint a skeleton first keep filling in text after the
                # network goes quiet. Wait while the visible text is still growing (max 4 s more).
                grown, settle_end, stable = -1, time.monotonic() + 4, 0
                while time.monotonic() < settle_end and stable < 2:
                    size = await page.evaluate("document.body ? document.body.innerText.length : 0")
                    stable = stable + 1 if size <= grown * 1.05 else 0
                    grown = max(grown, size)
                    await asyncio.sleep(0.25)
            for _ in range(scrolls):
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await page.wait_for_timeout(300)
            action_log = await _run_actions(page, actions)
            hidden_removed = await page.evaluate(HIDDEN_REMOVAL)
            want_shot = screenshot or any(step.get("screenshot") for step in action_log)
            full_page = (screenshot_options or {}).get("fullPage", True)
            shot = await page.screenshot(full_page=full_page, type="png") if want_shot else None
            body = (await page.content()).encode()
            if len(body) > fetcher.settings.max_body:
                raise ScrapeError("body_limit", "Rendered HTML exceeds the per-page limit")
            return {"body": body, "url": page.url, "status": 200, "headers": {"content-type": "text/html"},
                    "cache": "rendered", "elapsed_ms": round((time.monotonic()-started)*1000, 2),
                    "screenshot": shot, "action_log": action_log,
                    "browser": {"resources": count, "bytes": transferred, "blocked_resources": failures[:20],
                                "hidden_elements_removed": hidden_removed}}
    finally:
        await context.close()
