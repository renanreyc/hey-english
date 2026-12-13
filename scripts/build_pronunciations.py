"""Write static/phonemes.mjs from the built site and CMUdict.

Isolated words use the first CMUdict reading. Phrases prefer the weak forms
below, then the same dictionary. Out-of-vocabulary words fail the build.
"""

from html.parser import HTMLParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "spikes" / "pronunciation"))
from ear_spelling import load_dictionary

DICTIONARY = ROOT / "spikes" / "pronunciation" / "cmudict.dict"
SITE = ROOT / "public"
OUTPUT = ROOT / "static" / "phonemes.mjs"

WEAK = {
    "a": ["AH0"],
    "an": ["AH0", "N"],
    "the": ["DH", "AH0"],
    "to": ["T", "AH0"],
    "of": ["AH0", "V"],
    "and": ["AH0", "N"],
    "can": ["K", "AH0", "N"],
    "he": ["HH", "IY0"],
    "him": ["HH", "IH0", "M"],
    "her": ["HH", "ER0"],
    "them": ["DH", "AH0", "M"],
    "are": ["ER0"],
    "for": ["F", "ER0"],
    "you": ["Y", "AH0"],
    "your": ["Y", "ER0"],
    "was": ["W", "AH0", "Z"],
    "as": ["AH0", "Z"],
}


class SpokenText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = set()
        self.phrases = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for name in ("data-say", "data-story-pronunciation", "data-phrase-pronunciation", "data-passage"):
            if value := attrs.get(name):
                self.add(value)


def normalize(value):
    words = []
    for part in value.replace("\n", " ").split():
        cleaned = part.strip(".,!?;:").lower()
        if cleaned:
            words.append(cleaned)
    return " ".join(words)


def add_text(bucket, value):
    text = normalize(value)
    if text:
        bucket.add(text)


SpokenText.add = lambda self, value: add_text(self.phrases if " " in normalize(value) else self.words, value)


def phones_for(word, dictionary):
    key = word.lower().strip(".,!?;:")
    if key not in dictionary:
        return None
    reading = dictionary[key][0]
    return [symbol + ("" if stress is None else str(stress)) for symbol, stress in reading]


def phrase_phones(text, dictionary):
    groups = []
    missing = []
    for word in text.split():
        key = word.lower().strip(".,!?;:")
        if not key:
            continue
        if key in WEAK:
            groups.append(WEAK[key])
            continue
        reading = phones_for(key, dictionary)
        if reading is None:
            missing.append(key)
        else:
            groups.append(reading)
    return groups, missing


def javascript(name, table):
    lines = [f"export const {name} = {{"]
    for key in sorted(table):
        encoded = json.dumps(table[key], ensure_ascii=False)
        lines.append(f"  {json.dumps(key, ensure_ascii=False)}: {encoded},")
    lines.append("};")
    return "\n".join(lines)


def main():
    if not DICTIONARY.is_file():
        raise SystemExit(f"Missing {DICTIONARY}")
    dictionary = load_dictionary(DICTIONARY)
    spoken = SpokenText()
    for page in SITE.rglob("index.html"):
        spoken.feed(page.read_text(encoding="utf-8"))
    examples = json.loads((ROOT / "static" / "word-examples.json").read_text(encoding="utf-8"))
    for rows in examples["words"].values():
        for english, _portuguese, _target in rows:
            spoken.add(english)

    words = {}
    phrases = {}
    missing = []
    for word in sorted(spoken.words):
        reading = phones_for(word, dictionary)
        if reading is None:
            missing.append(word)
        else:
            words[word] = reading
    for phrase in sorted(spoken.phrases):
        phones, gaps = phrase_phones(phrase, dictionary)
        missing.extend(gaps)
        if phones:
            phrases[phrase] = phones
    if missing:
        raise SystemExit("Out of vocabulary: " + ", ".join(sorted(set(missing))))
    OUTPUT.write_text(javascript("words", words) + "\n\n" + javascript("phrases", phrases) + "\n", encoding="utf-8")
    print(f"Wrote {len(words)} words and {len(phrases)} phrases")


if __name__ == "__main__":
    main()
