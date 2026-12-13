import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_lexicon import BROWSER, EXAMPLES, READER, build, load, validate
from scripts.reader_tokenizer import tokenize

READER_DATA = json.loads(READER.read_text(encoding="utf-8"))


class Tokenizer(unittest.TestCase):
    def test_generated_files_match_the_lexicon(self):
        for path, text in build(load()).items():
            self.assertEqual(
                path.read_text(encoding="utf-8"), text,
                f"{path.relative_to(ROOT)} is stale. Run scripts/build_lexicon.py.",
            )
        self.assertTrue(BROWSER.is_file() and EXAMPLES.is_file())

    def test_lexicon_covers_the_slice(self):
        sentences, senses, forms, phrases = validate(load())
        self.assertIn("fox#1", senses)
        self.assertEqual(forms["cannot"], ["can#modal"])
        self.assertCountEqual(forms["can"], ["can#modal", "can#noun"])
        self.assertIn("good morning", phrases)
        self.assertGreaterEqual(len(sentences), 20)

    def test_plain_sentence_picks_the_only_sense(self):
        rows = tokenize("The fox sees some grapes.", READER_DATA)
        self.assertEqual([row["sense"] for row in rows], ["the#1", "fox#1", "see#1", "some#1", "grape#1"])
        self.assertEqual(rows[0]["surface"], "The")
        self.assertEqual(rows[-1]["suffix"], ".")

    def test_phrase_wins_over_its_words(self):
        rows = tokenize("He tries again and again.", READER_DATA)
        self.assertEqual([row["sense"] for row in rows], ["he#1", "try#1", "again_and_again#1"])
        self.assertEqual(rows[-1]["surface"], "again and again")
        self.assertEqual(rows[-1]["suffix"], ".")

    def test_capital_and_contraction_like_possessive(self):
        rows = tokenize("The fox's grapes.", READER_DATA)
        self.assertEqual(rows[1]["sense"], "fox#1")
        self.assertEqual(rows[1]["surface"], "fox's")

    def test_explicit_sense_is_required_when_ambiguous(self):
        with self.assertRaises(ValueError):
            tokenize("I can help.", READER_DATA)
        rows = tokenize("I can{can#modal} help.", READER_DATA)
        self.assertEqual(rows[1]["sense"], "can#modal")

    def test_a_sense_the_word_cannot_take_fails(self):
        with self.assertRaises(ValueError):
            tokenize("The fox{can#noun} jumps.", READER_DATA)

    def test_unknown_word_fails(self):
        with self.assertRaises(ValueError):
            tokenize("The fox sees a zebra.", READER_DATA)

    def test_hyphen_splits_known_parts(self):
        rows = tokenize("The fox-grape is high.", READER_DATA, strict=True)
        self.assertEqual([row["sense"] for row in rows], ["the#1", "fox#1", "grape#1", "be#1", "high#1"])

    def test_names_are_not_looked_up(self):
        rows = tokenize("Aesop sees the fox.", READER_DATA, names=["Aesop"])
        self.assertEqual(rows[0]["kind"], "name")
        self.assertEqual(rows[1]["sense"], "see#1")


if __name__ == "__main__":
    unittest.main()
