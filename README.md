# Hey English

A quiet place to learn enough English to read a short story, then come back for another one.

Hey English is a nephew of [Frank Korean](https://github.com/akitaonrails/frank-korean), the uncle project by Fabio Akita. The reading room, the lesson order, and the packed-audio pipeline started there. This site turns that design toward Brazilian Portuguese speakers who are learning English.

The learner-facing language is Brazilian Portuguese. The first reading path is in the repo: two sound lessons, first words, greetings, and *The Fox and the Grapes*. Tap a word for the sense, the ear-spelling hint, and LJ Speech audio. Saved words stay in this browser.

The published voice is Piper's LJ Speech medium at speed 0.80, because those recordings are in the public domain. Kokoro 0.85 stays a listening reference and is not published.

## Run it locally

Install Hugo 0.170.1 or newer and Go 1.24 or newer, then run:

```sh
hugo server
```

Open the URL Hugo prints. The speech packs in `static/audio/` are committed. After you change a story, a lesson, or the lexicon, rebuild them in this order:

```sh
python3 scripts/build_lexicon.py
hugo
python3 scripts/build_pronunciations.py
spikes/tts/.venv/bin/python scripts/generate_audio.py spikes/tts/models/vits-piper-en_US-ljspeech-medium
```

The same checks as GitHub Pages are:

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```
