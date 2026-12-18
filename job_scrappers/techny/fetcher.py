from urllib.parse import urlencode
from scrapling.fetchers import Fetcher
from ..data import COUNTRY_MAP


SECONDS_OLD_GRACE = 60




def fetch_jobs_page(title, location, seconds_old):
    return Fetcher.get(
        build_search_url(title, location, seconds_old)
    )


def fetch_job_page(url):
    return Fetcher.get(url)


def build_search_url(title, location, seconds_old):
    base_url = "https://techny.dev/"
    country = COUNTRY_MAP.get(location.lower(), {}).get("techny", location)
    if country:
        base_url += country
    params = {
        "q": title,
    }
    if seconds_old <= 604800 + SECONDS_OLD_GRACE:
        params["posted"] = "7"
    elif seconds_old <= 2592000 + SECONDS_OLD_GRACE:
        params["posted"] = "30"
    elif seconds_old <= 7776000 + SECONDS_OLD_GRACE:
        params["posted"] = "90"

    query_string = urlencode(params)
    query_string += "&all=1"
    return f"{base_url}?{query_string}"
