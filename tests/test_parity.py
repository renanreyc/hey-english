"""The Hugo partial and the Python tokenizer must read the same prose the same way."""

from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.lint_content import CONTENT, english_units, page_names, pages
from scripts.reader_tokenizer import tokenize

PUBLIC = ROOT / "public"
READER = json.loads((ROOT / "data" / "reader.json").read_text(encoding="utf-8"))


class TargetLines(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines = []
        self._line = None
        self._button = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "p" and "target-line" in (attrs.get("class") or "").split():
            self._line = []
        elif tag == "button" and self._line is not None and attrs.get("data-sense"):
            self._button = [attrs["data-sense"], ""]
            self._line.append(self._button)

    def handle_data(self, data):
        if self._button is not None:
            self._button[1] += data

    def handle_endtag(self, tag):
        if tag == "button":
            self._button = None
        elif tag == "p" and self._line is not None:
            self.lines.append([(text, sense) for sense, text in self._line])
            self._line = None


class Parity(unittest.TestCase):
    def test_hugo_and_python_agree_on_every_english_line(self):
        checked = 0
        for path, _front, body in pages():
            slug = path.relative_to(CONTENT).with_suffix("")
            html = PUBLIC / slug / "index.html"
            self.assertTrue(html.is_file(), f"Build the site first: {html}")
            parser = TargetLines()
            parser.feed(html.read_text(encoding="utf-8"))
            names = page_names(body)
            expected = []
            for _kind, english, _translation in english_units(body):
                rows = tokenize(english, READER, names=names)
                expected.append([(row["surface"], row["sense"]) for row in rows if row["kind"] == "known"])
            self.assertEqual(parser.lines, expected, str(slug))
            checked += len(expected)
        self.assertGreater(checked, 10)


if __name__ == "__main__":
    unittest.main()
