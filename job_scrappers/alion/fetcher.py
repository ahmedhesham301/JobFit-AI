import logging
from urllib.parse import urlencode

from patchright.sync_api import Page, TimeoutError as BrowserTimeout
from scrapling.fetchers import StealthySession

from ..data import COUNTRY_MAP

BASE_URL = "https://alion.io"
POSITIONS = "#job_items .job_item_position"
SCROLL_TIMEOUT = 5000


def build_search_url(title, location):
    country = COUNTRY_MAP.get(location.strip().lower(), {})
    if "alion" not in country:
        raise ValueError(f"No Alion location ID configured for {location}")
    params = {"search": title}
    if country["alion"]:
        params["location_ids"] = country["alion"]
    return f"{BASE_URL}/jobs?{urlencode(params)}"


def search_session():
    return StealthySession(headless=True, network_idle=False, retries=1)


def scroll_page(page: Page):
    # The initial document can contain unrelated worldwide jobs. Wait for the
    # client to finish applying the URL filters, even if cards already exist.
    try:
        page.wait_for_function(
            """() => {
                const list = document.querySelector('#job_items');
                const status = document.querySelector('#jobs_status');
                if (!list) return false;
                const params = new URLSearchParams(location.search);
                const search = document.querySelector('#search');
                const country = document.querySelector('#location_ids input[type=hidden]');
                if (search && search.value !== params.get('search')) return false;
                if (country && country.value !== (params.get('location_ids') || '')) return false;
                // Server-rendered filtered results start with a blank status.
                const message = status?.textContent.trim();
                if (message && message !== list.dataset.updated) return false;
                return !!list.querySelector('.job_item_position, .empty_state');
            }""",
            timeout=15000,
        )
    except BrowserTimeout:
        logging.warning("Alion search did not finish rendering: %s", page.url)
        return False

    positions = page.locator(POSITIONS)
    seen = set()
    while True:
        # Alion groups by employer. A new position can appear in an earlier card.
        loaded, paths = positions.evaluate_all(
            """cards => [cards.length, cards.map(card =>
                card.querySelector('a[href*="/job/"]')?.pathname
            ).filter(Boolean)]"""
        )
        if not set(paths).difference(seen):
            break
        seen.update(paths)
        try:
            positions.last.scroll_into_view_if_needed(timeout=SCROLL_TIMEOUT)
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_function(
                """([selector, count]) => document.querySelectorAll(selector).length > count""",
                arg=[POSITIONS, loaded],
                timeout=SCROLL_TIMEOUT,
            )
        except BrowserTimeout:
            # Alion may not advertise a total or render an end-of-list marker.
            break
    return True


def fetch_jobs_page(url, session=None):
    if session is None:
        with search_session() as browser:
            return fetch_jobs_page(url, browser)

    # Don't spend the rendering timeout looking for cards on an error page.
    # A successful verification navigates the main frame again.
    status = None

    def monitor(page):
        def on_response(response):
            nonlocal status
            if response.request.is_navigation_request() and response.frame == page.main_frame:
                status = response.status

        page.on("response", on_response)

    # Scrapling logs page_action exceptions and still returns the document.
    # Avoid accepting unfiltered cards if the callback failed.
    ready = False

    def collect(page):
        nonlocal ready
        if status in (None, 200):
            ready = scroll_page(page)

    response = session.fetch(url, page_setup=monitor, page_action=collect)
    # Scrapling polls for challenges even on normal pages. Only enable it
    # for a confirmed challenge, reusing this browser for subsequent roles.
    if response.status == 403 and response.headers.get("cf-mitigated") == "challenge":
        logging.warning("Alion requested Cloudflare verification for %s", url)
        response = session.fetch(
            url, page_setup=monitor, page_action=collect, solve_cloudflare=True, timeout=60000
        )
        if response.status == 403:
            logging.warning("Alion is still blocked after Cloudflare verification for %s", url)
    if response.status == 200 and not ready:
        raise RuntimeError("Alion returned an unconfirmed search result")
    return response


def fetch_job_page(url, session):
    return session.get(url, timeout=15, retries=1)
