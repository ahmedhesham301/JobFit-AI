import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from curl_cffi.requests.exceptions import Timeout
from scrapling.engines.toolbelt.custom import Response

from job_scrappers.main import scrape_details
from job_scrappers.techny import scrape_jobs
from job_scrappers.techny.parser import parse_job_cards
from jobs import scrape_techny


def search_page(html, status=200):
    return Response(
        url="https://techny.dev/egypt",
        content=html,
        status=status,
        reason="",
        cookies={},
        headers={},
        request_headers={},
        _log=False,
    )


class TechnyTests(unittest.TestCase):
    @patch("job_scrappers.techny.fetcher.fetch_jobs_page")
    def test_search_timeout_does_not_stop_other_roles(self, fetch):
        fetch.side_effect = [
            Timeout("timed out"),
            search_page('<main><div class="row"><a class="title" href="/2">QA</a></div></main>'),
        ]
        searches = [
            {"role": "devops", "country": "egypt"},
            {"role": "qa", "country": "egypt"},
        ]
        with self.assertLogs(level="WARNING") as logs:
            jobs = scrape_techny(searches, datetime.now(timezone.utc))
        self.assertIn("devops", logs.output[0])
        self.assertEqual(jobs.title.tolist(), ["QA"])

    @patch("job_scrappers.techny.fetcher.fetch_job_page")
    def test_detail_timeout_preserves_other_jobs_and_sites(self, fetch):
        jobs = parse_job_cards(search_page("""
            <main>
              <div class="row"><a class="title" href="/1">First</a></div>
              <div class="row"><a class="title" href="/2">Second</a></div>
              <div class="row"><a class="title" href="/3">Other</a></div>
            </main>
        """))
        jobs.loc[2, ["site", "description"]] = ["indeed", "Cached"]
        fetch.side_effect = [
            Timeout("timed out"),
            search_page("""
                <script type="application/ld+json">
                  {"@type": "JobPosting", "description": "Fetched"}
                </script>
            """),
        ]
        with self.assertLogs(level="WARNING") as logs:
            results = scrape_details(jobs).set_index("title")
        self.assertIn("https://techny.dev/1", logs.output[0])
        self.assertEqual(fetch.call_count, 2)
        self.assertTrue(results.description.isna().loc["First"])
        self.assertEqual(results.loc["Second", "description"], "Fetched")
        self.assertEqual(results.loc["Other", "description"], "Cached")

    def test_company_links_match_search_page(self):
        fixture = Path(__file__).resolve().parents[1] / "job_scrappers/techny/main.html"
        page = search_page(fixture.read_bytes())
        jobs = parse_job_cards(page)
        links = page.css("main .row .c-co a::attr(href)").getall()
        self.assertEqual(len(links), 39)
        expected_urls = ["https://techny.dev" + href for href in links]
        self.assertEqual(jobs.company_url.tolist(), expected_urls)
        self.assertIn("Thndr", jobs.company_name.tolist())

    def test_incomplete_cards_do_not_affect_other_jobs(self):
        page = search_page("""
            <main>
              <div class="row"><a class="title" href="/1">First</a></div>
              <div class="row"><a class="title" href="/2">Second</a>
                <span class="c-co"><a href="/companies/acme">Acme</a></span>
                <span class="c-when">1d</span></div>
              <div class="row"><span class="c-when">2d</span></div>
              <div class="row"><a class="title" href="/3">Third</a></div>
              <div class="row"><a class="title" href="/4">Fourth</a>
                <span class="c-co">Confidential</span></div>
            </main>
        """)
        jobs = parse_job_cards(page)
        self.assertEqual(jobs.title.tolist(), ["First", "Second", "Third", "Fourth"])
        self.assertEqual(
            jobs.company_name.fillna("").tolist(), ["", "Acme", "", "Confidential"]
        )
        self.assertEqual(jobs.company_url.isna().tolist(), [True, False, True, True])
        self.assertEqual(jobs.date_posted.fillna("").tolist(), ["", "1d", "", ""])

    @patch("job_scrappers.techny.fetcher.fetch_jobs_page")
    def test_search_errors_identify_techny(self, fetch):
        fetch.side_effect = [search_page("busy", 503), search_page("error", 418)]
        with self.assertLogs(level="WARNING") as logs:
            scrape_jobs("devops", "egypt", 3600, fetch_details=False)
        self.assertEqual(len(logs.output), 2)
        for message in logs.output:
            self.assertIn("Techny", message)
