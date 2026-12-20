import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pandas as pd
from curl_cffi import CurlError
from patchright.sync_api import Error as BrowserError
from scrapling.fetchers import FetcherSession

from ..data import create_df
from . import fetcher
from .parser import parse_job_cards, parse_job_details

RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
AGE_UNITS = {
    "second": 1, "minute": 60, "hour": 3600, "day": 86400,
    "week": 7 * 86400, "month": 28 * 86400, "year": 365 * 86400,
}


def _fetch(request, url, session):
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = request(url, session)
        except (CurlError, BrowserError, RuntimeError) as error:
            logging.warning("Alion request failed for %s: %s", url, error)
            if attempt == MAX_ATTEMPTS - 1:
                return None
        else:
            if response.status == 200:
                return response
            logging.warning("Alion HTTP %s for %s", response.status, url)
            if response.status not in RETRY_STATUSES or attempt == MAX_ATTEMPTS - 1:
                return response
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


def _details(url, session):
    response = _fetch(fetcher.fetch_job_page, url, session)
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
    with FetcherSession() as http, ThreadPoolExecutor(max_workers=4) as executor:
        pending = {
            executor.submit(_details, url, http): index
            for index, url in missing.job_url.items()
        }
        for future, index in pending.items():
            try:
                details = future.result()
            except Exception:
                logging.exception("Alion detail parsing failed for %s", result.at[index, "job_url"])
                continue
            if scrape_from is not None and _older_than(
                details.get("date_posted"), scrape_from, datetime.now(timezone.utc)
            ):
                old.append(index)
                continue
            for field, value in details.items():
                result.at[index, field] = value
    return result.drop(index=old).reset_index(drop=True)
