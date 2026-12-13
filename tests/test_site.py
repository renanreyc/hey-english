from pathlib import Path
import re
import unittest

PUBLIC = Path("public")
HANGUL = re.compile(r"[가-힣]")


class Site(unittest.TestCase):
    def test_placeholder_pages_exist(self):
        for path in (
            "index.html",
            "lessons/everyday/first-words/index.html",
            "lessons/sounds/index.html",
            "stories/fox-and-the-grapes/index.html",
            "vocabulary/index.html",
        ):
            page = PUBLIC / path
            self.assertTrue(page.is_file(), path)
            self.assertNotRegex(page.read_text(encoding="utf-8"), HANGUL)

    def test_home_links_the_first_lesson_and_the_story(self):
        home = (PUBLIC / "index.html").read_text(encoding="utf-8")
        self.assertIn("/lessons/everyday/first-words/", home)
        self.assertIn("/stories/fox-and-the-grapes/", home)
        self.assertIn("Hey English", home)
        self.assertIn("https://github.com/akitaonrails/frank-korean", home)
        self.assertNotIn("Frank English", home)
