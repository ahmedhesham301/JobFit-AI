import himalayas.main as himalayas
import pandas as pd
import utils
import job_scrappers.linkedin
import job_scrappers.wuzzuf
import job_scrappers.bayt
import job_scrappers.indeed
import job_scrappers.techny
import job_scrappers.workable
import job_scrappers.alion
from job_scrappers.data import create_df
import time
from job_scrappers.data import COUNTRY_MAP


def scrape_linkedin(jobs, scrape_from):
    jobs_without_description = create_df()
    for job in jobs:
        df = job_scrappers.linkedin.scrape_jobs(
            job["role"], job["country"], utils.get_seconds_old(scrape_from), False
        )
        jobs_without_description = pd.concat(
            [jobs_without_description, df], ignore_index=True
        )
        time.sleep(0.5)
    return jobs_without_description


def scrape_himalayas(jobs, scrape_from):
    jobs_without_description = create_df()

    for job in jobs:
        df = himalayas.scrape(
            job["role"], utils.get_seconds_old(scrape_from), job["country"]
        )
        jobs_without_description = pd.concat(
            [jobs_without_description, df], ignore_index=True
        )
        # utils.print_found_jobs(jobTitle, "himalayas", country, jobs)
    return jobs_without_description


def scrape_wuzzuf(jobs, scrape_from):
    jobs_without_description = create_df()
    seconds_old = utils.get_seconds_old(scrape_from)
    for job in jobs:
        location = COUNTRY_MAP.get(job["country"].lower(), {}).get(
            "wuzzuf", job["country"]
        )
        df = job_scrappers.wuzzuf.scrape_jobs(job["role"], location, seconds_old, False)
        jobs_without_description = pd.concat(
            [jobs_without_description, df], ignore_index=True
        )
    return jobs_without_description


def scrape_bayt(jobs, scrape_from):
    jobs_without_description = create_df()
    seconds_old = utils.get_seconds_old(scrape_from)
    for job in jobs:
        df = job_scrappers.bayt.scrape_jobs(
            job["role"], job["country"], seconds_old, False
        )
        jobs_without_description = pd.concat(
            [jobs_without_description, df], ignore_index=True
        )
    return jobs_without_description


def scrape_indeed(jobs, scrape_from):
    jobs_with_description = create_df()
    for job in jobs:
        df = job_scrappers.indeed.scrape_jobs(
            job["role"],
            job["country"],
            utils.get_seconds_old(scrape_from),
            job.get("is_remote", False),
            scrape_from=scrape_from,
        )
        jobs_with_description = pd.concat(
            [jobs_with_description, df], ignore_index=True
        )
        if df.attrs.get("stop_scraping"):
            break
    return jobs_with_description


def scrape_workable(jobs, scrape_from):
    return _scrape_with_browser(job_scrappers.workable, jobs, scrape_from)


def scrape_alion(jobs, scrape_from):
    return _scrape_with_browser(job_scrappers.alion, jobs, scrape_from)


def _scrape_with_browser(scraper, jobs, scrape_from):
    if not jobs:
        return create_df()
    results = [create_df()]
    with scraper.search_session() as session:
        for job in jobs:
            df = scraper.scrape_jobs(
                job["role"],
                job["country"],
                utils.get_seconds_old(scrape_from),
                fetch_details=False,
                session=session,
            )
            results.append(df)
            if df.attrs.get("stop_scraping"):
                break
    return pd.concat(results, ignore_index=True)


def scrape_techny(jobs, scrape_from):
    jobs_without_description = create_df()
    seconds_old = utils.get_seconds_old(scrape_from)
    for job in jobs:
        df = job_scrappers.techny.scrape_jobs(job["role"], job["country"], seconds_old, False)
        jobs_without_description = pd.concat(
            [jobs_without_description, df], ignore_index=True
        )
    return jobs_without_description
