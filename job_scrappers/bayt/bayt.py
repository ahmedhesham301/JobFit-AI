import pandas as pd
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
        # skip non bayt jobs for safety
        if job.site != "bayt":
            logging.error(
                "bayt scrape_job_details function got called on a non bayt job"
            )
            continue

        times_failed = 0
        while times_failed < 10:
            response = fetcher.fetch_job_page(job.job_url)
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
                if response.status == 403:
                    fetcher.cookies_sat = False
                times_failed += 1
                sleep_time = get_sleep_duration(response.status)
                logging.warning(
                    f"{response.status}: details page Sleeping for {sleep_time} seconds bayt"
                )
                time.sleep(sleep_time)
            else:
                times_failed += 1
                sleep_time = random.randrange(300, 900, 1) / 100
                logging.warning(
                    f"{response.status}: details page Sleeping for {sleep_time} seconds bayt"
                )
                time.sleep(sleep_time)
    return pd.concat(
        [jobs_with_description, jobs_without_description], ignore_index=True
    )


def scrape_jobs(
    title: str, location: str, seconds_old: int, fetch_details: bool = True
) -> pd.DataFrame:
    all_jobs_df = create_df()
    seen_urls = set()
    times_failed = 0
    offset = 1

    while True:
        page = fetcher.fetch_jobs_page(title, location, seconds_old, offset)
        if page.status == 200:
            page_jobs_df = parse_job_cards(page)
            if page_jobs_df.empty:
                break

            urls = page_jobs_df["job_url"]
            new_jobs = page_jobs_df[
                urls.notna() & ~urls.isin(seen_urls) & ~urls.duplicated()
            ]
            if new_jobs.empty:
                logging.warning(
                    "Bayt page %d added no new job URLs for %s in %s, stopping",
                    offset,
                    title,
                    location,
                )
                break
            seen_urls.update(new_jobs["job_url"])
            all_jobs_df = pd.concat([all_jobs_df, new_jobs], ignore_index=True)
            # Overlap with earlier results does not make a full page the last one.
            if len(page_jobs_df) < 30:
                break
            offset += 1
            times_failed = 0
        elif page.status in [400, 404]:
            break
        elif page.status in [403, 429, 500, 502, 503, 504]:
            times_failed += 1
            if times_failed >= 10:
                logging.warning(
                    f"{page.status}: jobs page failed {times_failed} times, skipping bayt"
                )
                break
            if page.status == 403:
                fetcher.cookies_sat = False
            sleep_time = get_sleep_duration(page.status)
            logging.warning(
                f"{page.status}: jobs page Sleeping for {sleep_time} seconds bayt"
            )
            time.sleep(sleep_time)
        else:
            logging.critical(f"Got {page.status} bayt")
            break

    if not fetch_details:
        return all_jobs_df

    jobs_with_descriptions = scrape_job_details(all_jobs_df)
    return jobs_with_descriptions


def get_sleep_duration(status_code: int):
    if status_code == 429:
        return random.randrange(300, 900, 1) / 100
    return random.randrange(100, 200, 1) / 100
