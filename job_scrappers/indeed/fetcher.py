from scrapling.fetchers import Fetcher


def fetch_jobs_page(title, location, seconds_old, offset):
    response = Fetcher.get(
        build_search_url(title, location, seconds_old, offset), impersonate="safari_ios"
    )
    return response


def build_headers(country_code, language):
    headers = {
        "content-type": "application/json",
        "indeed-api-key": "161092c2017b5bbab13edb12461a62d5a833871e7cad6d9d475304573de67ac8",
        "accept": "application/json",
        "accept-language": "en-US,en;q=0.9",
        "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Indeed App 193.1",
        "indeed-app-info": "appv=193.1; appid=com.indeed.jobsearch; osv=16.6.1; os=ios; dtype=phone",
        "indeed-co": country_code,  # e.g. "US", "GB", "DE", "EG"
        "indeed-locale": f"{language}-{country_code}",  # e.g. "en-US", "de-DE"
    }


def fetch_job_page(url):
    return Fetcher.get(url)
