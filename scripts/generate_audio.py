"""Generate LJ Speech clips for the words, examples, and passages in the built site.

The voice is Piper en_US-ljspeech-medium at speed 0.80. Its training
recordings are public domain. Do not point this script at a Lessac model.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess

import numpy as np
import sherpa_onnx

SPEAKING_SPEED = 0.80
MODEL_FILE = "en_US-ljspeech-medium.onnx"


def clip_key(text):
    return " ".join(text.split()).rstrip(".,!?;:")


class ExerciseAudio(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = set()
        self.examples = set()
        self.passages = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "button" and (phrase := clip_key(attrs.get("data-say", ""))):
            if attrs.get("data-audio-library") == "examples":
                self.examples.add(phrase)
            else:
                self.words.add(phrase)
        if tag == "audio" and (script := attrs.get("data-passage")):
            name = Path(attrs["src"]).name
            if name != f"{sha256(script.encode()).hexdigest()[:20]}.mp3":
                raise ValueError(f"Invalid source fingerprint for {name}")
            self.passages[name] = script


def make_engine(voice):
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                model=str(voice / MODEL_FILE),
                tokens=str(voice / "tokens.txt"),
                data_dir=str(voice / "espeak-ng-data"),
            ),
            num_threads=1,
        )
    )
    if not config.validate():
        raise RuntimeError(f"Could not load {voice}")
    return sherpa_onnx.OfflineTts(config)


def init_worker(voice):
    global engine
    engine = make_engine(voice)


def synthesize(spoken):
    utterance = spoken.rstrip(".")
    prompts = (spoken,) if " " in spoken else (f"{utterance}.", spoken, f"{utterance}, {utterance}.")
    for prompt in prompts:
        audio = engine.generate(prompt, sid=0, speed=SPEAKING_SPEED)
        samples = np.asarray(audio.samples, dtype=np.float32)
        peak = float(np.max(np.abs(samples), initial=0.0))
        if peak >= 0.05 and len(samples) >= audio.sample_rate * 0.12:
            samples *= min(4.0, 0.84 / peak)
            return samples, audio.sample_rate
    raise ValueError(f"No clear audio for {spoken!r}")


def make_mp3(samples, sample_rate):
    samples = np.pad(samples, (round(sample_rate * 0.075), round(sample_rate * 0.27)))
    return subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sample_rate),
            "-ac", "1", "-i", "pipe:0", "-acodec", "libmp3lame", "-b:a", "40k",
            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1",
        ],
        input=samples.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=True,
    ).stdout


def encode(item):
    word, _spoken = item
    return word, make_mp3(*synthesize(word))


def encode_passage(item):
    name, script = item
    rendered = [synthesize(paragraph) for paragraph in script.splitlines()]
    sample_rate = rendered[0][1]
    pause = np.zeros(round(sample_rate * 0.35), dtype=np.float32)
    samples = [chunk for audio, _rate in rendered for chunk in (audio, pause)]
    return name, make_mp3(np.concatenate(samples[:-1]), sample_rate)


def scan_exercises(site):
    exercises = ExerciseAudio()
    for page in site.rglob("index.html"):
        exercises.feed(page.read_text(encoding="utf-8"))
    return exercises


def example_terms(root, exercises):
    catalog = json.loads((root / "static" / "word-examples.json").read_text(encoding="utf-8"))
    phrases = set(exercises.examples)
    for rows in catalog["words"].values():
        phrases.update(english for english, _portuguese, _target in rows)
    return sorted({(clip_key(phrase), "") for phrase in phrases if clip_key(phrase)})


def write_word_packs(terms, output, pool):
    packs = [bytearray() for _ in range(64)]
    index = {}
    for count, (word, data) in enumerate(pool.map(encode, terms, chunksize=4), 1):
        bucket = sha256(word.encode()).digest()[0] % len(packs)
        pack = packs[bucket]
        index[word] = [bucket, len(pack), len(data)]
        pack.extend(data)
        if count % 25 == 0:
            print(f"Synthesized {count}/{len(terms)}", flush=True)
    output.mkdir(parents=True, exist_ok=True)
    names = []
    for number, pack in enumerate(packs):
        name = f"{number:02x}-{sha256(pack).hexdigest()[:12]}.bin"
        (output / name).write_bytes(pack)
        names.append(name)
    (output / "index.json").write_text(
        json.dumps({"packs": names, "clips": index}, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    for old_pack in output.glob("[0-9a-f][0-9a-f]*.bin"):
        if old_pack.name not in names:
            old_pack.unlink()
    print(f"Wrote {len(index)} clips across {len(packs)} packs in {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("voice", type=Path)
    parser.add_argument("--site", type=Path, default=Path("public"))
    parser.add_argument("--output", type=Path, default=Path("static/audio"))
    parser.add_argument("--workers", type=int, default=2)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--passages-only", action="store_true")
    mode.add_argument("--examples-only", action="store_true")
    args = parser.parse_args()
    if "lessac" in args.voice.name.lower():
        raise SystemExit("Lessac audio is not published. Use the LJ Speech model.")
    exercises = scan_exercises(args.site)
    with ProcessPoolExecutor(args.workers, initializer=init_worker, initargs=(args.voice.resolve(),)) as pool:
        if args.examples_only:
            write_word_packs(example_terms(Path("."), exercises), args.output / "examples", pool)
            return
        if not args.passages_only:
            write_word_packs([(word, word) for word in sorted(exercises.words)], args.output, pool)
            write_word_packs(example_terms(Path("."), exercises), args.output / "examples", pool)
        directory = args.output / "passages"
        directory.mkdir(parents=True, exist_ok=True)
        if not exercises.passages:
            raise SystemExit("No story passages were found. Build the site first.")
        for name, encoded in pool.map(encode_passage, sorted(exercises.passages.items())):
            (directory / name).write_bytes(encoded)
        print(f"Wrote {len(exercises.passages)} story passages")


if __name__ == "__main__":
    main()
