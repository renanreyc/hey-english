from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest

PUBLIC = Path("public")
HANGUL = re.compile(r"[가-힣]")


def clip_key(text):
    return " ".join(text.split()).rstrip(".,!?;:")


class Spoken(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = set()
        self.examples = set()
        self.passages = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and (phrase := clip_key(attrs.get("data-say", ""))):
            if attrs.get("data-audio-library") == "examples":
                self.examples.add(phrase)
            else:
                self.words.add(phrase)
        if tag == "audio" and attrs.get("data-passage"):
            self.passages.append(attrs["src"])


class Site(unittest.TestCase):
    def test_placeholder_pages_exist(self):
        for path in (
            "index.html",
            "lessons/sounds/letters/index.html",
            "lessons/sounds/th/index.html",
            "lessons/everyday/first-words/index.html",
            "lessons/everyday/greetings/index.html",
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

    def test_story_words_carry_senses_and_audio(self):
        story = (PUBLIC / "stories/fox-and-the-grapes/index.html").read_text(encoding="utf-8")
        self.assertTrue('data-sense="fox#1"' in story or "data-sense=fox#1" in story)
        self.assertTrue(
            'data-sense="again_and_again#1"' in story or "data-sense=again_and_again#1" in story
        )
        self.assertIn("https://www.gutenberg.org/ebooks/21", story)
        word_index = PUBLIC / "audio/index.json"
        self.assertTrue(word_index.is_file(), "The committed speech packs are missing")
        spoken = Spoken()
        for page in PUBLIC.rglob("index.html"):
            spoken.feed(page.read_text(encoding="utf-8"))
        words = json.loads(word_index.read_text(encoding="utf-8"))["clips"]
        examples = json.loads((PUBLIC / "audio/examples/index.json").read_text(encoding="utf-8"))["clips"]
        self.assertTrue(spoken.words)
        self.assertEqual(spoken.words - words.keys(), set())
        self.assertEqual(spoken.examples - examples.keys(), set())
        for src in spoken.passages:
            name = Path(src).name
            self.assertTrue((PUBLIC / "audio" / "passages" / name).is_file(), name)
