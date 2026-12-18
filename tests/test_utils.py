import unittest

import vars
from utils import clean_description


class CleanDescriptionTests(unittest.TestCase):
    def test_escaped_plus_still_triggers_experience_blocker(self):
        description = clean_description(r"5\+ years of experience")
        self.assertRegex(description, vars.blocked_descriptions_regex)

    def test_escaped_slash_still_matches_ci_cd_keyword(self):
        description = clean_description(r"<p>CI\/CD</p>")
        self.assertRegex(description, vars.positive_keywords_regex)

    def test_preserves_source_credits(self):
        text = "Open role. Originally posted on Himalayas"
        self.assertEqual(clean_description(text), text.lower())

    def test_spaces_before_punctuation(self):
        description = "<b>Cloud</b> , Linux ; Python : version 3.14 . Ready ? Yes !"
        self.assertEqual(
            clean_description(description), "cloud, linux; python: version 3.14. ready? yes!"
        )

    def test_joined_sentences_and_technical_terms(self):
        description = "Apply?Click here!Read more.Encouraging Node.js, .NET and CI/CD."
        self.assertEqual(
            clean_description(description),
            "apply? click here! read more. encouraging node.js, .net and ci/cd.",
        )

    def test_sentence_breaks_after_short_words_and_acronyms(self):
        for text, expected in (
            ("in.We", "in. we"),
            ("ATT&CK.Conduct", "att&ck. conduct"),
            ("UAE.Together", "uae. together"),
        ):
            with self.subTest(text=text):
                self.assertEqual(clean_description(text), expected)

    def test_preserves_abbreviations_and_product_names(self):
        text = "B.Sc. STAAD.Pro Harmoni.AI"
        self.assertEqual(clean_description(text), text.lower())

    def test_preserves_punctuation_in_links_and_email_addresses(self):
        text = "Visit https://example.com/Jobs?Category=IT or email Jane.Smith@example.com."
        self.assertEqual(clean_description(text), text.lower())

    def test_preserves_repeated_paragraphs(self):
        block = (
            "Resolve complex routing, switching, MPLS and VPN incidents. "
            "Analyze BGP, OSPF/IS-IS, QoS and service-forwarding behavior."
        )
        text = f"<p>{block}</p><p>{block}</p>"
        self.assertEqual(clean_description(text), f"{block} {block}".lower())


class ExperienceBlockerTests(unittest.TestCase):
    def test_for_does_not_exempt_experience_requirements(self):
        for text in (
            "What we are looking for 15+ years of overall software engineering experience",
            "Looking for experience: 5 years",
            "Looking for 5+ years in DevOps",
        ):
            with self.subTest(text=text):
                self.assertRegex(clean_description(text), vars.blocked_descriptions_regex)

    def test_standalone_or_still_allows_alternatives(self):
        for text in (
            "3 or 5 years of experience",
            "A degree or experience: 5 years",
            "A degree or 5+ years in DevOps",
        ):
            with self.subTest(text=text):
                self.assertNotRegex(clean_description(text), vars.blocked_descriptions_regex)
