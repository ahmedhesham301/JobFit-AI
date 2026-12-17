import unittest
from email import message_from_string, policy
from unittest.mock import patch

import pandas as pd

from alert import send_email


class AlertTests(unittest.TestCase):
    @patch("alert.smtplib.SMTP")
    def test_company_and_website_in_both_email_formats(self, smtp):
        jobs = [
            {"title": "Analyst", "company_name": pd.NA, "percentage": 70},
            {
                "title": "Developer",
                "company_name": "A & B",
                "site": "linkedin",
                "percentage": 90,
            },
        ]
        send_email("from@example.org", "to@example.org", "password", jobs)
        connection = smtp.return_value.__enter__.return_value
        message = message_from_string(
            connection.sendmail.call_args.kwargs["msg"], policy=policy.default
        )
        plain, html = (part.get_content() for part in message.iter_parts())
        self.assertIn("Developer — A & B — LinkedIn — 90% match", plain)
        self.assertIn("<h2>Developer — A &amp; B — LinkedIn — 90% match</h2>", html)
        for body in (plain, html):
            self.assertIn("Analyst — Unknown company — Unknown website — 70% match", body)
            self.assertLess(body.index("Developer"), body.index("Analyst"))
