import logging
import re
from contextlib import ExitStack, contextmanager
from functools import cached_property
from urllib.parse import urlencode

from patchright.sync_api import Page, TimeoutError as BrowserTimeout
from scrapling.fetchers import Fetcher, FetcherSession, StealthyFetcher, StealthySession

from ..data import COUNTRY_MAP

SECONDS_OLD_GRACE = 60


def scroll_page(page: Page):
    # The page may still be rendering when the browser fires its load event.
    try:
        page.wait_for_selector(
            '[data-ui="job-item"], [data-ui="no-jobs-found"]',
            state="attached",
            timeout=5000,
        )
    except BrowserTimeout:
        logging.warning("Workable search did not finish rendering: %s", page.url)
        return

    cards = page.locator('[data-ui="job-item"]')
    loaded = cards.count()
    if not loaded:
        return
    heading = " ".join(page.locator('[data-ui="jobs-list-title"]').all_text_contents())
    count = re.search(r"\d[\d,]*", heading)
    total = int(count.group().replace(",", "")) if count else None

    # Workable appends another batch when the last card enters the viewport.
    while loaded and (total is None or loaded < total):
        try:
            cards.last.scroll_into_view_if_needed(timeout=5000)
            page.wait_for_function(
                """count => document.querySelectorAll('[data-ui="job-item"]').length > count""",
                arg=loaded,
                timeout=5000,
            )
        except BrowserTimeout:
            if total is not None:
                logging.warning("Workable loaded %s of %s jobs", loaded, total)
            break
        loaded = cards.count()


class SearchSession:
    def __init__(self, stack):
        self.stack = stack
        self.http = stack.enter_context(FetcherSession())

    @cached_property
    def browser(self):
        # Most searches fit in the HTML and never need a browser.
        return self.stack.enter_context(StealthySession(headless=True, network_idle=False))


@contextmanager
def search_session():
    with ExitStack() as stack:
        yield SearchSession(stack)


def fetch_jobs_page(title, location, seconds_old, session=None):
    client = session.http if session is not None else Fetcher
    return client.get(build_search_url(title, location, seconds_old))


def render_jobs_page(response, session=None):
    browser = session.browser if session is not None else StealthyFetcher

    def reuse_document(page: Page):
        # Render the HTML we already downloaded. Leave scrolling to the site.
        page.route(
            response.url,
            lambda route: route.fulfill(
                body=response.body, content_type="text/html; charset=utf-8"
            ),
            times=1,
        )

    return browser.fetch(
        response.url,
        page_setup=reuse_document,
        page_action=scroll_page,
        network_idle=False,
    )


def fetch_job_page(url, session=None):
    client = session if session is not None else Fetcher
    return client.get(url)


def render_job_page(url):
    return StealthyFetcher.fetch(
        url,
        headless=True,
        network_idle=False,
        wait_selector='[data-ui^="job-breakdown-"][data-ui$="-parsed-html"]',
        timeout=10000,
    )


def build_search_url(title, location, seconds_old):
    country = COUNTRY_MAP.get(location.lower(), {}).get("workable", location)
    params = {"query": title}
    if country:
        params["location"] = country
    for days in (1, 7, 30):
        if seconds_old <= days * 86400 + SECONDS_OLD_GRACE:
            params["day_range"] = days
            break
    return f"https://jobs.workable.com/search?{urlencode(params)}"
