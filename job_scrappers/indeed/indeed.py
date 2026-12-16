import logging
from datetime import datetime, timedelta, timezone

import pandas as pd
from curl_cffi import CurlError

from ..data import COUNTRY_MAP, create_df
from .fetcher import build_headers, build_query, fetch_jobs_page
from .parser import parse_job


def _parse_search(payload, title):
    if not isinstance(payload, dict):
        raise ValueError("Invalid Indeed response")
    data = payload.get("data")
    search = data.get("jobSearch") if isinstance(data, dict) else None
    if payload.get("errors"):
        logging.warning("Indeed GraphQL errors for %s: %s", title, payload["errors"])
    if not isinstance(search, dict) or not isinstance(search.get("results"), list):
        raise ValueError("Missing Indeed jobSearch results")
    return search


def scrape_jobs(
    title: str,
    location: str,
    seconds_old: int,
    is_remote: bool = False,
    *,
    scrape_from: datetime | None = None,
) -> pd.DataFrame:
    """Search one role. Indeed includes full descriptions in each results page."""
    if scrape_from is None:
        scrape_from = datetime.now(timezone.utc) - timedelta(seconds=seconds_old)

    country = location.strip()
    config = COUNTRY_MAP.get(country.lower(), {})
    code = config.get("indeed-co")
    if not code:
        logging.warning("No Indeed country code configured for %s", country)
        return create_df()

    rows = []
    stop_scraping = False
    headers = build_headers(code, config.get("indeed-language", "en"))
    cursor = None
    seen_cursors = set()
    seen_keys = set()
    while True:
        query = build_query(title, country, seconds_old, cursor, is_remote)
        try:
            response = fetch_jobs_page(headers, query)
            if response.status != 200:
                logging.warning(
                    "Indeed search failed for %s: HTTP %s", title, response.status
                )
                stop_scraping = response.status in (401, 403, 429)
                break
            search = _parse_search(response.json(), title)
        except (CurlError, ValueError) as error:
            logging.warning("Indeed search failed for %s: %s", title, error)
            break

        previous_count = len(seen_keys)
        for result in search["results"]:
            job = result.get("job") if isinstance(result, dict) else None
            key = job.get("key") if isinstance(job, dict) else None
            if not isinstance(key, str) or not key or key in seen_keys:
                continue
            # Results are relevance-ranked. An old job can precede a newer one.
            seen_keys.add(key)
            try:
                row = parse_job(job, code, scrape_from)
            except (
                AttributeError,
                TypeError,
                ValueError,
                OverflowError,
                OSError,
            ) as error:
                logging.warning("Skipping invalid Indeed job %s: %s", key, error)
                continue
            if row:
                rows.append(row)

        info = search.get("pageInfo")
        cursor = info.get("nextCursor") if isinstance(info, dict) else None
        if not isinstance(cursor, str):
            break
        if not cursor or cursor in seen_cursors or len(seen_keys) == previous_count:
            break
        seen_cursors.add(cursor)

    df = pd.DataFrame.from_records(rows, columns=create_df().columns)
    if stop_scraping:
        df.attrs["stop_scraping"] = True
    return df
