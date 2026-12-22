import stats
from database import database
from filter import filter_jobs_by_regex, filter_jobs_by_language
import utils
import pandas as pd
import vars
from datetime import datetime


def pre_description_scrape_clean(jobs: pd.DataFrame, s: stats.Stats) -> pd.DataFrame:
    if len(jobs) == 0:
        return jobs

    jobs = jobs.drop_duplicates(subset=["job_url"], ignore_index=True)
    s.jobs_no_duplicates = len(jobs)

    jobs["title"] = jobs["title"].apply(utils.clean_text)

    jobs["company_name"] = jobs["company_name"].apply(utils.clean_text)

    title_filtered_jobs, remaining = filter_jobs_by_regex(
        jobs, "title", vars.blocked_titles_regex
    )
    database.bulk_insert(remaining, "title_keyword_filter")
    s.jobs_skipped_by_title_filter = len(remaining)

    company_filtered_jobs, remaining = filter_jobs_by_regex(
        title_filtered_jobs, "company_name", vars.blocked_companies_regex
    )
    database.bulk_insert(remaining, "company_filter")
    s.jobs_skipped_by_company_filter = len(remaining)

    return company_filtered_jobs


def post_description_scrape_clean(jobs: pd.DataFrame, s: stats.Stats) -> pd.DataFrame:
    jobs = jobs.dropna(subset=["description"])
    jobs["description"] = jobs["description"].apply(
        utils.clean_text
    )

    a = datetime.now()
    jobs_filtered_by_description_language, remaining = filter_jobs_by_language(
        jobs
    )
    database.bulk_insert(remaining, "description_language")
    s.jobs_skipped_by_description_language_filter = len(remaining)

    s.language_filter_time = datetime.now() - a

    jobs_filtered_by_description_keyword, remaining = filter_jobs_by_regex(
        jobs_filtered_by_description_language,
        "description",
        vars.blocked_descriptions_regex,
    )
    database.bulk_insert(remaining, "description_keyword_filter")
    s.jobs_skipped_by_description_filter = len(remaining)

    remaining, positive_filtered_jobs = filter_jobs_by_regex(
        jobs_filtered_by_description_keyword,
        "description",
        vars.positive_keywords_regex,
    )
    database.bulk_insert(remaining, "positive_keyword_filter")
    s.jobs_skipped_by_positive_filter = len(remaining)

    positive_filtered_jobs["description_hash"] = positive_filtered_jobs[
        "description"
    ].apply(utils.hash_text)

    return positive_filtered_jobs
