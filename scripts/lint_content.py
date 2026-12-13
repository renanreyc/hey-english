"""Check the lessons and stories against the lexicon before the site builds.

Run it from the repository root: python3 scripts/lint_content.py
It never writes files. A non-zero exit means a problem the author should fix.
"""

import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_lexicon import READER, build, load  # noqa: E402
from scripts.reader_tokenizer import tokenize  # noqa: E402

CONTENT = ROOT / "content"
LEVELS = ["A1", "A2", "B1", "B2"]
BAND_LEVEL = {
    "first-stories": "A1",
    "growing-readers": "A2",
    "longer-tales": "B1",
    "reading-classics": "B2",
}
# A story may leave its band for at most this share of its words. Tunable.
BAND_THRESHOLD = 0.95

SCENE = r"\{\{<\s*scene\s+(?P<scene_args>.*?)>\}\}(?P<scene_body>.*?)\{\{<\s*/scene\s*>\}\}"
EXAMPLE = r"\{\{<\s*example\s+(?P<example_args>.*?)>\}\}"
RECALL = r"\{\{<\s*recall\s+(?P<recall_args>.*?)>\}\}"
UNITS = re.compile("|".join((SCENE, EXAMPLE, RECALL)), re.S)
ARGUMENT = re.compile(r'"((?:[^"\\]|\\.)*)"')
NAMES = re.compile(r"\{\{<\s*names\s+(.*?)>\}\}")


def split_front_matter(text):
    if not text.startswith("---\n"):
        return {}, text
    head, _, body = text[4:].partition("\n---\n")
    fields = {}
    for line in head.splitlines():
        key, _, value = line.partition(":")
        if value:
            fields[key.strip()] = value.strip().strip("'\"")
    return fields, body


def arguments(raw):
    return [value.replace('\\"', '"') for value in ARGUMENT.findall(raw)]


def english_units(body):
    """Yield (kind, english text, translation lines) in the order Hugo renders them."""
    for match in UNITS.finditer(body):
        if match.group("scene_body") is not None:
            english, _, portuguese = match.group("scene_body").strip().partition("\n---\n")
            lines = [line.strip() for line in english.splitlines() if line.strip()]
            translation = [line.strip() for line in portuguese.splitlines() if line.strip()]
            for line in lines:
                yield "scene", line, translation
        elif match.group("example_args") is not None:
            yield "example", arguments(match.group("example_args"))[0], []
        else:
            parts = arguments(match.group("recall_args"))
            yield "recall", parts[1] if len(parts) > 1 else "", []


def page_names(body):
    names = []
    for match in NAMES.finditer(body):
        names.extend(arguments(match.group(1)))
    return names


def pages():
    for path in sorted(CONTENT.rglob("*.md")):
        if path.name.startswith("_"):
            continue
        yield path, *split_front_matter(path.read_text(encoding="utf-8"))


def lint():
    problems = []
    lexicon = load()
    reader = json.loads(READER.read_text(encoding="utf-8"))
    expected = json.loads(build(lexicon)[READER])
    if reader != expected:
        problems.append("data/reader.json is stale. Run scripts/build_lexicon.py.")

    for path, front, body in pages():
        label = path.relative_to(ROOT)
        names = page_names(body)
        story = front.get("band") is not None or "/stories/" in path.as_posix()
        in_band = 0
        total = 0
        for kind, english, translation in english_units(body):
            if not english.strip():
                problems.append(f"{label}: an empty {kind}")
                continue
            try:
                rows = tokenize(english, reader, names=names)
            except ValueError as error:
                problems.append(f"{label}: {error}")
                continue
            for row in rows:
                if row["kind"] != "known":
                    continue
                total += 1
                level = reader["senses"][row["sense"]]["cefr"]
                limit = BAND_LEVEL.get(front.get("band", ""), "B2")
                if LEVELS.index(level) <= LEVELS.index(limit):
                    in_band += 1
        scene_pattern = re.compile(SCENE, re.S)
        for scene in scene_pattern.finditer(body):
            english, _, portuguese = scene.group("scene_body").strip().partition("\n---\n")
            english_lines = [line for line in english.splitlines() if line.strip()]
            portuguese_lines = [line for line in portuguese.splitlines() if line.strip()]
            if len(english_lines) != len(portuguese_lines):
                problems.append(
                    f"{label}: a scene has {len(english_lines)} English lines "
                    f"and {len(portuguese_lines)} Portuguese lines"
                )
        if story:
            band = front.get("band")
            if band not in BAND_LEVEL:
                problems.append(f"{label}: unknown band {band!r}")
            if front.get("cefr") not in LEVELS:
                problems.append(f"{label}: cefr must be one of {', '.join(LEVELS)}")
            elif band in BAND_LEVEL and front["cefr"] != BAND_LEVEL[band]:
                problems.append(f"{label}: cefr {front['cefr']} does not match band {band}")
            if "{{< story-context" not in body:
                problems.append(f"{label}: a story needs a story-context note")
            if total and in_band / total < BAND_THRESHOLD:
                problems.append(
                    f"{label}: only {in_band / total:.0%} of the words are inside the band"
                )
    return problems


def main():
    problems = lint()
    for problem in problems:
        print(problem)
    if problems:
        raise SystemExit(1)
    print("Content is clean.")


if __name__ == "__main__":
    main()
