import unittest
from unittest.mock import patch

import pandas as pd
from scrapling.engines.toolbelt.custom import Response

from job_scrappers.bayt import scrape_jobs


def search_page(job_ids):
    cards = "".join(
        f'<li data-js-job><h2><a href="/en/egypt/jobs/engineer-{i}/">Job {i}</a></h2></li>'
        for i in job_ids
    )
    return Response(
        url="https://www.bayt.com/en/egypt/jobs/platform-engineer-jobs/",
        content=f"<ul>{cards}</ul>",
        status=200,
        reason="OK",
        cookies={},
        headers={},
        request_headers={},
        _log=False,
    )


@patch("job_scrappers.bayt.fetcher.fetch_jobs_page")
class BaytPaginationTests(unittest.TestCase):
    @patch("job_scrappers.bayt.fetcher.fetch_job_page")
    def test_duplicate_cards_fetch_details_once(self, fetch_details, fetch):
        fetch.return_value = search_page([1, 1])
        fetch_details.return_value = search_page([])
        jobs = scrape_jobs("platform engineer", "egypt", 3600)
        self.assertEqual(jobs.title.tolist(), ["Job 1"])
        fetch_details.assert_called_once_with("https://www.bayt.com/en/egypt/jobs/engineer-1/")

    def test_repeated_full_page_stops_search(self, fetch):
        fetch.side_effect = [search_page(range(30)), search_page(reversed(range(30)))]
        with self.assertLogs(level="WARNING") as logs:
            jobs = scrape_jobs("platform engineer", "egypt", 3600, fetch_details=False)
        self.assertIn("platform engineer", logs.output[0])
        self.assertEqual([call.args[-1] for call in fetch.call_args_list], [1, 2])
        self.assertEqual(jobs.title.tolist(), [f"Job {i}" for i in range(30)])

    def test_overlapping_full_page_still_advances_to_short_last_page(self, fetch):
        fetch.side_effect = [
            search_page(range(30)),
            search_page(range(29, 59)),
            search_page([58, 59]),
        ]
        jobs = scrape_jobs("platform engineer", "egypt", 3600, fetch_details=False)
        self.assertEqual([call.args[-1] for call in fetch.call_args_list], [1, 2, 3])
        self.assertEqual(jobs.title.tolist(), [f"Job {i}" for i in range(60)])

    @patch("job_scrappers.bayt.bayt.parse_job_cards")
    def test_search_continues_past_100_pages_with_new_jobs(self, parse, fetch):
        fetch.return_value.status = 200
        listings = pd.DataFrame({"job_url": [f"/jobs/{i}" for i in range(3001)]})
        parse.side_effect = (
            listings.iloc[start : start + 30] for start in range(0, len(listings), 30)
        )
        jobs = scrape_jobs("platform engineer", "egypt", 3600, fetch_details=False)
        self.assertEqual(fetch.call_count, 101)
        self.assertEqual(jobs.job_url.tolist(), listings.job_url.tolist())
