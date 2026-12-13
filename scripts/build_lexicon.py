"""Turn data/lexicon.json into the files Hugo and the browser read."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "lexicon.json"
READER = ROOT / "data" / "reader.json"
BROWSER = ROOT / "static" / "lexicon.json"
EXAMPLES = ROOT / "static" / "word-examples.json"

REQUIRED = ("pos", "cefr", "ipa")
LEVELS = {"A1", "A2", "B1", "B2"}


def load():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def validate(lexicon):
    sentences = lexicon["sentences"]
    senses = {}
    forms = {}
    for lemma, entry in lexicon["words"].items():
        for field in REQUIRED:
            if field not in entry:
                raise SystemExit(f"{lemma} is missing {field}")
        if entry["cefr"] not in LEVELS:
            raise SystemExit(f"{lemma} has an unknown level {entry['cefr']}")
        if not entry.get("senses"):
            raise SystemExit(f"{lemma} has no senses")
        for sense in entry["senses"]:
            if sense["id"] in senses:
                raise SystemExit(f"Duplicate sense {sense['id']}")
            if not sense["id"].startswith(lemma + "#"):
                raise SystemExit(f"{sense['id']} does not belong to {lemma}")
            if len(sense.get("examples", [])) < 2:
                raise SystemExit(f"{sense['id']} needs two examples")
            for example in sense["examples"]:
                if example not in sentences:
                    raise SystemExit(f"{sense['id']} uses an unknown example {example}")
            senses[sense["id"]] = {
                "lemma": lemma,
                "pt": sense["pt"],
                "en": sense["en"],
                "ipa": entry["ipa"],
                "pos": entry["pos"],
                "cefr": entry["cefr"],
            }
            for form in sense.get("forms", [lemma]):
                forms.setdefault(form, [])
                if sense["id"] not in forms[form]:
                    forms[form].append(sense["id"])
    phrases = {}
    for say, phrase in lexicon.get("phrases", {}).items():
        if phrase["id"] in senses:
            raise SystemExit(f"Duplicate sense {phrase['id']}")
        if len(phrase.get("examples", [])) < 2:
            raise SystemExit(f"{phrase['id']} needs two examples")
        for example in phrase["examples"]:
            if example not in sentences:
                raise SystemExit(f"{phrase['id']} uses an unknown example {example}")
        senses[phrase["id"]] = {
            "lemma": phrase["lemma"],
            "pt": phrase["pt"],
            "en": phrase["en"],
            "ipa": phrase["ipa"],
            "pos": "phrase",
            "cefr": phrase["cefr"],
        }
        phrases[say] = [phrase["id"]]
    return sentences, senses, forms, phrases


def examples_for(sense_id, example_ids, sentences, lemma):
    rows = []
    for example_id in example_ids:
        english, portuguese = sentences[example_id]
        rows.append([english, portuguese, lemma])
    return rows


def build(lexicon):
    """Return the text of every generated file, keyed by path."""
    sentences, senses, forms, phrases = validate(lexicon)
    catalog = {"words": {}}
    for lemma, entry in lexicon["words"].items():
        for sense in entry["senses"]:
            catalog["words"][sense["id"]] = examples_for(
                sense["id"], sense["examples"], sentences, lemma
            )
    for say, phrase in lexicon.get("phrases", {}).items():
        catalog["words"][phrase["id"]] = examples_for(
            phrase["id"], phrase["examples"], sentences, phrase["lemma"]
        )
    return {
        READER: json.dumps(
            {"forms": forms, "phrases": phrases, "senses": senses},
            ensure_ascii=False, indent=2, sort_keys=True,
        ) + "\n",
        BROWSER: json.dumps(senses, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        EXAMPLES: json.dumps(catalog, ensure_ascii=False, indent=2) + "\n",
    }


def main():
    outputs = build(load())
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
    reader = json.loads(outputs[READER])
    print(f"Wrote {len(reader['senses'])} senses and {len(reader['forms'])} forms")


if __name__ == "__main__":
    main()
