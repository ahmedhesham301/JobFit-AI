import logging
import time
import re
from ai import generate
import json
import sqlite3
from google.genai.errors import ServerError, ClientError
from httpx import RemoteProtocolError
from database import database
from stats import s
import os
from lingua import LanguageDetectorBuilder
import vars

rate = os.getenv("rate") == "true"


def filter_jobs_by_regex(jobs, key, regex):
    mask = jobs[key].str.contains(
        regex,
        case=False,
        regex=True,
        na=False,
    )

    skipped = jobs[mask].copy()
    remaining = jobs[~mask].copy()

    return remaining, skipped


def filter_jobs_by_language(jobs):
    detector = LanguageDetectorBuilder.from_all_languages().build()
    remaining = jobs.iloc[0:0].copy()
    skipped = jobs.iloc[0:0].copy()
    for _, row in jobs.iterrows():
        language = detector.detect_language_of(row["description"])
        if language in vars.accepted_languages:
            remaining.loc[len(remaining)] = row
        else:
            skipped.loc[len(skipped)] = row

    return remaining, skipped


def is_location_accepted(
    scrape_location,
    ai_locations,
    allowed_locations,
    website,
    work_arrangement,
    remote_scope,
):
    if website == "himalayas":
        return True

    allowed_locations = {location.strip().lower() for location in allowed_locations} - {
        "",
        "not_mentioned",
    }
    # Unknown work arrangements remain eligible regardless of location metadata.
    if work_arrangement == "unknown":
        return True

    scrape_location = (
        scrape_location.strip().lower() if isinstance(scrape_location, str) else ""
    )
    ai_locations = {
        item.strip().lower()
        for item in (ai_locations or [])
        if item and item.strip().lower() not in {"", "not_mentioned"}
    }
    # Remote jobs can pass without an explicit AI location restriction.
    if work_arrangement == "remote" and not ai_locations:
        return True
    # Allow worldwide remote jobs regardless of any company HQ / office locations mentioned
    if (
        work_arrangement == "remote"
        and (remote_scope or "").lower() in allowed_locations
    ):
        return True
    # Otherwise, missing location evidence must be absent from both sources.
    if not scrape_location and not ai_locations:
        return True

    if ai_locations:
        return bool(ai_locations & allowed_locations)

    if scrape_location:
        scrape_lower = scrape_location.lower()
        for loc in allowed_locations:
            if re.search(r"\b" + re.escape(loc) + r"\b", scrape_lower):
                return True

    return False


def filter_jobs(jobs, system_instruction, cv, cache):
    """Save filtered jobs, optionally rating eligible jobs with Gemini."""
    good_fit_jobs = []
    for i, job in jobs.iterrows():
        job = job.to_dict()

        description_id = database.insert_description(job["description"])
        evaluation_hash = database.get_evaluation_hash(job, system_instruction, cv)
        saved_info = database.get_info_from_hash(evaluation_hash)
        evaluation_id = saved_info["id"] if saved_info is not None else None
        if saved_info is not None:
            s.cache_hits += 1

        if rate and not saved_info:
            try_count = 3
            while try_count > 0:
                try:
                    logging.warning(f"index is {i}")
                    ai_response = generate(
                        job["title"],
                        job["description"],
                        cache,
                    )
                    ai_response_dict = json.loads(ai_response)

                    evaluation_id = database.insert_evaluation(
                        evaluation_hash, description_id, ai_response_dict
                    )
                    saved_info = database.get_info_from_hash(evaluation_hash)

                    break

                except (ValueError, KeyError, TypeError, sqlite3.IntegrityError) as e:
                    try_count -= 1
                    logging.warning("Invalid AI evaluation: %s", e)

                except ServerError as e:

                    if e.details["error"]["code"] == 503:
                        try_count -= 1
                        logging.warning("sleeping to after The model is overloaded.")
                        time.sleep(3)
                    else:
                        logging.critical(e.details)
                        return 1

                except ClientError as e:
                    if (
                        e.details["error"]["code"] == 429
                        and e.details["error"]["status"] == "RESOURCE_EXHAUSTED"
                    ):
                        logging.error("RESOURCE_EXHAUSTED sleeping for 60 seconds")
                        try_count -= 1
                        time.sleep(60)
                    else:
                        logging.critical(e.details)
                        return 1

                except RemoteProtocolError as e:
                    try_count -= 1
                    logging.exception("sleeping after RemoteProtocolError")
                    time.sleep(3)

            else:
                logging.critical("All attempts failed")
                continue

            s.total_jobs_rated += 1

        database.insert_job(job, evaluation_id=evaluation_id)

        if (
            saved_info is not None
            # and "non_target" not in saved_info["role_families"]
            and saved_info["percentage"] >= 60
            and not saved_info["hard_blockers"]
            and not (
                saved_info["work_authorization"]
                in ["specific_authorization_required", "local_authorization_required"]
                and saved_info["visa_sponsorship"] in ["not_available"]
            )
            and is_location_accepted(
                job.get("location"),
                saved_info["allowed_locations"],
                vars.allowed_locations,
                job.get("site"),
                work_arrangement=saved_info["work_arrangement"],
                remote_scope=saved_info.get("remote_scope"),
            )
            and not database.is_job_sent_recently(
                job.get("job_url"),
                hours=48,
            )
        ):
            good_fit_jobs.append(
                {
                    **saved_info,
                    "location": job.get("location"),
                    "title": job["title"],
                    "company_name": job.get("company_name"),
                    "site": job.get("site"),
                    "url": job["job_url"],
                    "why I'm I a good fit": saved_info["why_good_fit"],
                    "what I'm I missing": saved_info["what_is_missing"],
                    "percentage": saved_info["percentage"],
                }
            )
    return good_fit_jobs
