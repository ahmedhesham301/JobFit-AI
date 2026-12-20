import logging
import re
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import pandas as pd
from curl_cffi import CurlError
from patchright.sync_api import Error as BrowserError
from scrapling.fetchers import FetcherSession

from ..data import create_df
from . import fetcher
from .parser import parse_job_cards, parse_job_details

RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
MAX_SEARCH_ATTEMPTS = 3
MAX_DETAIL_ATTEMPTS = 10
# Observed about 15 successful detail requests per minute after the initial burst.
DETAIL_INTERVAL = 4
MAX_DETAIL_BACKOFF = 32
AGE_UNITS = {
    "second": 1, "minute": 60, "hour": 3600, "day": 86400,
    "week": 7 * 86400, "month": 28 * 86400, "year": 365 * 86400,
}


def _retry_after(headers):
    value = next((v for k, v in headers.items() if k.lower() == "retry-after"), None)
    if not value:
        return 0
    try:
        return int(value)
    except ValueError:
        try:
            return (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return 0


class _DetailPacer:
    """Carry a rate limit across retries and consecutive job URLs."""

    def __init__(self):
        self.delay = 0

    def wait(self):
        if self.delay:
            time.sleep(self.delay)
        self.delay = DETAIL_INTERVAL

    def backoff(self, response, attempt):
        delay = min(DETAIL_INTERVAL * 2 ** (attempt + 1), MAX_DETAIL_BACKOFF)
        self.delay = max(delay, _retry_after(response.headers))


def _fetch(request, url, session, *, detail_pacer=None):
    max_attempts = MAX_DETAIL_ATTEMPTS if detail_pacer is not None else MAX_SEARCH_ATTEMPTS
    for attempt in range(max_attempts):
        if detail_pacer is not None:
            detail_pacer.wait()
        try:
            response = request(url, session)
        except (CurlError, BrowserError, RuntimeError) as error:
            logging.warning("Alion request failed for %s: %s", url, error)
            response = None
        else:
            if response.status == 200:
                return response
            if detail_pacer is not None and response.status == 429:
                detail_pacer.backoff(response, attempt)
                logging.warning(
                    "Alion HTTP 429 for %s, waiting %g seconds before the next detail request",
                    url, detail_pacer.delay,
                )
            else:
                logging.warning("Alion HTTP %s for %s", response.status, url)
            if response.status not in RETRY_STATUSES:
                return response
        if attempt + 1 == max_attempts:
            logging.warning("Alion failed %d times, skipping %s", max_attempts, url)
            return response
        if detail_pacer is None:
            time.sleep(2**attempt)


def _older_than(label, cutoff, now):
    # Keep unknown dates and labels that overlap the cutoff.
    if not isinstance(label, str):
        return False
    match = re.fullmatch(r"(\d+) (second|minute|hour|day|week|month|year)s? ago", label)
    if match:
        age = int(match[1]) * AGE_UNITS[match[2]]
        return age > (now - cutoff).total_seconds()
    try:
        if label.startswith("Listed since "):
            start = datetime.strptime(label, "Listed since %b %Y").replace(tzinfo=timezone.utc)
            return (start + timedelta(days=32)).replace(day=1) <= cutoff
        posted = datetime.fromisoformat(label)
    except (ValueError, OverflowError):
        return False
    if posted.tzinfo is None:
        return posted.date() < cutoff.date()
    return posted < cutoff


def scrape_jobs(
    title: str,
    location: str,
    seconds_old: int,
    fetch_details: bool = True,
    *,
    session=None,
) -> pd.DataFrame:
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=seconds_old)
    try:
        url = fetcher.build_search_url(title, location)
    except ValueError as error:
        logging.warning("%s", error)
        return create_df()

    response = _fetch(fetcher.fetch_jobs_page, url, session)
    if response is None or response.status != 200:
        jobs = create_df()
        if response is not None and response.status in (401, 403, 429):
            jobs.attrs["stop_scraping"] = True
        return jobs

    jobs = parse_job_cards(response)
    if jobs.empty:
        return jobs

    # Wait for the entire list before filtering. Employers group positions
    # together, so newer jobs can appear after older batches.
    now = datetime.now(timezone.utc)
    old = jobs.date_posted.map(lambda date: _older_than(date, cutoff, now))
    jobs = jobs.loc[~old].reset_index(drop=True)
    if fetch_details:
        return scrape_job_details(jobs, scrape_from=cutoff)
    return jobs


def _details(url, session, pacer):
    response = _fetch(fetcher.fetch_job_page, url, session, detail_pacer=pacer)
    if response is not None and response.status == 200:
        return parse_job_details(response)
    return {}


def scrape_job_details(jobs: pd.DataFrame, *, scrape_from=None):
    # Prefer a populated description when the same URL occurs more than once.
    result = jobs.sort_values(
        "description", key=lambda col: col.isna(), kind="stable"
    ).drop_duplicates("job_url").reset_index(drop=True)
    missing = result.loc[result.site.eq("alion") & result.description.isna()]
    if missing.empty:
        return result

    old = []
    pacer = _DetailPacer()
    with FetcherSession() as http:
        for index, url in missing.job_url.items():
            try:
                details = _details(url, http, pacer)
            except Exception:
                logging.exception("Alion detail parsing failed for %s", url)
                continue
            if scrape_from is not None and _older_than(
                details.get("date_posted"), scrape_from, datetime.now(timezone.utc)
            ):
                old.append(index)
                continue
            for field, value in details.items():
                result.at[index, field] = value
    return result.drop(index=old).reset_index(drop=True)
