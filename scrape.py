from jobs import (
    scrape_linkedin,
    scrape_wuzzuf,
    scrape_bayt,
    scrape_indeed,
    scrape_himalayas,
    scrape_techny,
    scrape_workable,
    scrape_alion,
)
import os
from database import database
import utils
from datetime import timedelta
import concurrent.futures
import logging
import pandas as pd
from job_scrappers.data import create_df

main_page_scrappers = {
    "linkedin": {
        "fn": scrape_linkedin,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "wuzzuf": {
        "fn": scrape_wuzzuf,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "bayt": {
        "fn": scrape_bayt,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "indeed": {
        "fn": scrape_indeed,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "himalayas": {
        "fn": scrape_himalayas,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "techny": {
        "fn": scrape_techny,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "workable": {
        "fn": scrape_workable,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
    "alion": {
        "fn": scrape_alion,
        "hours": 2,
        "minutes": 0,
        "days": 0,
        "weeks": 0,
    },
}


def scrape_main(
    jobs,
    hours_old,
    concurrency
) -> pd.DataFrame:
    scraper_tasks = []
    all_jobs = create_df()

    for website, value in main_page_scrappers.items():
        if os.getenv(website, "").lower() != "true":
            continue

        previous_website_scrape = database.get_last_website_scrape(website)
        if database.start_website_scrape(
            website,
            minutes=value["minutes"],
            hours=value["hours"],
            days=value["days"],
            weeks=value["weeks"],
        ):
            website_scrape_from = utils.get_scrape_from(
                previous_website_scrape, timedelta(hours=hours_old)
            )
            scraper_tasks.append((value["fn"], (jobs, website_scrape_from)))

    if scraper_tasks:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=concurrency
        ) as executor:
            future_to_name = {
                executor.submit(fn, *args): fn.__name__ for fn, args in scraper_tasks
            }
            for future in concurrent.futures.as_completed(future_to_name):
                task_name = future_to_name[future]
                try:
                    df = future.result()
                    all_jobs = pd.concat([all_jobs, df], ignore_index=True)
                except Exception as e:
                    logging.exception(f"Error while running {task_name}: {e}")

    return all_jobs
