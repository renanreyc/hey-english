"""Generate the same words and sentences with the Phase 0 candidate voices.

Models are downloaded separately into spikes/tts/models and are not committed.
Lessac samples are a quality reference only: that voice was trained on data
licensed for non-commercial research, so those clips must not be published.
"""

import subprocess
from pathlib import Path

import numpy as np
import sherpa_onnx

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
SAMPLES = ROOT / "samples"

WORDS = [
    "house", "think", "this", "ship", "sheep", "bag", "asked", "water", "the", "fox",
    "grapes", "child", "mother", "three", "bird", "about", "going", "read", "live", "close",
    "bank", "dog", "cat", "jump", "reach", "sweet", "tree", "day", "night", "can't",
]
SENTENCES = [
    "A hungry fox sees some grapes.",
    "The grapes are high on a vine.",
    "He jumps again and again, but he cannot reach them.",
    "I think this bag is better.",
    "She asked the child to sit on the ship.",
]


def vits(directory, filename):
    voice = MODELS / directory
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                model=str(voice / filename),
                tokens=str(voice / "tokens.txt"),
                data_dir=str(voice / "espeak-ng-data"),
            ),
            num_threads=2,
        )
    )
    if not config.validate():
        raise RuntimeError(directory)
    return sherpa_onnx.OfflineTts(config)


def kokoro():
    voice = MODELS / "kokoro-int8-en-v0_19"
    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                model=str(voice / "model.int8.onnx"),
                voices=str(voice / "voices.bin"),
                tokens=str(voice / "tokens.txt"),
                data_dir=str(voice / "espeak-ng-data"),
            ),
            num_threads=2,
        )
    )
    if not config.validate():
        raise RuntimeError("kokoro")
    return sherpa_onnx.OfflineTts(config)


def synthesize(engine, text, speed):
    utterance = text.rstrip(".")
    prompts = (text,) if " " in text else (f"{utterance}.", text, f"{utterance}, {utterance}.")
    for prompt in prompts:
        audio = engine.generate(prompt, sid=0, speed=speed)
        samples = np.asarray(audio.samples, dtype=np.float32)
        peak = np.max(np.abs(samples), initial=0.0)
        if peak >= 0.05 and len(samples) >= audio.sample_rate * 0.12:
            samples *= min(4.0, 0.84 / peak)
            return samples, audio.sample_rate
    raise ValueError(f"No clear audio for {text!r}")


def mp3(samples, sample_rate):
    samples = np.pad(samples, (round(sample_rate * 0.075), round(sample_rate * 0.27)))
    return subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sample_rate),
            "-ac", "1", "-i", "pipe:0", "-acodec", "libmp3lame", "-b:a", "40k",
            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1",
        ],
        input=samples.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=True,
    ).stdout


def write_set(name, engine, speed, note):
    directory = SAMPLES / name
    directory.mkdir(parents=True, exist_ok=True)
    items = [(word, word) for word in WORDS] + [(f"sentence-{i}", line) for i, line in enumerate(SENTENCES, 1)]
    for filename, text in items:
        (directory / f"{filename}.mp3").write_bytes(mp3(*synthesize(engine, text, speed)))
    (directory / "NOTE.txt").write_text(note + "\n", encoding="utf-8")
    print(f"Wrote {len(items)} clips to {directory}")


def index():
    rows = []
    for word in WORDS + [f"sentence-{i}" for i in range(1, 6)]:
        cells = "".join(
            f"<td><audio controls preload='none' src='{name}/{word}.mp3'></audio></td>"
            for name in ("ljspeech-0.80", "ljspeech-1.00", "lessac-0.85", "kokoro-0.85")
        )
        label = SENTENCES[int(word.split("-")[1]) - 1] if word.startswith("sentence-") else word
        rows.append(f"<tr><th>{label}</th>{cells}</tr>")
    page = """<!doctype html>
<meta charset="utf-8">
<title>Frank English voice bake-off</title>
<style>
body { font: 16px/1.4 sans-serif; margin: 2rem; }
table { border-collapse: collapse; }
th, td { border-bottom: 1px solid #ccc; padding: 0.4rem 0.6rem; text-align: left; }
audio { width: 180px; }
.warning { background: #fff3d6; padding: 0.8rem 1rem; }
</style>
<h1>Voice bake-off</h1>
<p class="warning">Lessac is a listening reference only. Do not publish those clips. Kokoro weights are Apache-2.0, but the project has not clearly granted rights to redistribute generated audio.</p>
<table>
<thead><tr><th>Text</th><th>LJ Speech 0.80</th><th>LJ Speech 1.00</th><th>Lessac 0.85</th><th>Kokoro 0.85</th></tr></thead>
%s
</table>
""" % "\n".join(rows)
    (SAMPLES / "index.html").write_text(page, encoding="utf-8")


def main():
    write_set(
        "ljspeech-0.80",
        vits("vits-piper-en_US-ljspeech-medium", "en_US-ljspeech-medium.onnx"),
        0.80,
        "Piper LJ Speech medium at 0.80. Trained on public-domain LJ Speech. Shippable candidate.",
    )
    write_set(
        "ljspeech-1.00",
        vits("vits-piper-en_US-ljspeech-medium", "en_US-ljspeech-medium.onnx"),
        1.00,
        "Piper LJ Speech medium at 1.00, for the pace comparison.",
    )
    write_set(
        "lessac-0.85",
        vits("vits-piper-en_US-lessac-medium", "en_US-lessac-medium.onnx"),
        0.85,
        "DO NOT PUBLISH. Piper Lessac was trained on Blizzard 2013 data licensed for non-commercial research.",
    )
    engine = kokoro()
    print(f"Kokoro speakers: {engine.num_speakers}")
    write_set(
        "kokoro-0.85",
        engine,
        0.85,
        "Kokoro int8 en v0.19, speaker 0, speed 0.85. Weights are Apache-2.0. Generated-audio rights are not explicit.",
    )
    index()


if __name__ == "__main__":
    main()
