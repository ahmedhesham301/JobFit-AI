import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import pandas as pd
from curl_cffi import CurlError
from scrapling.engines.toolbelt.custom import Response

from job_scrappers.data import create_df
from job_scrappers.indeed.fetcher import API_URL, build_query
from job_scrappers.main import scrape_details
from jobs import scrape_indeed
from jobs_to_search import indeed_jobs, jobs


CUTOFF = datetime(2026, 1, 1, tzinfo=timezone.utc)
SEARCH = {"role": "software engineer", "country": "Egypt"}
JOB = {
    "key": "abc",
    "title": "Software Engineer",
    "dateOnIndeed": int(CUTOFF.timestamp() * 1000),
    "description": {"html": "<p>Python &amp; Go</p><ul><li>Linux</li></ul>"},
    "location": {"city": "القاهرة", "countryCode": "EG"},
    "employer": {"name": "Example", "relativeCompanyPageUrl": "/cmp/Example"},
    "attributes": [{"key": "CF3CP"}, {"key": "DSQF7"}],
}


def response(status, payload=None):
    return Response(
        url=API_URL,
        content=json.dumps(payload).encode(),
        status=status,
        reason="",
        cookies={},
        headers={"content-type": "application/json"},
        request_headers={},
        method="POST",
        _log=False,
    )


def page(*jobs, cursor=None):
    search = {
        "pageInfo": {"nextCursor": cursor},
        "results": [{"job": job} for job in jobs],
    }
    return response(200, {"data": {"jobSearch": search}})


