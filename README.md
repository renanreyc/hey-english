# Hey English

A quiet place to learn enough English to read a short story, then come back for another one.

Hey English is a nephew of [Frank Korean](https://github.com/akitaonrails/frank-korean), the uncle project by Fabio Akita. The reading room, the lesson order, and the packed-audio pipeline started there. This site turns that design toward Brazilian Portuguese speakers who are learning English.

The learner-facing language is Brazilian Portuguese. This repository is the Phase 1 scaffold: a home page, one lesson, and one story. Word popups, pronunciation hints, and LJ Speech audio are later phases. The published voice is Piper's LJ Speech medium, because those recordings are in the public domain.

## Run it locally

Install Hugo 0.170.1 or newer and Go 1.24 or newer, then run:

```sh
hugo server
```

Open the URL Hugo prints. The same checks as GitHub Pages are:

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```
