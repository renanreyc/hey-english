"""Resolve English prose against data/reader.json.

The Hugo partial layouts/_partials/tokenize.html follows the same rules.
A token with one sense is silent. Several senses, or no sense, fail a strict
build unless the author marks the sense: can{can#modal} or [[good morning|good_morning#1]].
"""

import re

PUNCT = ".,!?;:\"“”‘’()…"


def split_affixes(raw):
    prefix = []
    suffix = []
    core = raw
    while core and core[0] in PUNCT:
        prefix.append(core[0])
        core = core[1:]
    while core and core[-1] in PUNCT:
        suffix.append(core[-1])
        core = core[:-1]
    return "".join(prefix), core, "".join(reversed(suffix))


def _candidates(core, reader):
    forms = reader["forms"]
    key = core.lower()
    if key in forms:
        return key, forms[key]
    if key.endswith("'s") and key[:-2] in forms:
        return key[:-2], forms[key[:-2]]
    return key, None


def _emit(prefix, surface, suffix, sense, reader, focus):
    info = reader["senses"][sense]
    return {
        "prefix": prefix,
        "surface": surface,
        "suffix": suffix,
        "say": surface,
        "sense": sense,
        "lemma": info["lemma"],
        "gloss": info["pt"],
        "ipa": info["ipa"],
        "focus": focus,
        "kind": "known",
    }


def tokenize(text, reader, names=(), focus=False, strict=True):
    names = {name.lower() for name in names}
    marks = {}

    def stash(match):
        say, _, sense = match.group(1).partition("|")
        key = f"phrase{len(marks)}"
        marks[key] = (say.strip(), sense.strip())
        return f" {key} "

    prepared = re.sub(r"\[\[([^]]+)\]\]", stash, text)
    parts = prepared.split()
    rows = []
    index = 0
    while index < len(parts):
        raw = parts[index]
        if raw in marks:
            say, sense = marks[raw]
            if sense not in reader["senses"]:
                raise ValueError(f"Unknown phrase sense {sense}")
            rows.append(_emit("", say, "", sense, reader, focus))
            index += 1
            continue

        matched = None
        for length in (4, 3, 2):
            if index + length > len(parts):
                continue
            cores = []
            affixes = []
            usable = True
            for offset in range(length):
                prefix, core, suffix = split_affixes(parts[index + offset])
                if "{" in core or core.lower() in marks:
                    usable = False
                    break
                affixes.append((prefix, core, suffix))
                cores.append(core.lower())
            key = " ".join(cores)
            if usable and key in reader["phrases"]:
                matched = (affixes, reader["phrases"][key])
                break
        if matched:
            affixes, senses = matched
            if len(senses) != 1:
                if strict:
                    raise ValueError(f"Ambiguous phrase {' '.join(cores)!r}")
                rows.append({"surface": key, "kind": "ambiguous", "sense": "|".join(senses)})
            else:
                prefix = affixes[0][0]
                suffix = affixes[-1][2]
                surface = " ".join(core for _, core, _ in affixes)
                rows.append(_emit(prefix, surface, suffix, senses[0], reader, focus))
            index += len(affixes)
            continue

        prefix, core, suffix = split_affixes(raw)
        forced = re.fullmatch(r"([A-Za-z][A-Za-z']*)\{([a-z0-9_#]+)\}", core)
        if forced:
            core, chosen = forced.group(1), forced.group(2)
        else:
            chosen = ""
        key = core.lower()
        if key in names:
            rows.append({
                "prefix": prefix, "surface": core, "suffix": suffix, "say": core,
                "kind": "name", "sense": "", "lemma": key, "gloss": "", "ipa": "", "focus": False,
            })
            index += 1
            continue

        lookup, senses = _candidates(core, reader)
        if senses is None and "-" in key:
            pieces = key.split("-")
            if all(piece in reader["forms"] and len(reader["forms"][piece]) == 1 for piece in pieces):
                for piece_index, piece in enumerate(pieces):
                    piece_prefix = prefix if piece_index == 0 else ""
                    piece_suffix = suffix if piece_index == len(pieces) - 1 else ""
                    joiner = "" if piece_index == len(pieces) - 1 else "-"
                    rows.append(_emit(piece_prefix, piece, joiner or piece_suffix, reader["forms"][piece][0], reader, focus))
                index += 1
                continue
        if senses is None:
            if strict:
                raise ValueError(f"Unknown word {core!r}")
            rows.append({"surface": core, "kind": "unknown", "sense": ""})
        elif chosen:
            if chosen not in senses:
                raise ValueError(f"{core!r} cannot take the sense {chosen}")
            rows.append(_emit(prefix, core, suffix, chosen, reader, focus))
        elif len(senses) > 1:
            if strict:
                raise ValueError(f"Ambiguous word {core!r}: mark it as {core}{{sense}}")
            rows.append({"surface": core, "kind": "ambiguous", "sense": "|".join(senses)})
        else:
            rows.append(_emit(prefix, core, suffix, senses[0], reader, focus))
        index += 1
    return rows
