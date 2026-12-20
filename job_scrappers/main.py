import concurrent.futures
from functools import partial
import pandas as pd
from .linkedin.linkedin import scrape_job_details as scrape_linkedin_details
from .wuzzuf.wuzzuf import scrape_job_details as scrape_wuzzuf_details
from .bayt.bayt import scrape_job_details as scrape_bayt_details
from .techny.techny import scrape_job_details as scrape_techny_details
from .workable import scrape_job_details as scrape_workable_details
from .alion import scrape_job_details as scrape_alion_details


def scrape_details(jobs: pd.DataFrame, *, alion_scrape_from=None):
    linkedin_df = jobs[jobs["site"] == "linkedin"]
    wuzzuf_df = jobs[jobs["site"] == "wuzzuf"]
    bayt_df = jobs[jobs["site"] == "bayt"]
    techny_df = jobs[jobs["site"] == "techny"]
    workable_df = jobs[jobs["site"] == "workable"]
    alion_df = jobs[jobs["site"] == "alion"]
    other_df = jobs[
        ~jobs["site"].isin(["linkedin", "wuzzuf", "bayt", "techny", "workable", "alion"])
    ]

    tasks = [
        (scrape_linkedin_details, linkedin_df),
        (scrape_wuzzuf_details, wuzzuf_df),
        (scrape_bayt_details, bayt_df),
        (scrape_techny_details, techny_df),
        (scrape_workable_details, workable_df),
        (partial(scrape_alion_details, scrape_from=alion_scrape_from), alion_df),
    ]

    dfs = [other_df]
    active_tasks = [(fn, df) for fn, df in tasks if not df.empty]
    if active_tasks:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=len(active_tasks)
        ) as executor:
            futures = [executor.submit(fn, df) for fn, df in active_tasks]
            for future in concurrent.futures.as_completed(futures):
                dfs.append(future.result())

    return pd.concat(dfs, ignore_index=True)
