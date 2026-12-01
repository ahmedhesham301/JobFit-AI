from scrapling.fetchers import Fetcher
from ..utils import solve_captcha
from urllib.parse import urlencode

kwargs = None
cookies_sat = False

ALLOWED_COOKIES = {"cf_clearance"}
SECONDS_OLD_GRACE = 60


def _get_kwargs():
    global kwargs, cookies_sat
    if not cookies_sat:
        kwargs = solve_captcha("https://www.bayt.com/en/egypt/", ALLOWED_COOKIES)
        cookies_sat = True
    return kwargs


def fetch_jobs_page(title, location, seconds_old, offset):
    return Fetcher.get(
        build_search_url(title, location, seconds_old, offset), **_get_kwargs()
    )


def build_search_url(title, location, seconds_old, offset):
    base_url = f"https://www.bayt.com/en/{location}/jobs/{title.replace(' ', '-')}-jobs"
    params = {
        "options[sort][]": "d",
        "page": offset,
    }
    if seconds_old <= 86400 + SECONDS_OLD_GRACE:
        params["filters[jb_last_modification_date_interval][]"] = 3
    elif seconds_old <= 604800 + SECONDS_OLD_GRACE:
        params["filters[jb_last_modification_date_interval][]"] = 2
    elif seconds_old <= 2592000 + SECONDS_OLD_GRACE:
        params["filters[jb_last_modification_date_interval][]"] = 1

    query_string = urlencode(params)
    return f"{base_url}/?{query_string}"


def fetch_job_page(url):
    return Fetcher.get(url, **_get_kwargs())
