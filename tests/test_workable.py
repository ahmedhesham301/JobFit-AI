import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier
from unittest.mock import Mock, call, patch
from urllib.parse import parse_qs, urlsplit

from curl_cffi.requests.exceptions import Timeout
from scrapling.engines.toolbelt.custom import Response

from job_scrappers.main import scrape_details
from job_scrappers.workable import scrape_job_details, scrape_jobs
from job_scrappers.workable.fetcher import build_search_url, scroll_page
from job_scrappers.workable.parser import parse_job_cards, parse_job_details
from jobs import scrape_workable

FIXTURES = Path(__file__).resolve().parents[1] / "job_scrappers/workable"


def page(content, status=200):
    return Response(
        url="https://jobs.workable.com/search",
        content=content,
        status=status,
        reason="",
        cookies={},
        headers={},
        request_headers={},
        _log=False,
    )


def embedded_page(jobs, **metadata):
    data = {"jobs": jobs, "totalSize": len(jobs), **metadata}
    state = json.dumps({"search": {"data": data}})
    return page(f"<script>window.jobBoard = {{ initialState: {state}, lang: 'en' }}</script>")


class WorkableTests(unittest.TestCase):
    @patch("job_scrappers.workable.fetcher.StealthySession")
    @patch("job_scrappers.workable.fetcher.FetcherSession")
    def test_complete_and_empty_searches_share_http_without_browser(self, client, browser):
        get = client.return_value.__enter__.return_value.get
        get.side_effect = [
            embedded_page([{
                "title": "QA",
                "url": "/view/abc/qa",
                "company": {"title": "Acme", "url": "/company/abc"},
                "locations": ["TELECOMMUTE", "Egypt"],
                "workplace": "remote",
                "employmentType": "Full-time",
                "created": "2026-12-17T12:00:00Z",
                "description": "Preview",
            }]),
            embedded_page([]),
        ]
        jobs = scrape_workable(
            [{"role": role, "country": "egypt"} for role in ("qa", "devops")],
            datetime.now(timezone.utc),
        )
        self.assertEqual(get.call_count, 2)
        browser.assert_not_called()
        self.assertEqual(jobs.job_url.tolist(), ["https://jobs.workable.com/view/abc/qa"])
        self.assertEqual(jobs.iloc[0].company_url, "https://jobs.workable.com/company/abc")
        self.assertEqual(jobs.iloc[0].location, "Egypt")
        self.assertTrue(jobs.iloc[0].is_remote)
        self.assertEqual(jobs.iloc[0].job_type, "Full-time")
        self.assertEqual(jobs.iloc[0].date_posted, "2026-12-17T12:00:00Z")
        self.assertTrue(jobs.description.isna().all())

    @patch("job_scrappers.workable.fetcher.StealthySession")
    @patch("job_scrappers.workable.fetcher.FetcherSession")
    def test_partial_and_invalid_searches_reuse_one_browser(self, client, browser):
        get = client.return_value.__enter__.return_value.get
        first = {"title": "QA", "url": "/view/abc/qa"}
        get.side_effect = [
            embedded_page([first], nextPageToken="more"),
            embedded_page([first], totalSize=10),
            page("<script>window.jobBoard = { initialState: invalid }</script>"),
        ]
        render = browser.return_value.__enter__.return_value.fetch
        render.return_value = page((FIXTURES / "main.html").read_bytes())
        jobs = scrape_workable(
            [{"role": role, "country": "egypt"} for role in ("qa", "devops", "it")],
            datetime.now(timezone.utc),
        )
        self.assertEqual(len(jobs), 300)
        browser.assert_called_once()
        self.assertEqual(render.call_count, 3)
        browser.return_value.__exit__.assert_called_once()

    @patch("job_scrappers.workable.workable.time.sleep")
    @patch("job_scrappers.workable.fetcher.fetch_jobs_page")
    def test_search_retries_transient_statuses_with_same_session(self, search, sleep):
        session = Mock()
        search.side_effect = [
            *(page("busy", status) for status in (403, 429, 500, 502, 503, 504)),
            page("""
                <li data-ui="job-item"><h2 data-ui="job-card-title">
                  <a href="/view/abc/qa">QA</a></h2></li>
            """),
        ]
        with self.assertLogs(level="WARNING"):
            jobs = scrape_jobs("qa", "egypt", 3600, False, session=session)
        self.assertEqual(jobs.title.tolist(), ["QA"])
        self.assertEqual(sleep.call_count, 6)
        self.assertEqual(sleep.call_args_list, [call(0)] * 6)
        for request in search.call_args_list:
            self.assertIs(request.args[-1], session)

    @patch("job_scrappers.workable.workable.time.sleep")
    @patch("job_scrappers.workable.fetcher.fetch_jobs_page")
    def test_search_stops_on_permanent_errors_or_ten_attempts(self, search, sleep):
        for status in (400, 404):
            search.return_value = page("missing", status)
            self.assertTrue(scrape_jobs("qa", "egypt", 3600, False).empty)
            self.assertEqual(search.call_count, 1)
            search.reset_mock()
        sleep.assert_not_called()
        search.return_value = page("busy", 503)
        with self.assertLogs(level="WARNING"):
            self.assertTrue(scrape_jobs("qa", "egypt", 3600, False).empty)
        self.assertEqual(search.call_count, 10)
        self.assertEqual(sleep.call_count, 9)

    @patch("job_scrappers.workable.workable.time.sleep")
    @patch("job_scrappers.workable.fetcher.fetch_job_page")
    def test_details_retry_then_recover_or_skip(self, fetch, sleep):
        jobs = parse_job_cards(page((FIXTURES / "main.html").read_bytes())).iloc[[2]]
        fetch.side_effect = [
            page("busy", 429),
            page("error", 408),
            page((FIXTURES / "job.html").read_bytes()),
        ]
        with self.assertLogs(level="WARNING"):
            result = scrape_job_details(jobs)
        self.assertIn("At Euronet", result.iloc[0].description)
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(sleep.call_args_list, [call(0), call(0)])

        fetch.reset_mock(side_effect=True)
        sleep.reset_mock()
        fetch.return_value = page("gone", 404)
        self.assertTrue(scrape_job_details(jobs).description.isna().all())
        self.assertEqual(fetch.call_count, 1)
        sleep.assert_not_called()

        fetch.reset_mock()
        fetch.return_value = page("busy", 503)
        with self.assertLogs(level="WARNING"):
            self.assertTrue(scrape_job_details(jobs).description.isna().all())
        self.assertEqual(fetch.call_count, 10)
        self.assertEqual(sleep.call_count, 9)

    def test_empty_search_stops_without_scrolling(self):
        browser = Mock()
        browser.locator.return_value.count.return_value = 0
        scroll_page(browser)
        self.assertIn("no-jobs-found", browser.wait_for_selector.call_args.args[0])
        browser.locator.return_value.last.scroll_into_view_if_needed.assert_not_called()

    def test_scroll_waits_for_each_batch_until_reported_total(self):
        browser = Mock()
        cards = Mock()
        cards.count.side_effect = [20, 40, 45]
        heading = Mock()
        heading.all_text_contents.return_value = ["45 jobs"]
        browser.locator.side_effect = [cards, heading]
        scroll_page(browser)
        waits = browser.wait_for_function.call_args_list
        self.assertEqual([wait.kwargs["arg"] for wait in waits], [20, 40])
        self.assertEqual(cards.last.scroll_into_view_if_needed.call_count, 2)

    def test_search_filters(self):
        for age, days in [(3600, "1"), (86460, "1"), (86461, "7"), (604861, "30")]:
            url = urlsplit(build_search_url("C++ & QA", "egypt", age))
            self.assertEqual(url.path, "/search")
            self.assertEqual(
                parse_qs(url.query),
                {"location": ["Egypt"], "query": ["C++ & QA"], "day_range": [days]},
            )
        url = build_search_url("QA", "worldwide", 31 * 86400)
        self.assertEqual(parse_qs(urlsplit(url).query), {"query": ["QA"]})

    def test_saved_search(self):
        jobs = parse_job_cards(page((FIXTURES / "main.html").read_bytes()))
        self.assertEqual(len(jobs), 100)
        self.assertEqual(jobs.job_url.nunique(), 100)
        self.assertTrue(jobs.site.eq("workable").all())
        self.assertTrue(jobs.description.isna().all())
        self.assertTrue(jobs.iloc[1].is_remote)
        job = jobs.iloc[2]
        self.assertEqual(job.title, "DevOps Delivery Engineer")
        self.assertEqual(job.company_name, "Euronet – Payments Infrastructure Segment")
        self.assertTrue(job.job_url.startswith("https://jobs.workable.com/view/"))
        self.assertTrue(job.company_url.startswith("https://jobs.workable.com/company/"))
        self.assertEqual(job.location, "Cairo, Cairo Governorate, Egypt")
        self.assertFalse(job.is_remote)
        self.assertEqual(job.job_type, "Full-time")
        self.assertEqual(job.date_posted, "Posted 22 days ago")

    def test_saved_details_only_include_job_sections(self):
        details = parse_job_details(page((FIXTURES / "job.html").read_bytes()))
        self.assertEqual(details["date_posted"], "Posted 22 days ago")
        self.assertTrue(details["description"].startswith("At Euronet, we don’t"))
        self.assertIn("Docker, containerization, and Kubernetes", details["description"])
        self.assertTrue(details["description"].endswith("Please submit your CV in English."))

    def test_search_uses_matching_json_ld_links_and_handles_incomplete_cards(self):
        jobs = parse_job_cards(page("""
            <script type="application/ld+json">
              {"@type":"ItemList","itemListElement":[
                {"@type":"ListItem","url":"https://jobs.workable.com/view/2"}
              ]}
            </script>
            <li data-ui="job-item"><h2 data-ui="job-card-title">
              <a href="/view/1">First</a></h2></li>
            <li data-ui="job-item"><h2 data-ui="job-card-title"><a>Broken</a></h2></li>
            <li data-ui="job-item"><h2 data-ui="job-card-title">
              <a href="/view/2?ref=search">Second</a></h2>
              <div data-ui="job-card-company-label">
                <a href="https://example.com/jobs">Acme</a></div></li>
        """))
        self.assertEqual(jobs.title.tolist(), ["First", "Second"])
        self.assertEqual(jobs.iloc[1].job_url, "https://jobs.workable.com/view/2")
        self.assertEqual(jobs.iloc[1].company_url, "https://example.com/jobs")
        self.assertTrue(jobs.company_name.isna().iloc[0])

    def test_job_posting_json_ld_takes_precedence(self):
        details = parse_job_details(page("""
            <script type="application/ld+json">{invalid}</script>
            <script type="application/ld+json">{"@type":"Organization"}</script>
            <script type="application/ld+json">
              {"@type":"JobPosting","description":"<p>Build &amp; test</p><p>CI/CD</p>",
               "datePosted":"2026-12-16T15:44:20.742Z"}
            </script>
            <span data-ui="overview-date-posted">Posted 2 days ago</span>
            <div data-ui="job-breakdown-description-parsed-html">Short preview</div>
        """))
        self.assertEqual(details, {
            "description": "Build & test CI/CD",
            "date_posted": "2026-12-16T15:44:20.742Z",
        })

    def test_partial_json_ld_falls_back_per_field(self):
        details = parse_job_details(page("""
            <script type="application/ld+json">
              {"@graph":[{"@type":"JobPosting","datePosted":"2026-12-16"}]}
            </script>
            <div data-ui="job-breakdown-description-parsed-html">Build</div>
            <div data-ui="job-breakdown-requirements-parsed-html">Python</div>
            <div data-ui="job-breakdown-benefits-parsed-html">PTO</div>
            <div data-ui="company-description-parsed-html">Company bio</div>
        """))
        self.assertEqual(details["description"], "Build\n\nPython\n\nPTO")
        self.assertEqual(details["date_posted"], "2026-12-16")

    @patch("job_scrappers.workable.fetcher.render_job_page")
    @patch("job_scrappers.workable.fetcher.fetch_job_page")
    def test_rendering_missing_description_preserves_structured_date(self, fetch, render):
        jobs = parse_job_cards(page("""
            <li data-ui="job-item"><h2 data-ui="job-card-title">
              <a href="/view/abc/qa">QA</a></h2></li>
        """))
        fetch.return_value = page("""
            <script type="application/ld+json">
              {"@type":"JobPosting","datePosted":"2026-12-16"}
            </script>
            <div data-app-root=""></div>
        """)
        render.return_value = page("""
            <span data-ui="overview-date-posted">Posted 2 days ago</span>
            <div data-ui="job-breakdown-description-parsed-html">Test the app</div>
        """)
        result = scrape_job_details(jobs).iloc[0]
        render.assert_called_once_with("https://jobs.workable.com/view/abc/qa")
        self.assertEqual(result.description, "Test the app")
        self.assertEqual(result.date_posted, "2026-12-16")

    @patch("job_scrappers.workable.search_session")
    @patch("job_scrappers.workable.fetcher.fetch_job_page")
    @patch("job_scrappers.workable.fetcher.fetch_jobs_page")
    def test_deferred_details_skip_duplicates_and_cached_jobs(self, search, fetch, session):
        search.side_effect = [Timeout("timed out"), page((FIXTURES / "main.html").read_bytes())]
        with self.assertLogs(level="WARNING") as logs:
            jobs = scrape_workable(
                [{"role": role, "country": "egypt"} for role in ("qa", "devops")],
                datetime.now(timezone.utc),
            )
        self.assertIn("Workable", logs.output[0])
        session.assert_called_once_with()
        browser = session.return_value.__enter__.return_value
        self.assertEqual([call.args[-1] for call in search.call_args_list], [browser, browser])
        session.return_value.__exit__.assert_called_once()
        fetch.assert_not_called()
        jobs = jobs.iloc[[0, 1, 2, 2, 3]].copy()
        jobs.loc[0, "description"] = "Cached"
        jobs.loc[3, "site"] = "indeed"
        both_started = Barrier(2, timeout=3)

        def fetch_details(url, http):
            both_started.wait()
            if url == jobs.loc[1, "job_url"]:
                raise Timeout("timed out")
            return page((FIXTURES / "job.html").read_bytes())

        fetch.side_effect = fetch_details
        with self.assertLogs(level="WARNING"):
            results = scrape_details(jobs).set_index("job_url")
        self.assertEqual(len(results), 4)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(results.loc[jobs.loc[0, "job_url"], "description"], "Cached")
        self.assertTrue(results.description.isna().loc[jobs.loc[1, "job_url"]])
        self.assertIn("At Euronet", results.loc[jobs.iloc[2].job_url, "description"])

    @patch("job_scrappers.workable.workable.FetcherSession")
    @patch("job_scrappers.workable.fetcher.Fetcher.get")
    @patch("job_scrappers.workable.fetcher.StealthyFetcher.fetch")
    def test_fetches_public_pages(self, search, get, details_client):
        fetch = details_client.return_value.__enter__.return_value.get
        get.return_value = embedded_page([], totalSize=1)
        search.return_value = page("""
            <li data-ui="job-item"><h2 data-ui="job-card-title">
              <a href="/view/abc/qa">QA</a></h2></li>
        """)
        fetch.return_value = page("""
            <script type="application/ld+json">
              {"@type":"JobPosting","description":"Test the app"}
            </script>
        """)
        jobs = scrape_jobs("qa", "egypt", 3600)
        self.assertEqual(urlsplit(search.call_args.args[0]).path, "/search")
        self.assertFalse(search.call_args.kwargs["network_idle"])
        fetch.assert_called_once_with("https://jobs.workable.com/view/abc/qa")
        self.assertEqual(jobs.description.tolist(), ["Test the app"])
