"""Draft PT-BR ear spellings from CMUdict ARPAbet.

The legend in review.md is the approved working table. Download the dictionary
next to this file before running:

curl -fsSL -o cmudict.dict https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict
"""

from pathlib import Path

DICTIONARY = Path(__file__).with_name("cmudict.dict")
REVIEW = Path(__file__).with_name("review.md")

# Stressed spelling, then unstressed. Stress 1 and 2 use the first form.
VOWELS = {
    "IY": ("íi", "ii"),
    "IH": ("í", "i"),
    "EY": ("êi", "ei"),
    "EH": ("é", "e"),
    "AE": ("éé", "ee"),
    "AA": ("á", "a"),
    "AO": ("ó", "o"),
    "OW": ("ôu", "ou"),
    "UH": ("ú", "u"),
    "UW": ("úu", "uu"),
    "AH": ("â", "a"),
    "ER": ("êr", "er"),
    "AY": ("ái", "ai"),
    "AW": ("áu", "au"),
    "OY": ("ói", "oi"),
}
CONSONANTS = {
    "P": "p", "B": "b", "T": "t", "D": "d", "K": "k", "G": "g",
    "CH": "tch", "JH": "dj",
    "F": "f", "V": "v", "TH": "th", "DH": "dh",
    "S": "s", "Z": "z", "SH": "x", "ZH": "j",
    "HH": "h", "M": "m", "N": "n", "NG": "ng",
    "L": "l", "R": "r", "W": "u", "Y": "i",
}
STOPS = {"P", "T", "K", "B", "D", "G"}
ONSETS = {
    ("P", "R"), ("P", "L"), ("B", "R"), ("B", "L"), ("T", "R"), ("D", "R"),
    ("K", "R"), ("K", "L"), ("G", "R"), ("G", "L"), ("F", "R"), ("F", "L"),
    ("TH", "R"), ("SH", "R"),
    ("S", "P"), ("S", "T"), ("S", "K"), ("S", "L"), ("S", "W"), ("S", "M"), ("S", "N"),
    ("S", "P", "R"), ("S", "P", "L"), ("S", "T", "R"), ("S", "K", "R"), ("S", "K", "L"),
}

WORDS = [
    "house", "think", "this", "ship", "sheep", "bag", "bed", "bad", "asked", "water",
    "better", "city", "the", "going", "beat", "bit", "bait", "bet", "bat", "pot",
    "bought", "boat", "book", "boot", "but", "bird", "about", "my", "now", "boy",
    "day", "see", "sit", "church", "judge", "measure", "yes", "we", "red", "light",
    "sing", "thing", "vine", "fox", "grapes", "child", "mother", "father", "three", "tree",
    "dog", "cat", "jump", "reach", "sweet", "night", "play", "played", "dogs", "cats",
    "watches", "wanted", "stopped", "lived", "of", "to", "and", "can", "for", "you",
    "they", "was", "were", "have", "has", "read", "live", "close", "lead", "wound",
    "bow", "tear", "bass", "bank", "record", "desert", "party", "little", "getting", "bottle",
    "writer", "rider", "ask", "stop", "big", "cup", "back", "help", "banana", "computer",
]


def load_dictionary(path):
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith(";"):
            continue
        word, _, phones = line.partition(" ")
        if not phones or word.startswith(";;;"):
            continue
        base = word.partition("(")[0].lower()
        parsed = []
        for phone in phones.split():
            stress = int(phone[-1]) if phone[-1].isdigit() else None
            symbol = phone[:-1] if stress is not None else phone
            parsed.append((symbol, stress))
        entries.setdefault(base, []).append(parsed)
    return entries


def onset_split(consonants):
    for start in range(len(consonants)):
        suffix = tuple(symbol for symbol, _ in consonants[start:])
        if len(suffix) == 1 or suffix in ONSETS:
            return start
    return len(consonants)


