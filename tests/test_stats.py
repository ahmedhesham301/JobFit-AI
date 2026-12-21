import unittest

from stats import Stats


class DescriptionStatsTests(unittest.TestCase):
    def test_separates_cached_scraped_and_missing_descriptions(self):
        stats = Stats()
        stats.record_description_counts(
            missing_before_db=6, missing_after_db=4, missing_after_scrape=1
        )

        self.assertEqual(stats.jobs_no_description, 6)
        self.assertEqual(stats.descriptions_from_db, 2)
        self.assertEqual(stats.descriptions_scraped, 3)
        self.assertEqual(stats.jobs_dropped_no_description, 1)
        self.assertRegex(stats.format_summary(), r"Descriptions scraped:\s+3\b")

    def test_fully_cached_jobs_need_no_scraping(self):
        stats = Stats()
        stats.record_description_counts(2, 0, 0)

        self.assertEqual(stats.descriptions_from_db, 2)
        self.assertEqual(stats.descriptions_scraped, 0)
        self.assertEqual(stats.jobs_dropped_no_description, 0)
