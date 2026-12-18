import unittest
from unittest.mock import patch

from himalayas.main import _remove_credit, scrape


class HimalayasTests(unittest.TestCase):
    @patch("himalayas.main.requests.get")
    def test_scrape_removes_only_trailing_credit(self, get):
        body = "<p>Originally posted on Himalayas, this role is open.</p>"
        credit = '<p>Originally posted on <a href="https://himalayas.app">Himalayas</a></p>'
        job = {
            "pubDate": 1,
            "title": "Engineer",
            "companyName": "Example",
            "employmentType": "Full-time",
            "salaryPeriod": None,
            "minSalary": None,
            "maxSalary": None,
            "applicationLink": "https://example.org/jobs/1",
            "description": body + credit,
        }
        get.return_value.status_code = 200
        get.return_value.json.side_effect = [{"jobs": [job]}, {"jobs": []}]
        with patch("himalayas.main.time.time", return_value=1):
            jobs = scrape("engineer", 3600, "egypt")
        self.assertEqual(jobs.description.tolist(), [body])

    def test_plain_text_and_missing_descriptions(self):
        self.assertEqual(_remove_credit("Role\nOriginally posted on Himalayas "), "Role")
        self.assertIsNone(_remove_credit(None))