class IndeedTests(unittest.TestCase):
    def scrape(self, *responses, jobs=(SEARCH,)):
        with patch(
            "job_scrappers.indeed.fetcher.Fetcher.post", side_effect=responses
        ) as post:
            self.requests = post.call_args_list
            return scrape_indeed(jobs, CUTOFF)

    def test_wrapper_combines_roles_and_applies_remote_per_search(self):
        remote = dict(SEARCH, role="backend", is_remote=True)
        df = self.scrape(page(JOB), page(dict(JOB, key="def")), jobs=[SEARCH, remote])
        self.assertEqual(df.id.tolist(), ["abc", "def"])
        self.assertEqual(df.index.tolist(), [0, 1])
        first, second = [r.kwargs["json"]["query"] for r in self.requests]
        self.assertIn('what: "software engineer"', first)
        self.assertNotIn("MUST_NOT", first)
        self.assertIn('what: "backend"', second)
        self.assertIn("MUST_NOT", second)

    def test_germany_searches_are_specific_to_indeed(self):
        germany = [job for job in indeed_jobs if job["country"] == "germany"]
        self.assertFalse(any(job["country"] == "germany" for job in jobs))
        self.assertEqual(
            [job["role"] for job in germany],
            [job["role"] for job in jobs if job["country"] == "egypt"],
        )
        listing = dict(JOB, location={"city": "Berlin", "countryCode": "DE"})
        df = self.scrape(page(listing), jobs=[germany[0]])
        request = self.requests[0].kwargs
        self.assertEqual(request["headers"]["indeed-co"], "DE")
        self.assertEqual(request["headers"]["indeed-locale"], "de-DE")
        self.assertIn('where: "germany"', request["json"]["query"])
        self.assertEqual(df.iloc[0].location, "Berlin, Germany")
        self.assertEqual(df.iloc[0].job_url, "https://de.indeed.com/viewjob?jk=abc")
        self.assertEqual(df.iloc[0].company_url, "https://de.indeed.com/cmp/Example")

    def test_query_escapes_inputs_and_rounds_up_hours(self):
        title = 'مهندس "Python"'
        cursor = 'a"b'
        query = build_query(title, "Egypt", 7201, cursor, True)
        self.assertIn(json.dumps(title, ensure_ascii=False), query)
        self.assertIn(json.dumps(cursor), query)
        self.assertIn('start: "3h"', query)
        self.assertIn('keys: ["DSQF7"]', query)
        self.assertIn('keys: ["PAXZC"], match: MUST_NOT', query)

    def test_inline_description_and_source_fields(self):
        df = self.scrape(page(JOB))
        request = self.requests[0]
        self.assertEqual(request.args, (API_URL,))
        self.assertEqual(request.kwargs["headers"]["indeed-co"], "EG")
        self.assertEqual(request.kwargs["headers"]["indeed-locale"], "en-EG")
        self.assertNotIn("MUST_NOT", request.kwargs["json"]["query"])
        self.assertTrue(df.columns.equals(create_df().columns))
        row = scrape_details(df).iloc[0]
        self.assertEqual(row.site, "indeed")
        self.assertEqual(row.job_url, "https://eg.indeed.com/viewjob?jk=abc")
        self.assertEqual(row.company_url, "https://eg.indeed.com/cmp/Example")
        self.assertEqual(row.company_name, "Example")
        self.assertEqual(row.location, "القاهرة, Egypt")
        self.assertEqual(row.job_type, "Full-time")
        self.assertTrue(row.is_remote)
        self.assertEqual(row.description, "Python & Go Linux")
        self.assertEqual(row.date_posted, CUTOFF.isoformat())

    def test_cutoff_pagination_and_duplicate_keys(self):
        old = dict(JOB, key="old", dateOnIndeed=JOB["dateOnIndeed"] - 1)
        second = dict(JOB, key="def")
        df = self.scrape(
            page(old, cursor="next"),
            page(JOB, JOB, cursor="last"),
            page(JOB, second, cursor="next"),
        )
        self.assertEqual(df.id.tolist(), ["abc", "def"])
        self.assertEqual(len(self.requests), 3)
        self.assertIn('cursor: "next"', self.requests[1].kwargs["json"]["query"])

    def test_optional_fields_and_invalid_jobs(self):
        hybrid = dict(
            JOB,
            employer=None,
            sourceEmployerName="Fallback",
            attributes=[{"key": "DSQF7"}, {"key": "PAXZC"}],
            description=None,
        )
        with self.assertLogs(level="WARNING"):
            df = self.scrape(page(None, {}, {"key": "bad", "title": "Bad"}, hybrid))
        self.assertEqual(len(df), 1)
        self.assertFalse(df.iloc[0].is_remote)
        self.assertTrue(pd.isna(df.iloc[0].description))
        self.assertEqual(df.iloc[0].company_name, "Fallback")

    def test_rate_limit_keeps_prior_page_and_stops_batch(self):
        with self.assertLogs(level="WARNING"):
            df = self.scrape(
                page(JOB, cursor="more"), response(429), jobs=[SEARCH, SEARCH]
            )
        self.assertEqual(df.id.tolist(), ["abc"])
        self.assertEqual(len(self.requests), 2)

    def test_graphql_error_does_not_drop_other_roles(self):
        error = response(200, {"data": None, "errors": [{"message": "bad"}]})
        with self.assertLogs(level="WARNING"):
            df = self.scrape(error, page(JOB), jobs=[SEARCH, SEARCH])
        self.assertEqual(df.id.tolist(), ["abc"])

    @patch("job_scrappers.indeed.fetcher.time.sleep")
    def test_retry_server_error_and_empty_schema(self, sleep):
        df = self.scrape(response(503), page())
        sleep.assert_called_once_with(1)
        self.assertTrue(df.empty)
        self.assertTrue(df.columns.equals(create_df().columns))

    @patch("job_scrappers.indeed.fetcher.time.sleep")
    def test_network_failure_keeps_completed_pages(self, sleep):
        with self.assertLogs(level="WARNING"):
            df = self.scrape(page(JOB, cursor="more"), *[CurlError("timeout")] * 3)
        self.assertEqual(df.id.tolist(), ["abc"])
        self.assertEqual(len(self.requests), 4)
        self.assertEqual(sleep.call_count, 2)