def syllabify(phones):
    syllables = []
    index = 0
    while index < len(phones):
        onset = []
        while index < len(phones) and phones[index][0] not in VOWELS:
            onset.append(phones[index])
            index += 1
        if index >= len(phones):
            if not syllables:
                raise ValueError(f"No vowel in {phones}")
            syllables[-1]["coda"].extend(onset)
            break
        nucleus = phones[index]
        index += 1
        following = []
        cursor = index
        while cursor < len(phones) and phones[cursor][0] not in VOWELS:
            following.append(phones[cursor])
            cursor += 1
        if cursor >= len(phones):
            coda = following
            index = cursor
        else:
            split = onset_split(following)
            coda = following[:split]
            index += split
        syllables.append({"onset": onset, "nucleus": nucleus, "coda": coda})
    return syllables


def spell_phone(symbol, stress, coda_stop):
    if symbol in VOWELS:
        stressed, unstressed = VOWELS[symbol]
        return stressed if stress else unstressed
    if symbol == "FLAP":
        return "r"
    letter = CONSONANTS[symbol]
    if coda_stop and symbol in STOPS:
        return letter + "'"
    return letter


def spell(phones, flap=True):
    syllables = syllabify(phones)
    if flap:
        for position, syllable in enumerate(syllables):
            onset = syllable["onset"]
            nucleus_stress = syllable["nucleus"][1]
            if len(onset) != 1 or onset[0][0] not in {"T", "D"} or nucleus_stress != 0:
                continue
            if position == 0:
                continue
            previous = syllables[position - 1]["coda"]
            if previous and [phone[0] for phone in previous] != ["R"]:
                continue
            onset[0] = ("FLAP", None)
    parts = []
    for syllable in syllables:
        parts.extend(spell_phone(symbol, stress, False) for symbol, stress in syllable["onset"])
        symbol, stress = syllable["nucleus"]
        parts.append(spell_phone(symbol, stress, False))
        parts.extend(spell_phone(symbol, stress, True) for symbol, stress in syllable["coda"])
    return "".join(parts)


def main():
    dictionary = load_dictionary(DICTIONARY)
    missing = [word for word in WORDS if word not in dictionary]
    if missing:
        raise SystemExit(f"Missing from CMUdict: {missing}")
    if len(WORDS) != len(set(WORDS)):
        raise SystemExit("The review list has duplicate words.")

    checks = {
        "house": "háus",
        "ship": "xíp'",
        "sheep": "xíip'",
        "bag": "béég'",
        "this": "dhís",
        "think": "thíngk'",
        "water": "uórer",
        "asked": "éésk't'",
    }
    for word, expected in checks.items():
        actual = spell(dictionary[word][0])
        if actual != expected:
            raise SystemExit(f"{word}: {actual}, expected {expected}")

    lines = [
        "# Ear-spelling review",
        "",
        "Draft only. Listen to the word, then say whether the hint would stop a Brazilian from adding a vowel.",
        "",
        "## Legend",
        "",
        "| Sound | Hint | Example |",
        "| --- | --- | --- |",
        "| ship / sheep | `x` / doubled vowel | xíp' / xíip' |",
        "| think / this | `th` voiceless, `dh` voiced | thíngk' / dhís |",
        "| bag, bed, bad | `éé` / `é` / `éé` | béég' / béd' / bééd' |",
        "| final stop | apostrophe, no extra vowel | k' t' p' |",
        "| American flap (water) | `r` | uórer |",
        "| schwa | plain `a` | abáut |",
        "| stressed strut (cup) | `â` | kâp' |",
        "",
        "The accent sits on the stressed syllable. `h` is pronounced; it is not silent Portuguese `h`.",
        "`asked` is éésk't' because General American uses the vowel of `bad`, not `father`.",
        "",
        "## Words",
        "",
        "| Word | ARPAbet | Spoken hint | Without flap | Other readings |",
        "| --- | --- | --- | --- | --- |",
    ]
    for word in WORDS:
        readings = dictionary[word]
        arpabet = " ".join(symbol + (str(stress) if stress is not None else "") for symbol, stress in readings[0])
        spoken = spell(readings[0], flap=True)
        plain = spell(readings[0], flap=False)
        others = ", ".join(spell(reading) for reading in readings[1:])
        lines.append(f"| {word} | {arpabet} | {spoken} | {plain} | {others} |")
    REVIEW.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(WORDS)} hints to {REVIEW}")


if __name__ == "__main__":
    main()
