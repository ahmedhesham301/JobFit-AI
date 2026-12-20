import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from curl_cffi.requests.exceptions import Timeout
from patchright.sync_api import TimeoutError as BrowserTimeout
from scrapling.engines.toolbelt.custom import Response

from job_scrappers.alion import scrape_job_details, scrape_jobs
from job_scrappers.alion.fetcher import build_search_url, scroll_page
from job_scrappers.alion.parser import parse_job_cards, parse_job_details
from job_scrappers.data import create_df
from job_scrappers.main import scrape_details
from jobs import scrape_alion

FIXTURES = Path(__file__).resolve().parents[1] / "job_scrappers/alion"


def page(content, status=200):
    return Response(
        url="https://alion.io/jobs",
        content=content,
        status=status,
        reason="",
        cookies={},
        headers={},
        request_headers={},
        _log=False,
    )


def search(*jobs):
    positions = "".join(
        f'<div class="job_item_position"><div><div>'
        f'<span class="job_chip_date">{date}</span>'
        f'<a href="/job/{slug}"><h3>{slug}</h3></a>'
        f'</div><div>Junior · Remote (Egypt)</div></div></div>'
        for slug, date in jobs
    )
    return page(f'<section id="job_items"><article class="job_item">{positions}</article></section>')


class AlionTests(unittest.TestCase):
    def test_url(self):
        self.assertEqual(
            build_search_url("devops", "Egypt"),
            "https://alion.io/jobs?search=devops&location_ids=24",
        )
        url = build_search_url("C++ & QA", "worldwide")
        self.assertEqual(parse_qs(urlsplit(url).query), {"search": ["C++ & QA"]})
        with self.assertLogs(level="WARNING"):
            self.assertTrue(scrape_jobs("qa", "germany", 1).empty)

    def test_saved_search(self):
        jobs = parse_job_cards(page((FIXTURES / "main.html").read_bytes()))
        self.assertEqual(list(jobs.columns), list(create_df().columns))
        self.assertEqual(len(jobs), 99)
        self.assertEqual(jobs.job_url.nunique(), 99)
        self.assertTrue(jobs.site.eq("alion").all())
        self.assertTrue(jobs.description.isna().all())
        self.assertFalse(jobs.job_url.str.contains("td-synnex").any())
        self.assertEqual(jobs.iloc[0].company_name, jobs.iloc[1].company_name)
        self.assertEqual(jobs.iloc[0].id, "6579234")
        self.assertEqual(jobs.iloc[0].date_posted, "1 day ago")
        self.assertEqual(jobs.iloc[1].date_posted, "20 days ago")
        job = jobs[jobs.company_name == "Klivvr"].iloc[0]
        self.assertEqual(job.job_url, "https://alion.io/job/klivvr-devops-engineer")
        self.assertEqual(job.title, "DevOps Engineer")
        self.assertEqual(job.location, "Cairo, Egypt")
        self.assertFalse(job.is_remote)
        self.assertEqual(job.job_type, "Full-Time")
        self.assertEqual(job.job_level, "Junior")
        self.assertEqual(job.scraped_experience_years, 2)
        self.assertIn("Kubernetes", job.skills)
        self.assertNotIn("+3", job.skills)
        self.assertTrue(jobs.is_remote.any())

    @patch("job_scrappers.alion.fetcher.fetch_job_page")
    def test_saved_details(self, fetch):
        fetch.return_value = page((FIXTURES / "details.html").read_bytes())
        jobs = parse_job_cards(search(("klivvr-devops-engineer", "Listed since Jan 2026")))
        job = scrape_job_details(jobs).iloc[0]
        self.assertEqual(job.title, "DevOps Engineer")
        self.assertEqual(job.company_name, "Klivvr")
        self.assertEqual(job.company_url, "https://alion.io/company/klivvr")
        self.assertEqual(job.location, "Cairo, Egypt")
        self.assertEqual(job.job_type, "FULL_TIME")
        self.assertEqual(job.scraped_experience_years, 2)
        self.assertEqual(job.industry, "Digital Banks & Neobanks")
        self.assertEqual(job.date_posted, "2026-01-25T15:16:22+00:00")
        self.assertIn("Kubernetes", job.skills)
        self.assertIn("We’re looking for a DevOps Engineer", job.description)
        self.assertNotIn("<strong>", job.description)
        self.assertNotIn("Similar jobs", job.description)

    def test_structured_data_and_fallback(self):
        html = """
            <script type="application/ld+json">{invalid}</script>
            <script type="application/ld+json">[{"@type":"Organization"},
             {"@type":"JobPosting","description":"<p>Build &amp; deploy</p>",
              "datePosted":"2026-01-25"}]</script>
            <div data-job-description><b>Actual</b> job</div>
            <div>More from the company</div>
        """
        details = parse_job_details(page(html))
        self.assertEqual(details["description"], "Build & deploy")
        details = parse_job_details(page(html.replace("<p>Build &amp; deploy</p>", "")))
        self.assertEqual(details, {"description": "Actual job", "date_posted": "2026-01-25"})
        self.assertEqual(parse_job_details(page("unavailable")), {})

    def test_bad_and_duplicate_links(self):
        jobs = parse_job_cards(search(("abc?ref=1", ""), ("abc", ""), ("", ""), ("xyz", "")))
        self.assertEqual(jobs.job_url.tolist(), ["https://alion.io/job/abc", "https://alion.io/job/xyz"])
        self.assertTrue(jobs.company_name.isna().all())

    def test_scroll_follows_new_paths_until_repeated_batch(self):
        browser = Mock()
        cards = browser.locator.return_value
        cards.evaluate_all.side_effect = [
            (2, ["/job/old", "/job/cached"]),
            (3, ["/job/old", "/job/older", "/job/cached"]),
            (4, ["/job/old", "/job/older", "/job/cached", "/job/new"]),
            (5, ["/job/old", "/job/older", "/job/cached", "/job/new", "/job/new"]),
        ]
        self.assertTrue(scroll_page(browser))
        self.assertEqual(cards.last.scroll_into_view_if_needed.call_count, 3)
        waits = browser.wait_for_function.call_args_list[1:]
        self.assertEqual([call.kwargs["arg"][1] for call in waits], [2, 3, 4])

    def test_empty_scroll_timeout_and_unconfirmed_filters(self):
        browser = Mock()
        cards = browser.locator.return_value
        cards.evaluate_all.return_value = (0, [])
        self.assertTrue(scroll_page(browser))
        cards.last.scroll_into_view_if_needed.assert_not_called()
        cards.evaluate_all.return_value = (1, ["/job/1"])
        browser.wait_for_function.side_effect = [None, BrowserTimeout("end")]
        self.assertTrue(scroll_page(browser))
        cards.last.scroll_into_view_if_needed.assert_called_once()
        browser.wait_for_function.side_effect = BrowserTimeout("load")
        with self.assertLogs(level="WARNING"):
            self.assertFalse(scroll_page(browser))

    @patch("job_scrappers.alion.fetcher.fetch_job_page")
    @patch("job_scrappers.alion.fetcher.fetch_jobs_page")
    def test_lookback_after_scrolling(self, fetch, detail):
        fetch.return_value = search(
            ("old", "10 days ago"), ("older", "Listed since Jan 2020"),
            ("new", "5 minutes ago"), ("unknown", "Today"), ("boundary", "2 hours ago"),
            ("ancient", "2 years ago"), ("recent", "30 seconds ago"),
        )
        jobs = scrape_jobs("devops", "egypt", 7200, False)
        self.assertEqual(jobs.title.tolist(), ["new", "unknown", "boundary", "recent"])
        detail.assert_not_called()
        detail.return_value = page((FIXTURES / "details.html").read_bytes())
        cutoff = datetime(2026, 2, 1, tzinfo=timezone.utc)
        self.assertTrue(scrape_details(jobs.iloc[[1]], alion_scrape_from=cutoff).empty)

    @patch("job_scrappers.alion.fetcher.fetch_job_page")
    @patch("job_scrappers.alion.fetcher.StealthySession")
    def test_shared_session_and_blocked_search(self, browser, detail):
        session = browser.return_value.__enter__.return_value
        responses = iter([
            search(("first", "now")), search(("second", "now")), page("blocked", 403),
        ])

        def fetch(url, page_action, **kwargs):
            tab = Mock()
            tab.locator.return_value.evaluate_all.return_value = (0, [])
            page_action(tab)
            return next(responses)

        session.fetch.side_effect = fetch
        roles = [{"role": title, "country": "egypt"} for title in ("a", "b", "c", "d")]
        with self.assertLogs(level="WARNING"):
            jobs = scrape_alion(roles, datetime.now(timezone.utc) - timedelta(hours=2))
        self.assertEqual(jobs.title.tolist(), ["first", "second"])
        self.assertEqual(session.fetch.call_count, 3)
        browser.assert_called_once()
        browser.return_value.__exit__.assert_called_once()
        detail.assert_not_called()

    @patch("job_scrappers.alion.alion.time.sleep")
    @patch("job_scrappers.alion.fetcher.fetch_job_page")
    def test_cached_duplicates_failures_and_other_sites(self, fetch, sleep):
        jobs = parse_job_cards(search(("cache", ""), ("error", ""), ("other", ""), ("ok", "")))
        jobs.loc[2, ["site", "description"]] = ["indeed", "Other site"]
        jobs = jobs.iloc[[0, 1, 2, 3, 0, 3]].reset_index(drop=True)
        jobs.loc[4, "description"] = "Cached"

        def get(url, session):
            if url.endswith("/error"):
                raise Timeout("timed out")
            return page("<div data-job-description>Fetched</div>")

        fetch.side_effect = get
        with self.assertLogs(level="WARNING"):
            result = scrape_details(jobs).set_index("title")
        self.assertEqual(len(result), 4)
        self.assertEqual(result.loc["cache", "description"], "Cached")
        self.assertEqual(result.loc["other", "description"], "Other site")
        self.assertEqual(result.loc["ok", "description"], "Fetched")
        self.assertTrue(result.description.isna().loc["error"])
        self.assertEqual(fetch.call_count, 4)
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(len({id(call.args[1]) for call in fetch.call_args_list}), 1)

    @patch("job_scrappers.alion.alion.time.sleep")
    @patch("job_scrappers.alion.fetcher.fetch_job_page")
    @patch("job_scrappers.alion.fetcher.fetch_jobs_page")
    def test_retries_and_permanent_errors(self, search_page, detail, sleep):
        search_page.side_effect = [page("busy", 503), search(("abc", "unknown"))]
        detail.side_effect = [page("busy", 429), page("<div data-job-description>Done</div>")]
        with self.assertLogs(level="WARNING"):
            jobs = scrape_jobs("qa", "egypt", 7200)
        self.assertEqual(jobs.description.tolist(), ["Done"])
        self.assertEqual(sleep.call_count, 2)
        search_page.side_effect = [page("missing", 404)]
        with self.assertLogs(level="WARNING"):
            jobs = scrape_jobs("qa", "egypt", 7200)
        self.assertTrue(jobs.empty)
        self.assertEqual(list(jobs.columns), list(create_df().columns))
        self.assertEqual(search_page.call_count, 3)
