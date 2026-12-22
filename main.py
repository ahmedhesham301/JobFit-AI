from dotenv import load_dotenv

load_dotenv()

from rich.logging import RichHandler

from alert import send_email
from filter import filter_jobs
import os
import logging
from stats import s
from datetime import datetime, timezone
import concurrent.futures
from jobs_to_search import jobs
from math import ceil
from database import database
from ai import JobEvaluatorCache
from job_scrappers.main import scrape_details
import scrape
import clean

logging.basicConfig(
    level=logging.WARNING,
    format=":%(message)s",
    handlers=[RichHandler(rich_tracebacks=True)],
    force=True,
)
logging.getLogger("scrapling").propagate = False

SENDER = os.getenv("smtp_email")
PASSWORD = os.getenv("smtp_password")
RECEIVER = os.getenv("receiver_email")


with open("system_instruction.md", "r") as f:
    SYSTEM_INSTRUCTIONS = f.read()
with open("cv.txt", "r") as f:
    CV = f.read()


def main():
    concurrency = int(os.getenv("concurrency", 2))

    run_started_at = datetime.now(timezone.utc)
    database.start_scrape_run(run_started_at)
    t = datetime.now()
    good_fit_jobs = []
    hours_old = 2

    all_jobs = scrape.scrape_main(jobs, hours_old, concurrency)

    s.jobs_scraped_total = len(all_jobs)
    s.scraping_time = datetime.now() - t

    cleaned_jobs = clean.pre_description_scrape_clean(all_jobs, s)

    missing_before_db = int(cleaned_jobs["description"].isna().sum())
    database.get_descriptions(cleaned_jobs)
    missing_after_db = int(cleaned_jobs["description"].isna().sum())
    print(f"{"="*40}\n" * 5)
    print(f"Total jobs to scrape details for {missing_after_db}")
    print(f"{"="*40}\n" * 5)
    jobs_with_description = scrape_details(cleaned_jobs, concurrency)
    missing_after_scrape = int(jobs_with_description["description"].isna().sum())
    s.record_description_counts(missing_before_db, missing_after_db, missing_after_scrape)
    cleaned_jobs_with_descriptions = clean.post_description_scrape_clean(jobs_with_description, s)

    print(f"Total jobs to filter: {len(cleaned_jobs_with_descriptions)}")

    t = datetime.now()
    # The shared cache is created lazily when a job actually needs rating.
    cache = JobEvaluatorCache(SYSTEM_INSTRUCTIONS, CV)
    num_chunks = 5
    jobs_per_chunk = max(1, ceil(len(cleaned_jobs_with_descriptions) / num_chunks))
    jobs_chunks = [
        cleaned_jobs_with_descriptions[i : i + jobs_per_chunk]
        for i in range(0, len(cleaned_jobs_with_descriptions), jobs_per_chunk)
    ]
    print(f"number of jobs per chunk: {jobs_per_chunk}")
    print(f"number of job chunks: {len(jobs_chunks)}")
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = [
            executor.submit(filter_jobs, chunk, SYSTEM_INSTRUCTIONS, CV, cache)
            for chunk in jobs_chunks
        ]
        for future in concurrent.futures.as_completed(futures):
            good_fit_jobs.extend(future.result())

    s.filter_time = datetime.now() - t
    
    
    if len(good_fit_jobs) > 0:
        t = datetime.now()
        send_email(SENDER, RECEIVER, PASSWORD, good_fit_jobs, s.format_summary())
        database.mark_jobs_sent(job["url"] for job in good_fit_jobs)
        s.email_time = datetime.now() - t
    else:
        logging.warning("no good fit jobs")

    s.end_time = datetime.now()
    s.print()


if __name__ == "__main__":
    main()
