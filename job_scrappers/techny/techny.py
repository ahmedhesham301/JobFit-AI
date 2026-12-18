import pandas as pd
from curl_cffi import CurlError

from ..data import create_df
from . import fetcher
from .parser import parse_job_cards, parse_job_details
import time
import random
import logging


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

    for job in jobs_without_description.itertuples():
        # skip non techny jobs for safety
        if job.site != "techny":
            logging.error(
                "techny scrape_job_details function got called on a non techny job"
            )
            continue

        times_failed = 0
        while times_failed < 10:
            try:
                response = fetcher.fetch_job_page(job.job_url)
            except CurlError as error:
                # Scrapling has already exhausted its network retries.
                logging.warning("Techny details failed for %s: %s", job.job_url, error)
                break
            if response.status == 200:
                details = parse_job_details(response)
                jobs_without_description.loc[job.Index, list(details.keys())] = list(
                    details.values()
                )
                times_failed = 0
                break
            elif response.status == 404:
                break
            elif response.status in [403, 429, 500, 502, 503, 504]:
                sleep_time = get_sleep_duration(response.status)
                if response.status == 403:
                    fetcher.cookies_sat = False
                times_failed += 1
                logging.warning(
                    f"{response.status}: details page Sleeping for {sleep_time} seconds techny"
                )
                time.sleep(sleep_time)
            else:
                times_failed += 1
                sleep_time = random.randrange(300, 900, 1) / 100
                logging.warning(
                    f"{response.status}: details page Sleeping for {sleep_time} seconds techny"
                )
                time.sleep(sleep_time)
    return pd.concat(
        [jobs_with_description, jobs_without_description], ignore_index=True
    )


def scrape_jobs(
    title: str, location: str, seconds_old: int, fetch_details: bool = True
) -> pd.DataFrame:
    all_jobs_df = create_df()
    times_failed = 0

    while True:
        try:
            page = fetcher.fetch_jobs_page(title, location, seconds_old)
        except CurlError as error:
            logging.warning(
                "Techny search failed for %s in %s: %s", title, location, error
            )
            break
        if page.status in [200]:
            all_jobs_df = parse_job_cards(page)
            break
        elif page.status in [400, 404]:
            break
        elif page.status in [403, 429, 500, 502, 503, 504]:
            times_failed += 1
            if times_failed >= 10:
                logging.warning(
                    f"Techny search failed {times_failed} times (HTTP {page.status}), skipping"
                )
                break
            if page.status == 403:
                fetcher.cookies_sat = False
            sleep_time = get_sleep_duration(page.status)
            logging.warning(
                f"Techny search returned HTTP {page.status}, retrying in {sleep_time} seconds"
            )
            time.sleep(sleep_time)
        else:
            logging.critical(f"Techny search returned unexpected HTTP {page.status}")
            break

    if not fetch_details:
        return all_jobs_df

    jobs_with_descriptions = scrape_job_details(all_jobs_df)
    return jobs_with_descriptions


def get_sleep_duration(status_code: int):
    return random.randrange(50, 100, 1) / 100
