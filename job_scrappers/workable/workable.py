import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from curl_cffi import CurlError
from patchright.sync_api import Error as BrowserError
from scrapling.fetchers import FetcherSession

from ..data import create_df
from . import fetcher
from .parser import parse_embedded_cards, parse_job_cards, parse_job_details

MAX_ATTEMPTS = 10
RETRY_STATUSES = (403, 429, 500, 502, 503, 504)


def scrape_job_details(jobs: pd.DataFrame):
    jobs_no_duplicates = jobs.drop_duplicates(
        subset=["job_url"],
        ignore_index=True,
    )

    jobs_with_description = jobs_no_duplicates[
        jobs_no_duplicates["description"].notna()
    ].copy()
    jobs_without_description = jobs_no_duplicates[
        jobs_no_duplicates["description"].isna()
    ].copy()

    # Fetch in parallel, keeping browser launches and DataFrame updates serial.
    with FetcherSession() as http, ThreadPoolExecutor(max_workers=4) as executor:
        futures = {}
        for job in jobs_without_description.itertuples():
            if job.site != "workable":
                logging.error("Workable received a non-Workable job: %s", job.job_url)
                continue
            futures[executor.submit(_fetch_job_page, job.job_url, http)] = job

        for future, job in futures.items():
            response = future.result()
            if response is None:
                continue
            details = parse_job_details(response)
            if "description" not in details and response.css("[data-app-root]"):
                rendered = _fetch_job_page(job.job_url, render=True)
                if rendered is not None:
                    details = {**parse_job_details(rendered), **details}
            if details:
                jobs_without_description.loc[job.Index, list(details.keys())] = list(
                    details.values()
                )

    return pd.concat(
        [jobs_with_description, jobs_without_description], ignore_index=True
    )


def _fetch_job_page(job_url, session=None, *, render=False):
    times_failed = 0
    while times_failed < MAX_ATTEMPTS:
        try:
            if render:
                response = fetcher.render_job_page(job_url)
            else:
                response = fetcher.fetch_job_page(job_url, session)
        except (CurlError, BrowserError, RuntimeError) as error:
            # Scrapling has already exhausted its network retries.
            logging.warning("Workable details failed for %s: %s", job_url, error)
            break

        if response.status == 200:
            return response
        if response.status == 404:
            break

        times_failed += 1
        if times_failed >= MAX_ATTEMPTS:
            logging.warning(
                "Workable details failed %s times for %s (HTTP %s), skipping",
                times_failed, job_url, response.status,
            )
            break
        sleep_time = get_sleep_duration(response.status)
        logging.warning(
            "Workable details returned HTTP %s for %s, retrying in %s seconds",
            response.status, job_url, sleep_time,
        )
        time.sleep(sleep_time)


def scrape_jobs(
    title: str,
    location: str,
    seconds_old: int,
    fetch_details: bool = True,
    *,
    session=None,
) -> pd.DataFrame:
    all_jobs_df = create_df()
    times_failed = 0

    while True:
        try:
            page = fetcher.fetch_jobs_page(title, location, seconds_old, session)
            if page.status == 200:
                embedded = parse_embedded_cards(page)
                if embedded is not None:
                    all_jobs_df = embedded
                    break
                page = fetcher.render_jobs_page(page, session)
        except (CurlError, BrowserError, RuntimeError) as error:
            logging.warning(
                "Workable search failed for %s in %s: %s", title, location, error
            )
            break

        if page.status == 200:
            all_jobs_df = parse_job_cards(page)
            break
        elif page.status in (400, 404):
            break
        elif page.status in RETRY_STATUSES:
            times_failed += 1
            if times_failed >= MAX_ATTEMPTS:
                logging.warning(
                    "Workable search failed %s times (HTTP %s), skipping",
                    times_failed, page.status,
                )
                break
            sleep_time = get_sleep_duration(page.status)
            logging.warning(
                "Workable search returned HTTP %s, retrying in %s seconds",
                page.status, sleep_time,
            )
            time.sleep(sleep_time)
        else:
            logging.critical("Workable search returned unexpected HTTP %s", page.status)
            break

    if not fetch_details:
        return all_jobs_df

    return scrape_job_details(all_jobs_df)


def get_sleep_duration(status_code: int):
    # if status_code in RETRY_STATUSES:
    #     return random.randrange(50, 100) / 100
    # return random.randrange(300, 900) / 100
    return 0
