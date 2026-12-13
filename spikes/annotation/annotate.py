"""Tokenize a story against a tiny form lexicon.

This is the reference tokenizer for the Phase 0 spike. It also writes the
lexicon Hugo looks up, so the two implementations are compared on one input.
"""

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
STORY = ROOT / "fox-and-the-grapes.md"
LEXICON = ROOT / "hugo" / "data" / "lexicon.json"
MARKER = "%%PROBES%%"

AMBIGUOUS = {
    "can": ["can#modal", "can#noun"],
    "left": ["leave#1", "left#1"],
    "close": ["close#adj", "close#verb"],
    "like": ["like#verb", "like#prep"],
    "back": ["back#adv", "back#noun"],
    "good": ["good#adj", "good#noun"],
    "saw": ["see#past", "saw#noun"],
    "last": ["last#adj", "last#verb"],
}
CONTRACTIONS = {
    "can't": ["can#modal"],
    "it's": ["it#1"],
    "don't": ["do#1"],
}
PHRASES = {
    "at last": ["at_last#1"],
    "give up": ["give_up#1"],
}
NAMES = ["aesop"]
OMIT = {"graeps"}


def normalize(text):
    text = text.lower().replace("’", "'").replace("“", "").replace("”", "").replace('"', "")
    text = re.sub(r"[^a-z0-9'\-\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip().split(" ")


def lexicon_for(text):
    forms = dict(CONTRACTIONS)
    for token in normalize(text.replace(MARKER, " ")):
        if token in OMIT or token in forms or token in NAMES:
            continue
        if token.endswith("'s"):
            stem = token[:-2]
            if stem and stem not in OMIT:
                forms.setdefault(stem, AMBIGUOUS.get(stem, [f"{stem}#1"]))
            continue
        if token in AMBIGUOUS:
            forms[token] = AMBIGUOUS[token]
            continue
        if "-" in token:
            for part in token.split("-"):
                if part not in OMIT:
                    forms.setdefault(part, AMBIGUOUS.get(part, [f"{part}#1"]))
            continue
        forms[token] = [f"{token}#1"]
    return {"forms": forms, "phrases": PHRASES, "names": NAMES}


def classify(token, lexicon):
    forms = lexicon["forms"]
    if token in lexicon["names"]:
        return [(token, "name", token)]
    if token in forms:
        hit = forms[token]
        kind = "ambiguous" if len(hit) > 1 else "known"
        return [(token, kind, "|".join(hit))]
    if token.endswith("'s") and token[:-2] in forms:
        hit = forms[token[:-2]]
        kind = "ambiguous" if len(hit) > 1 else "known"
        return [(token[:-2], kind, "|".join(hit))]
    if "-" in token:
        rows = []
        for part in token.split("-"):
            rows.extend(classify(part, lexicon))
        return rows
    return [(token, "unknown", "")]


def tokenize(text, lexicon):
    words = normalize(text)
    rows = []
    index = 0
    while index < len(words):
        pair = f"{words[index]} {words[index + 1]}" if index + 1 < len(words) else ""
        if pair in lexicon["phrases"]:
            rows.append((pair, "phrase", "|".join(lexicon["phrases"][pair])))
            index += 2
            continue
        rows.extend(classify(words[index], lexicon))
        index += 1
    return rows


def sections(text):
    story, _, probes = text.partition(MARKER)
    return story.strip(), probes.strip()


def report(rows):
    counts = {}
    for _, kind, _ in rows:
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def write_lexicon():
    text = STORY.read_text(encoding="utf-8")
    payload = lexicon_for(text)
    LEXICON.parent.mkdir(parents=True, exist_ok=True)
    LEXICON.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def format_rows(rows):
    return "\n".join(f"{token}\t{kind}\t{senses}" for token, kind, senses in rows)


if __name__ == "__main__":
    lexicon = write_lexicon()
    story, probes = sections(STORY.read_text(encoding="utf-8"))
    story_rows = tokenize(story, lexicon)
    probe_rows = tokenize(probes, lexicon)
    print(format_rows(story_rows + probe_rows))
    print("---")
    print("story", report(story_rows), "tokens", len(story_rows))
    print("probes", report(probe_rows))
