import json
import math
import time

from curl_cffi import CurlError
from scrapling.fetchers import Fetcher

# Request format and attribute codes from https://github.com/speedyapply/JobSpy/tree/main/jobspy/indeed
API_URL = "https://apis.indeed.com/graphql"
REMOTE = "DSQF7"
HYBRID = "PAXZC"

SEARCH = """
query GetJobData {
  jobSearch(%s) {
    pageInfo { nextCursor }
    results {
      job {
        key title sourceEmployerName dateOnIndeed
        description { html }
        location { city admin1Code countryCode }
        attributes { key }
        employer {
          name relativeCompanyPageUrl
          dossier { employerDetails { industry } }
        }
      }
    }
  }
}
"""


def build_headers(country_code, language="en"):
    return {
        "content-type": "application/json",
        "indeed-api-key": "161092c2017b5bbab13edb12461a62d5a833871e7cad6d9d475304573de67ac8",
        "accept": "application/json",
        "accept-language": "en-US,en;q=0.9",
        "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Indeed App 193.1",
        "indeed-app-info": "appv=193.1; appid=com.indeed.jobsearch; osv=16.6.1; os=ios; dtype=phone",
        "indeed-co": country_code,
        "indeed-locale": f"{language}-{country_code}",
    }


def build_query(title, location, seconds_old, cursor, is_remote):
    hours = max(1, math.ceil(seconds_old / 3600))
    filters = [f'{{date: {{field: "dateOnIndeed", start: "{hours}h"}}}}']
    if is_remote:
        filters.extend(
            [
                f'{{keyword: {{field: "attributes", keys: ["{REMOTE}"]}}}}',
                f'{{keyword: {{field: "attributes", keys: ["{HYBRID}"], match: MUST_NOT}}}}',
            ]
        )
    where = json.dumps(location, ensure_ascii=False)
    args = [
        f"what: {json.dumps(title, ensure_ascii=False)}",
        f"location: {{where: {where}, radius: 50, radiusUnit: MILES}}",
        "limit: 100",
        "sort: RELEVANCE",
        f"filters: [{', '.join(filters)}]",
    ]
    if cursor:
        args.append(f"cursor: {json.dumps(cursor)}")
    return SEARCH % ", ".join(args)


def fetch_jobs_page(headers, query):
    # Use one retry budget for network failures and server errors.
    for attempt in range(3):
        try:
            response = Fetcher.post(
                API_URL,
                headers=headers,
                json={"query": query},
                timeout=15,
                retries=1,
                stealthy_headers=False,
                follow_redirects=False,
            )
            if response.status < 500 or attempt == 2:
                return response
        except CurlError:
            if attempt == 2:
                raise
        time.sleep(2**attempt)
