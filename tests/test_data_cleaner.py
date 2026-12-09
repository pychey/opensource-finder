"""Tests for backend/data_pipeline/data_cleaner.py.

Run from the project root:  python -m unittest discover tests
"""

import unittest

from backend.data_pipeline.data_cleaner import clean_markdown


class CleanMarkdownTest(unittest.TestCase):
    def test_tag_in_inline_code_does_not_hide_later_text(self):
        # Regression: an unclosed `<script>` used to delete the rest of the README
        readme = "Compare `<script>` and `<script async>`.\n\n## Next\nThis text must survive."
        cleaned = clean_markdown(readme)
        self.assertIn("This text must survive.", cleaned)
        self.assertIn("`<script>`", cleaned)

    def test_style_and_template_mentions_do_not_hide_later_text(self):
        for tag in ("style", "template", "SCRIPT"):
            with self.subTest(tag=tag):
                cleaned = clean_markdown(f"Use `<{tag}>` here.\n\nLater paragraph.")
                self.assertIn("Later paragraph.", cleaned)

    def test_fenced_code_is_kept_as_literal_text(self):
        readme = "Setup:\n\n```html\n<meta charset=\"utf-8\">\n<style>\n```\n\nDone."
        cleaned = clean_markdown(readme)
        self.assertIn('<meta charset="utf-8">', cleaned)
        self.assertIn("Done.", cleaned)

    def test_unclosed_raw_tag_outside_code_does_not_hide_later_text(self):
        cleaned = clean_markdown("Intro <template> text\n\nStill here.")
        self.assertIn("Still here.", cleaned)
        self.assertNotIn("<template>", cleaned)

    def test_real_html_is_still_removed(self):
        readme = '<p align="center"><b>Fast</b> framework</p>\n<script>track()</script>\nAfter.'
        cleaned = clean_markdown(readme)
        self.assertIn("Fast", cleaned)
        self.assertIn("After.", cleaned)
        self.assertNotIn("<p", cleaned)
        self.assertNotIn("track()", cleaned)

    def test_badges_urls_and_comments_are_removed(self):
        readme = (
            "<!-- toc -->\n[![CI](https://img.shields.io/ci.svg)](https://ci.example.com)\n"
            "See [the docs](https://docs.example.com) or https://example.com now."
        )
        cleaned = clean_markdown(readme)
        self.assertEqual(cleaned, "See the docs or now.")

    def test_empty_input(self):
        self.assertEqual(clean_markdown(None), "")
        self.assertEqual(clean_markdown(""), "")


if __name__ == "__main__":
    unittest.main()
