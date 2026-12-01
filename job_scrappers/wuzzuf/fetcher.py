from urllib.parse import urlencode
from scrapling.fetchers import Fetcher
from ..data import COUNTRY_MAP
from ..utils import solve_captcha

kwargs = None
cookies_sat = False

ALLOWED_COOKIES = {"cf_clearance", "countryIso", "language"}
SECONDS_OLD_GRACE = 60


def _get_kwargs():
    global kwargs, cookies_sat
    if not cookies_sat:
        kwargs = solve_captcha("https://wuzzuf.net/jobs/egypt", ALLOWED_COOKIES)
        cookies_sat = True
    return kwargs


def fetch_jobs_page(title, location, seconds_old, offset):
    return Fetcher.get(
        build_search_url(title, location, seconds_old, offset), **_get_kwargs()
    )


def fetch_job_page(url):
    return Fetcher.get(url, **_get_kwargs())


def build_search_url(title, location, seconds_old, offset):
    base_url = "https://wuzzuf.net/search/jobs"
    country = COUNTRY_MAP.get(location.lower(), {}).get("wuzzuf", location)
    params = {
        "q": title,
        "filters[country][0]": country,
        "start": offset,
    }
    if seconds_old <= 86400 + SECONDS_OLD_GRACE:
        params["filters[post_date][0]"] = "within_24_hours"
    elif seconds_old <= 604800 + SECONDS_OLD_GRACE:
        params["filters[post_date][0]"] = "within_1_week"

    query_string = urlencode(params)
    return f"{base_url}?{query_string}"
