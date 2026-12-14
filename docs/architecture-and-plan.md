# Hey English: architecture and development plan

Status: Phases 0–6 are in the working tree. The v1 content lock is in place: 36 stories, the sounds and everyday tracks, places through digital, travel, and the track for Portuguese speakers. Phase 9, past that lock, has not started. Published voice: LJ Speech medium at 0.80. Kokoro 0.85 stays unpublished. Ear spelling follows `spikes/pronunciation/review.md`.

Hey English is a nephew of [Frank Korean](https://github.com/akitaonrails/frank-korean), the uncle project. Same promise, new target language:

> A quiet place to learn enough English to read a short story, then come back for another one.

This document (1) records what Frank Korean actually is, (2) says what carries over unchanged and what must be redesigned for English, (3) proposes the target architecture, and (4) lays out a step-by-step plan with acceptance criteria.

## 1. Assumptions to confirm (Phase 0 gate)

These shape everything below. I picked the most likely answer for each; please correct any that are wrong.

| # | Assumption | Why it matters |
| --- | --- | --- |
| A1 | **Learners are Brazilian Portuguese speakers.** Interface, glosses, explanations and pronunciation hints are in PT-BR. | Frank Korean is *English → Korean* with a PT-BR add-on. Hey English is *PT-BR → English*, so the base language flips. |
| A2 | **Target is CEFR A1 → B2**, general-purpose reading, not exam prep. | Sets curriculum scope and the vocabulary size (about 2,000 headwords for v1). |
| A3 | **Accent is General American** (British is a later option). | Picks the pronunciation dictionary and the TTS voice. |
| A4 | **Hosted as its own static site** at `https://renanreyc.github.io/hey-english/`, repo [renanreyc/hey-english](https://github.com/renanreyc/hey-english), GitHub Pages. | Same deploy model as Frank Korean. |
| A5 | **Static and offline-first in the browser**: no backend, no accounts. Progress lives in `localStorage`. | Same as Frank Korean ("My words"). |
| A6 | **Deliverable language**: this plan is in English; learner-facing content is PT-BR with English as the thing being taught. | Interpretation of the request. |

## 2. What Frank Korean is (findings)

A Hugo + Hextra static site with no server. Its distinguishing ideas:

1. **Tap-a-word reading.** Every Korean word in a lesson or story is a `<button data-word>` carrying its dictionary form (lemma) and a gloss. Tapping opens a popup with meaning, an ear-first sound hint (`집` → **chip**), audio, and 2–3 usage examples. Words can be saved.
2. **Ear-first pronunciation.** Hints are approximate spellings in the learner's own alphabet, generated from Hangul by a small rule engine (`static/pronunciation.mjs`) on top of generated lookup tables (`spoken-hangul.mjs`, `phrase-hangul.mjs`) that encode what is *actually said* (assimilation, tensing). A Node test file pins the rules.
3. **Pre-rendered speech, served as packed clips.** `scripts/generate-audio.py` scans the built site for every word, phrase and story passage, synthesizes MP3s locally (Sherpa-ONNX + Mimic 3, 0.70× speed, padded silence), concatenates them into 64 hashed `.bin` packs, and writes an `index.json` of `[pack, offset, length]`. The browser fetches one clip with an HTTP `Range` request and decodes it with Web Audio. Passage audio is content-addressed by `sha256(script)`, so editing a story invalidates exactly its audio.
4. **Graded illustrated stories.** 65 folktale retellings in four bands (First stories → Classics), each with two picture-book spreads, whole-passage audio, optional line-by-line pronunciation, folded translation, and a closing cultural note linking a credited source. A `featured-stories.toml` rotation drives the home page.
5. **Lessons in a fixed sequence** (`sequence` front matter): Hangul → Everyday → Places → Travel, each ending with a `practice` page of recall cards.
6. **Recall cards** (`{{< recall >}}`): answer-aloud prompts; the answer opens with a hint and audio.
7. **Popup examples** from a licensed dictionary (KRDICT, CC BY-SA) plus authored examples, merged by `build-word-examples.py` into `word-examples.json`, loaded lazily.
8. **Strict build-time validation.** Hugo `errorf` fails the build on a malformed token or a recall card without a Korean answer. CI runs `node --test`, `hugo --minify --panicOnWarning`, and `python3 -m unittest` (~25 invariants over the built `public/` tree: every word has a hint, every example has audio, every story ends with a context card, PT-BR covers the whole curriculum, and so on).
9. **Two languages via Hugo multilingual** (`content/` EN, `content-pt-br/` PT-BR). Source is English; `build-pt-br.py` masks Korean and shortcode syntax, looks strings up in `data/pt-br-translations.json`, and renders the PT tree. Saved words are keyed by a language-neutral gloss key so the list is shared across languages.
10. **Design system** documented in `DESIGN.md` (printed-reader feel, paper `#f8f5ee`, forest accent `#315841`, Instrument Serif + Figtree, 19 px body). Agent rules live in `AGENTS.md`.

Sizes for reference: ~65 stories × 2 languages, ~25 lesson pages × 2 languages, 17 MB art, 64 MB audio, ~3k word readings.

## 3. Carry over vs redesign

| Frank Korean piece | Verdict for Hey English | Notes |
| --- | --- | --- |
| Hugo + Hextra, GitHub Pages workflow, pinned action SHAs | **Reuse as is** | Copy the config, bump nothing. |
| `DESIGN.md` tokens, `site.css` (1.2k lines), Instrument Serif + Figtree | **Reuse, retune** | Drop Noto Sans KR (saves two large fonts). Re-tune measure and story size for Latin text. |
| `browse`, `list`, `home`, `single` layouts, featured-story rotation | **Reuse** | Replace Korean-only strings (`한글`, `lang="ko"`). |
| `references.mjs` + iframe dialog + `references.yaml` | **Reuse** | Language-agnostic. |
| `vocabulary-store.mjs`, popup UI in `vocabulary.mjs`, My words page | **Reuse, change key** | Key by `lemma#sense` instead of Korean headword; sort with `localeCompare('en')`. |
| `korean-audio.mjs` (pack + Range + Web Audio) | **Reuse, rename** to `speech-audio.mjs` | Only the normalization (`NFC`) stays; nothing Korean-specific. |
| `generate-audio.py` (scan HTML → packs → index) | **Reuse, swap voice** | Replace Mimic 3 KSS with an English voice; adjust speed and padding. |
| `build-word-examples.py` + KRDICT | **Rewrite** | New sources (section 5.4). |
| `pronunciation.mjs` (Hangul → ear spelling) | **Rewrite** | New engine: phonemes → PT-BR ear spelling (section 5.3). |
| `spoken-hangul.mjs`, `phrase-hangul.mjs`, `update-pronunciations.cjs` | **Rewrite** | Generated from CMUdict + connected-speech rules instead of g2pK. |
| `korean-tokens.html`, `w` shortcode, `scene` shortcode syntax | **Redesign** | English is space-delimited and plain prose should stay readable (section 5.2). |
| `build-pt-br.py` + translation table | **Defer / drop** | Content is authored in PT-BR directly; keep the i18n seam for a later English-immersion mode. |
| Hangul lessons | **Replace** with "Sounds and spelling" | English has no alphabet problem; it has a spelling-to-sound problem. |
| Folktale stories | **Replace sources** | Public-domain tales plus Brazilian folklore told in English. |
| Tests | **Reuse structure** | New invariants (section 8). |

## 4. Target architecture

### 4.1 System view

```mermaid
flowchart LR
  subgraph Authoring
    L[data/lexicon.yaml<br/>lemma, POS, CEFR, IPA, senses, PT glosses]
    C[content/ lessons + stories<br/>PT-BR explanations, plain English passages]
    P[scripts/pronunciation-overrides.json]
  end

  subgraph Offline build scripts
    BL[build-lexicon.py<br/>Wiktionary, CEFR-J, NGSL, Tatoeba]
    BP[build-pronunciations.py<br/>CMUdict + g2p + connected speech]
    BA[generate-audio.py<br/>sherpa-onnx + ffmpeg]
    LINT[lint-content.py<br/>token coverage, level coverage]
  end

  subgraph Hugo build
    H[hugo --minify --panicOnWarning]
    G[static/lexicon.json<br/>static/forms.json<br/>static/phonemes.mjs<br/>static/audio packs]
  end

  subgraph Browser
    R[Reader page<br/>w buttons, scenes, recall]
    POP[Word popup<br/>gloss, ear hint, IPA, examples, save]
    AUD[Range-fetch clip<br/>Web Audio]
    LS[(localStorage<br/>My words)]
  end

  BL --> L
  L --> LINT
  C --> LINT
  L --> H
  C --> H
  H -->|built HTML| BA
  H -->|built HTML| BP
  P --> BP
  BP --> G
  BA --> G
  G --> H
  H --> R
  R --> POP
  POP --> AUD
  POP --> LS
```

The build is two-pass, exactly as in Frank Korean: Hugo builds the site, scripts scan the built HTML for the words and phrases actually used, generate the audio and pronunciation data, and Hugo runs again to fingerprint them.

### 4.2 Repository layout

```text
frank-english/
├── AGENTS.md                 # adapted rules (appendix A)
├── DESIGN.md                 # copied tokens, Latin typography notes
├── README.md                 # reader-first, like Frank Korean's
├── hugo.toml                 # pt-br default, en reserved
├── go.mod / go.sum           # Hextra module
├── content/                  # PT-BR learner-facing content (default language)
│   ├── _index.md
│   ├── vocabulary.md         # My words
│   ├── lessons/
│   │   ├── sounds/           # replaces hangul/
│   │   ├── everyday/
│   │   ├── places/
│   │   └── travel/
│   └── stories/
├── content-en/               # reserved: English-immersion mode (post-v1)
├── data/
│   ├── lexicon.yaml          # source of truth for headwords and senses
│   ├── examples.yaml         # authored + imported examples
│   ├── featured-stories.toml
│   └── references.yaml
├── i18n/
│   ├── pt-br.toml
│   └── en.toml
├── layouts/                  # home, list, single, browse, shortcodes, partials
├── scripts/
│   ├── build-lexicon.py
│   ├── build-pronunciations.py
│   ├── generate-audio.py
│   ├── build-word-examples.py
│   ├── lint-content.py
│   └── pronunciation-overrides.json
├── static/
│   ├── site.css
│   ├── pronunciation.mjs     # phonemes -> PT-BR ear spelling (runtime)
│   ├── phonemes.mjs          # generated: word and phrase -> ARPAbet
│   ├── speech-audio.mjs
│   ├── vocabulary.mjs, vocabulary-store.mjs, ui-language.mjs
│   ├── browse.mjs, featured-story.mjs, references.mjs, asset-url.mjs
│   ├── lexicon.json          # generated: lemma#sense -> glosses, IPA, CEFR
│   ├── forms.json            # generated: inflected form -> lemma candidates
│   ├── audio/                # packs, index.json, examples/, passages/
│   ├── art/
│   └── fonts/
├── tests/                    # node --test and python unittest
└── docs/
    ├── architecture-and-plan.md
    └── research.md           # pedagogy evidence, adapted
```

### 4.3 Data model

**Lexicon entry** (`data/lexicon.yaml`), one per lemma with one or more senses:

```yaml
went:   # forms are not entries; they resolve through forms.json
go:
  pos: verb
  cefr: A1
  ipa: "ɡoʊ"
  forms: [goes, going, went, gone]
  senses:
    - id: go#1
      pt: "ir"
      en: "to move from one place to another"
    - id: go#2
      pt: "ficar, tornar-se (go bad, go crazy)"
      en: "to become"
bank:
  pos: noun
  cefr: A2
  senses:
    - { id: bank#1, pt: "banco (dinheiro)", en: "a place that keeps money" }
    - { id: bank#2, pt: "margem (de rio)", en: "the side of a river" }
```

**Saved-word key** is `lemma#sense` (e.g. `bank#2`). It is language-neutral, so switching interface language or adding English-immersion mode never breaks "My words". This improves on Frank Korean, which keys saved meanings by free-text English gloss.

**Highlight rule** (same as Frank Korean): saving `go#1` highlights `go`, `goes`, `went`, `gone`, `going` on every page because buttons carry `data-word="go"`.

**Runtime artifacts** (generated, fingerprinted, loaded lazily): `lexicon.json`, `forms.json`, `phonemes.mjs`, audio `index.json`.

### 4.4 Content model and authoring syntax

Frank Korean annotates every Korean token inline because Korean needs particle and ending analysis. English is space-delimited, so authors should write plain prose and annotate only exceptions:

```markdown
{{< scene "art/fox-grapes-1.webp" "A fox looks up at a vine of grapes." >}}
A hungry fox sees some grapes. The grapes are high on a vine.
The fox jumps, but he cannot reach them. He tries [[again and again|again_and_again#1]].
---
Uma raposa faminta vê algumas uvas. As uvas estão no alto de uma videira.
A raposa pula, mas não consegue alcançá-las. Ela tenta de novo e de novo.
{{< /scene >}}
```

How the build treats it:

1. Split on whitespace, strip punctuation, normalize case and apostrophes.
2. Look each token up in `forms.json` (inflected form → lemma candidates, built from the lexicon).
3. One candidate with one sense: use it silently. Several: the author must disambiguate with `word{lemma#sense}` or `[[phrase|lemma#sense]]`, otherwise **the build fails** with file and line (same philosophy as Frank Korean's `errorf`).
4. An unknown token also fails the build, so coverage is guaranteed by construction.
5. Multiword expressions (`look up`, `give up`) use the `[[ ... | ... ]]` form.
6. Proper nouns are whitelisted per page with `{{< names "Saci" "Curupira" >}}`.

Fallback if Hugo-side tokenizing proves too slow or brittle in Phase 2: a `scripts/annotate.py` that rewrites plain prose into explicit inline tokens in place (`went~go#1`), keeping the Frank Korean parity of explicit syntax. Decide by spike, not by opinion.

Shortcodes (all ported from Frank Korean):

| Shortcode | Purpose |
| --- | --- |
| `w` | One tappable word with an explicit sense, used in tables and headings. |
| `scene` | Picture-book spread: art, audio player, English lines, optional line-by-line hint, folded PT-BR translation. |
| `example` | Short phrase with translation, ear-first reading and "Listen to phrase". |
| `recall` | Reveal-answer card; the spoken English answer comes first with hint and audio. |
| `story-context` | Closing cultural or reading note with a credited source. |
| `minimal-pair` | New. Two words side by side with audio, for sounds lessons (`ship`/`sheep`). |
| `swatch`, `compass`, `blocks`, `mix` | Keep `swatch` (colors) and `compass` (directions); drop `blocks`, `mix` (Hangul-specific) unless reused for phonics. |

Front matter keeps Frank Korean's fields (`title`, `description`, `weight`, `sequence`, `image`) and replaces `age`/`level` with `cefr: A1|A2|B1|B2` and `band` (`first-stories`, `growing-readers`, `longer-tales`, `classics`). Drop `korean:`.

## 5. Key design decisions

### 5.1 Direction of the languages

Frank Korean: base EN, add-on PT-BR. Hey English: **base PT-BR**, English is the target text in both modes.

- Lesson prose, popup glosses and UI strings are authored in PT-BR.
- `hugo.toml`: `defaultContentLanguage = "pt-br"`, `contentDir = "content"`. A second `en` language with `contentDir = "content-en"` is reserved but empty in v1.
- Post-v1 option: **English-immersion mode** where glosses come from the `en` field of each sense ("a place that keeps money") instead of `pt`. Because the lexicon already stores both, this is a rendering switch, not a rewrite.
- `build-pt-br.py` and its translation table are not needed in v1.

### 5.2 Annotation strategy

See 4.4. The goal is that an author (or an LLM drafting a story) writes **natural prose** and the toolchain proves, at build time, that every word is glossed and every ambiguous word was resolved by a human.

### 5.3 Pronunciation: the biggest redesign

Korean hints were derived from a transparent writing system plus assimilation rules. English spelling is opaque, so pronunciation must come from a **dictionary**, not rules on letters.

Pipeline:

1. `build-pronunciations.py` scans built HTML (same as `update-pronunciations.cjs`) for every `data-word` form, every example phrase and every story line.
2. **Words**: look up in [CMUdict](https://github.com/cmusphinx/cmudict) (ARPAbet, General American). Fallback for out-of-vocabulary words: a G2P model (`g2p-en` or Phonemizer with espeak-ng), flagged in the build report for human review. Manual fixes go in `pronunciation-overrides.json`.
3. **Phrases**: apply a small connected-speech layer on top of word phonemes: linking (`pick it up`), American flapping (`water`), weak forms (`to`, `of`, `and`, `can`), reductions (`going to` → `gonna` only where a lesson teaches it). Output is reduced ARPAbet per phrase, stored in `phonemes.mjs` just as `phraseHangul` stores spoken Hangul.
4. **Runtime** (`pronunciation.mjs`): converts ARPAbet to a **PT-BR ear spelling**, mirroring how Frank Korean converts Hangul to English-ear spelling. The working legend is the one approved from `spikes/pronunciation/review.md`:

| Word | Ear-first hint | Rule shown |
| --- | --- | --- |
| house | **háus** | stress marked with an accent |
| think | **thíngk'** | `th` = tongue between teeth; final stop marked |
| this | **dhís** | voiced `th` is `dh` |
| ship / sheep | **xíp'** / **xíip'** | `x` for *sh*; long vowel doubled |
| bag | **béég'** | no vowel after a final consonant |
| asked | **éésk't'** | General American vowel of *bad*; `-ed` is consonants |
| water | **uórer** | American flap written `r` |

   The design rule that justifies the whole table: the hint must **not** add vowels that Brazilian ears tend to insert after final consonants (`bag` → "bégui", `Facebook` → "Feicibuqui"). A coda stop takes an apostrophe, including before another consonant (`fák's`). Flapping may make a pair like `writer` / `rider` share one hint. Isolated words use the first CMUdict reading; phrase hints still prefer weak forms.

5. Each popup also offers an optional **IPA** line (from the lexicon) for learners who want it, collapsed by default.
6. Stress and weak forms are shown with accent marks and bold, never with words like "weak form" in running text.

Tests (`tests/pronunciation.test.mjs`) pin: the ARPAbet → ear-spelling table, no epenthetic vowels, voiced/voiceless `th`, `-ed`/`-s` allomorphs, flapping, and override precedence.

### 5.4 Lexicon, levels and examples (data sources)

| Need | Source | License | Notes |
| --- | --- | --- | --- |
| Headwords, POS, inflections, senses | [Wiktionary via kaikki.org](https://kaikki.org) | CC BY-SA | Filter to the chosen headword list. |
| Level (CEFR) | [CEFR-J Vocabulary Profile](http://www.cefr-j.org/) / Octanove | open (check at use) | Avoid Oxford 3000 and Cambridge Profile lists (proprietary). |
| Frequency sanity check | [NGSL](https://www.newgeneralservicelist.com/) | CC BY-SA 4.0 | Cross-check levels, not a replacement. |
| Example sentences + PT translation | [Tatoeba](https://tatoeba.org) eng–por pairs | CC BY 2.0 FR | Filter by length and level. Prefer pt-BR flags; review each. |
| Pronunciation | CMUdict | BSD-style | General American. |
| PT-BR glosses | Draft with a local model (as Frank Korean did), review by a native speaker | n/a | Human review is mandatory before publishing. |

CC BY-SA sources require an attribution page and share-alike on the derived data files. Confirm all licenses in the Phase 0 audit before importing anything.

### 5.5 Speech synthesis

Keep the Frank Korean runtime exactly: Sherpa-ONNX locally, ffmpeg to 40 kbps mono MP3, pack/index files, content-addressed passages. Change only the voice:

- **Voice**: Piper `en_US-ljspeech-medium` at speed 0.80, via `sherpa-onnx==1.12.29`. LJ Speech replaces Lessac. The training recordings are public domain, so the generated clips can be published. Cite Keith Ito and Linda Johnson. Kokoro 0.85 won the listening test and stays out of the published site while a clear grant to redistribute its generated audio is missing.
- **Pace**: 0.85. Keep the 0.075 s head and 0.27 s tail padding and the 0.35 s inter-paragraph pause.
- **Isolated short words**: keep the existing "repeat if too short or silent" retry logic.
- **Optional later**: a second "natural pace" pack set, doubling the audio size.

### 5.6 Curriculum

Replace the Hangul track with a sounds track and keep the rest of the shape.

| Track | Pages (first pass) |
| --- | --- |
| **Sounds and spelling** (replaces Hangul) | The 26 letters and their names; the 5 vowel letters vs ~15 vowel sounds; ship/sheep and the short–long pairs; `th`; final consonants without an extra vowel; `-ed` and `-s` endings; stress and the schwa; silent letters and common spelling patterns; connected speech; practice |
| **Everyday** | First words, greetings, numbers, colors, animals, directions, *to be*, present simple, questions, past simple, can/will, practice |
| **Places** | Home, neighborhood, market, shopping, office, buildings, digital, practice |
| **Travel** | Airport, transit, hotel, restaurant, practice |
| **For Portuguese speakers** (new) | False friends (`actually`, `pretend`, `push`, `library`), word order, `it` as a mandatory subject, plural/uncountables, prepositions (`in/on/at`) |

Story bands (target: nine or more at each band for v1, as Frank Korean's test enforces):

| Band | CEFR | Source material |
| --- | --- | --- |
| First stories | A1 | Short Aesop fables (public domain), original everyday scenes |
| Growing readers | A2 | Grimm and Andersen retellings, Joseph Jacobs' *English Fairy Tales* |
| Longer tales | B1 | Brazilian folklore told in English (Saci, Curupira, Iara, Boitatá), *Jungle Book* adaptations |
| Classics | B2 | Abridged public-domain classics (*Alice*, Sherlock Holmes shorts) |

All retellings are **original adaptations** controlled to the band, never copies of copyrighted graded readers. Every story ends with a `story-context` note (source, region, version caveats), as in Frank Korean. Brazilian folklore is the natural parallel to Korean folktales and gives learners content they already know.

**Vocabulary control gate** (new, enforced in CI): each story must have at least 95% of its tokens inside "the band's list plus words already taught in lessons and earlier stories," with the target moving toward 98% for A1–A2 as the lexicon grows. The Frank Korean research notes already cite a lexical-coverage study done on English text, so these numbers now apply directly. Treat 95/98 as tunable starting values, not scientific thresholds.

### 5.7 Design

Carry `DESIGN.md` over unchanged except:

- Remove Noto Sans KR; no CJK font loading.
- English prose at 19 px body with the same ~65-character measure; stories 24–32 px (English runs wider than Hangul).
- Story highlights: saved words keep the green underline; the **focus word** (`is-focus`) becomes the band's target vocabulary.
- Home hero glyph `한글` becomes a short English word set in Instrument Serif (e.g. "Aa").
- Illustration style guide in `docs/art-direction.md` (same image-generation workflow as Frank Korean, 2 spreads per story plus one banner per lesson).

## 6. Development plan

Effort is in focused working days for one developer, excluding content volume. Content volume is Phase 7.

### Phase 0: decisions and spikes (2–3 days)

Goal: remove the expensive unknowns before writing code.

1. Confirm assumptions A1–A6 and pick the name and domain.
2. **TTS bake-off**: generate the same 30 words and 5 sentences with 3–4 candidate voices and speeds; blind-listen; check redistribution licenses.
3. **Pronunciation spike**: run 100 words through CMUdict → ARPAbet → draft PT-BR ear spelling; review the output with a native Brazilian listener; lock the legend (`th`, `dh`, doubled vowels, final-consonant marker).
4. **Annotation spike**: tokenize one 120-word story in a Hugo partial with `forms.json` lookups; measure build time and ambiguity rate. Pick Hugo-native vs `annotate.py` fallback (section 4.4).
5. **Data/license audit** of every source in 5.4.

Exit criteria: written decisions appended to this file; TTS voice chosen; ear-spelling legend approved; annotation approach chosen. Met on 2026-12-13. See the Phase 0 log.

### Phase 1: scaffold (1–2 days)

1. Create the repo; copy (do not fork) from Frank Korean: `hugo.toml`, `go.mod`, workflow, layouts, `site.css`, shared `.mjs`, `DESIGN.md`.
2. Remove Korean content, fonts and Hangul-specific code. Rename `korean-*` files and `data-*` hooks to language-neutral names.
3. Configure `pt-br` as default language; port `i18n/pt-br.toml`.
4. Add placeholder home, one lesson, one story, CI with empty test suites.

Acceptance: `hugo --minify --panicOnWarning` passes locally and in CI; the placeholder site deploys to Pages; no Korean strings remain (`rg '[가-힣]'` is empty).

### Phase 2: lexicon and annotation core (4–6 days)

1. Define `lexicon.yaml` schema and a JSON Schema validator in `lint-content.py`.
2. `build-lexicon.py`: import the headword list (A1 first, ~800 lemmas), senses, inflections, IPA; emit `static/lexicon.json` and `static/forms.json`.
3. Implement the tokenizer partial, `w`, `scene`, `example`, `recall`, `minimal-pair` shortcodes with `errorf` on unknown or ambiguous tokens.
4. Rework `word.html` to emit `data-word`, `data-sense`, `data-gloss-key`.
5. Unit tests for tokenizing (contractions, hyphens, possessives, capitalized sentence starts, proper nouns, multiword expressions).

Acceptance: a demo page renders with correct popups; a typo or unknown word fails the build with file and line; ambiguity requires explicit markup.

### Phase 3: pronunciation engine (3–4 days)

1. `build-pronunciations.py`: CMUdict + fallback G2P + overrides → `static/phonemes.mjs`.
2. Connected-speech layer for phrases.
3. `pronunciation.mjs`: ARPAbet → PT-BR ear spelling; stress marks; final-consonant marker.
4. IPA line in the popup, collapsed.
5. `tests/pronunciation.test.mjs` with ~200 golden cases reviewed by the native listener.

Acceptance: every visible word and phrase has a hint; build report lists OOV words; zero hints contain inserted final vowels; golden tests green.

### Phase 4: audio pipeline (2–3 days)

1. Adapt `generate-audio.py`: new voice, speed, text normalization (strip markup, expand numbers), reuse the pack/index writer.
2. Passage audio from `data-passage` attributes as today (fingerprint by `sha256(script)`).
3. Rename the runtime to `speech-audio.mjs`; keep Range fetching and Web Audio.
4. Tests: every `data-say`, every example phrase and every passage has a clip; fingerprint mismatch fails.

Acceptance: all demo words, phrases and passages play offline from packs; changing a story invalidates only its passage file.

### Phase 5: reader UI (3–4 days)

1. Port the popup: gloss, ear hint, IPA toggle, 2–3 examples, Listen, Save.
2. My words: keyed by `lemma#sense`; recall-before-reveal preserved.
3. Browse dialog, featured-story rotation, references dialog.
4. PT-BR `ui-language.mjs` strings (and English strings for the reserved mode).
5. Typography pass for Latin text; keyboard focus and touch target checks.

Acceptance: keyboard-only path through home → lesson → word popup → save → My words works; saved forms highlight across pages; Node tests for store and UI-language pass.

### Phase 6: vertical slice (3–5 days)

Build the **first-run path end to end** before scaling content:

- `sounds/` lessons 1–2 (letters/vowels, `th`) plus practice.
- `everyday/first-words` and `greetings`.
- One A1 story (*The Fox and the Grapes*) with 2 spreads, audio, context note, reference.
- Home page, featured rotation, README.

Review gate: you read, listen and tap through it as a learner. Fix the model before producing 40 more stories.

Acceptance: a stranger can go home → first words → first story and play every audio clip; all CI gates green.

### Phase 7: content at scale (4–8 weeks, parallelizable)

Repeatable loop per page or story:

1. Draft in PT-BR/English with an LLM against the band's wordlist.
2. `lint-content.py` (token coverage, band coverage, recall answers present).
3. Add missing lexicon entries and senses; resolve ambiguities.
4. Native review of glosses and hints.
5. Generate audio and art.
6. Add `story-context` with a credited source.

Milestones:

| Milestone | Scope |
| --- | --- |
| M1 | Sounds track complete (about 9 pages) + Everyday track |
| M2 | Places + Travel + For Portuguese speakers |
| M3 | 9 A1 stories + 9 A2 stories |
| M4 | 9 B1 stories (incl. Brazilian folklore) + 9 B2 stories |
| M5 | Popup examples at coverage target (every A1–A2 headword has ≥2 examples) |

### Phase 8: hardening and launch (2–3 days)

1. Accessibility pass (focus order, contrast, reduced motion, screen-reader labels for hints).
2. Performance: audio Range requests, lazy JSON, font subsetting, image sizes.
3. Attribution page for CC BY-SA/BY sources and TTS credits.
4. Repo size review (see risks), `robots.txt`, domain DNS, analytics decision.
5. Final README and tagged release.

### Phase 9: post-v1 backlog (not committed)

- English-immersion mode (`content-en/`, glosses from `sense.en`).
- Second L1 (Spanish) using the same lexicon structure.
- British accent pack.
- Spaced-repetition scheduling for My words (export/import JSON first).
- Browser speech recognition for say-it-aloud feedback.
- "Natural pace" audio toggle.

## 7. Timeline summary

| Phase | Days | Cumulative (calendar, solo) |
| --- | --- | --- |
| 0 Decisions and spikes | 2–3 | ~1 week |
| 1 Scaffold | 1–2 | ~1.5 weeks |
| 2 Lexicon and annotation core | 4–6 | ~2.5 weeks |
| 3 Pronunciation engine | 3–4 | ~3.5 weeks |
| 4 Audio pipeline | 2–3 | ~4 weeks |
| 5 Reader UI | 3–4 | ~5 weeks |
| 6 Vertical slice | 3–5 | ~6 weeks |
| 8 Hardening (before public launch of slice) | 2–3 | ~6.5 weeks |
| 7 Content at scale | 4–8 weeks | ~11–15 weeks to a full v1 |

Phases 3 and 4 can run in parallel once Phase 2's lexicon exists. A public "preview" is reasonable after Phase 6.

## 8. Testing and CI

Same three gates as Frank Korean:

```sh
node --test
hugo --minify --panicOnWarning
python3 -m unittest discover -s tests
```

New or changed invariants in `tests/test_site.py` and `lint-content.py`:

| Invariant | Replaces / extends |
| --- | --- |
| Every `data-word` has a lexicon entry, a gloss, an IPA and a hint | each published word has a pronunciation |
| No build-time unknown or ambiguous token | `errorf` on malformed Korean tokens |
| Ear-spelling hints contain no inserted final vowels | new |
| Every example phrase, recall answer and passage has an audio clip | audio pack coverage |
| Each story: coverage ≥ band threshold; ends with a `story-context` and source | context card test |
| ≥ 9 stories per band; sequence connects every lesson | collection-size and sequence tests |
| Every lesson group has a practice page | existing |
| Saved-word key (`lemma#sense`) round-trips and survives language switch | vocabulary tests |
| Attribution page lists every imported data source | new |
| `rg '[가-힣]'` finds nothing | scaffold hygiene |

## 9. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Ear-spelling for Portuguese ears is confusing or inaccurate | Core feature feels wrong | Phase 0 prototype with a native reader; always show IPA and audio; keep hints visibly approximate (Frank Korean rule). |
| TTS voice license or quality | Cannot ship audio | Bake-off including license review before any bulk generation; keep voice swappable (pack builder is voice-agnostic). |
| Annotation burden or Hugo tokenizer limits | Slow authoring or slow builds | Phase 0 spike; `annotate.py` fallback; cache `forms.json` lookups. |
| Ambiguity/polysemy explosion in the lexicon | Many manual `{lemma#sense}` marks | Default sense per lemma; only flag ambiguous *forms* that really have multiple candidates in the given POS. |
| LLM-drafted PT-BR glosses with errors | Learners learn wrong meanings | Mandatory native review; no gloss ships unreviewed. |
| CC BY-SA obligations | Legal friction | License audit and attribution page; keep imported data in clearly labelled files. |
| Repo growth from committed audio (Frank Korean: 64 MB audio, 144 MB `.git`) | Slow clones | Decide in Phase 8: keep committed with hashed packs (simple) or publish audio as a CI release asset / Pages artifact. |
| Content scale | Timeline slips | Lock v1 at 36 stories + sounds/everyday/places/travel; everything else is Phase 9. |
| Copyright of retellings | Takedown risk | Originals only; public-domain sources named in each context note. |

## 10. Open questions for you

1. Confirm A1–A6, especially: PT-BR-first and CEFR A1–B2.
2. Name and domain (`Hey English` / `english.akitaonrails.com`?).
3. Do you want English-immersion mode in v1 or after?
4. Is Brazilian folklore retold in English in scope for B1, or only public-domain Western tales?
5. Who does the native review of glosses and hints (you, a friend, a paid reviewer)?
6. Keep audio committed to git, or publish it out of band?

---

## Phase 0 log

Started 2026-12-13. Audio generation and playback stay on the Frank Korean path: local Sherpa-ONNX, ffmpeg to 40 kbps mono MP3, packed clips, content-addressed passage files. Assumptions A1–A6 are still the working defaults. The name and domain are still open.

### License audit

| Source | What we may do | Condition |
| --- | --- | --- |
| CMUdict | Use it to generate hints. | BSD-style. Keep the Carnegie Mellon copyright notice if the dictionary itself is redistributed. Acknowledge CMU on the credits page either way. |
| CEFR-J Wordlist 1.6 | Use A1–B2 levels in the product, including commercially. | Not a Creative Commons license. Copyright Tono Laboratory, TUFS. Cite the version and retrieval date. Skip the Octanove C1/C2 file; that one is CC BY-SA and v1 does not need C1. |
| NGSL 1.2 | Frequency cross-check only. | CC BY-SA 4.0. Keep the derived frequency file separate and under CC BY-SA, with attribution to Browne, Culligan, and Phillips. |
| Wiktionary / kaikki.org | Inflections and part of speech. | Dual-licensed CC BY-SA 4.0 and GFDL; reuse under CC BY-SA 4.0. Do not copy Wiktionary definitions into lesson prose. Keep the derived form table in its own attributed file. |
| Tatoeba eng–por | Example sentences. | CC BY 2.0 FR. Attribute by sentence URL or author list, and mark edits. Keep examples out of the CC BY-SA form table. |
| Piper `en_US-ljspeech-medium` | Generate and publish clips. | The maintainer stated this voice was trained from scratch on LJ Speech, which is public domain (OHF-Voice/piper1-gpl#355). Cite Keith Ito and Linda Johnson. |
| Piper `en_US-lessac-medium` | Do not use. | Removed after the Blizzard 2013 license review. LJ Speech replaces it. |
| Kokoro 82M int8 en v0.19 | Listening reference only. | Weights in the archive are Apache-2.0. A clear grant to redistribute generated audio is still missing, so the clips stay out of the published site. |

Sherpa-ONNX 2.x ignores the bundled `espeak-ng-data` directory. The bake-off and the future generator pin `sherpa-onnx==1.12.29`, the same release Frank Korean uses.

### Annotation spike

Decision: tokenize in Hugo at build time. `annotate.py` stays as the test oracle. It does not need to rewrite the markdown.

The sample is *The fox and the grapes* (125 tokens) plus probes for a name, `can't`, `it's`, `well-known`, `fox's`, `give up`, and the unknown typo `graeps`. Hugo and Python produced the same 155 rows. Of the story tokens, 116 resolved to one sense, 8 were ambiguous (6.4%), and one bigram was the phrase `at last`. Hugo 0.172 builds one page in 0.14 s and 300 copies in 0.32 s. Use `hugo.Data`, not `site.Data`.

### Pronunciation spike

Decision: follow `spikes/pronunciation/review.md`. Approved 2026-12-13 after the listening pass.

`spikes/pronunciation/ear_spelling.py` mapped 100 CMUdict entries. These behaviors stay:

- A coda stop takes an apostrophe, including before `s` (`fák's`, `kéét's`, `béék'`).
- American flapping can make `writer` and `rider` the same hint, `ráirer`.
- An isolated word uses the first CMUdict reading, so `of` is `âv` and `to` is `túu`. Phrase hints in Phase 3 still prefer the weak form.
- `asked` is `éésk't'`, because General American uses the vowel of `bad`.

### TTS bake-off

The same 30 words and 5 sentences were synthesized at the Frank Korean padding and bitrate. Listening order, for words and for sentences: Kokoro 0.85, then Lessac 0.85, then LJ Speech.

| Set | Pace | Decision |
| --- | --- | --- |
| Kokoro int8, speaker 0 of 11 | 0.85 | Preferred sound. Not published. |
| Lessac medium | 0.85 | Removed. The samples and the generator entry are gone. |
| LJ Speech medium | 0.80 and 1.00 | Published voice, at 0.80. |

Phase 4 generates the library with LJ Speech medium at speed 0.80.

### Complaints about Kokoro and Lessac

Checked on 2026-12-13 for bans, takedowns, and license complaints.

Kokoro: no DMCA, ban, or "this got my channel in trouble" report turned up. The public record is unanswered GitHub questions asking the maintainers to confirm commercial use of a generated voice. A Reddit thread lists Kokoro as a local model whose Apache license allows selling the output, and the model card welcomes commercial deployment. One non-maintainer comment says the voices come from proprietary TTS. That is a suspicion, not a reported incident. Kokoro stays the voice.

Lessac: there is a direct license challenge. In September 2026 a commercial reading app asked the Piper project about lessac-derived voices. The maintainer answered that Piper has no permission from Lessac Technologies or CSTR, and Piper's licensing note says the Blizzard 2013 terms exclude commercial use of the resulting synthesis.

Lessac was then removed. LJ Speech medium replaces it as the voice the site can publish.

## Phase 2–6 log

Sections 4 and 6 describe the plan. Where the build differs, this log is the record.

- **Lexicon is JSON, not YAML.** `data/lexicon.json` is the source. `scripts/build_lexicon.py` validates it and writes `data/reader.json`, `static/lexicon.json` and `static/word-examples.json`. Scripts use underscores (`build_lexicon.py`, `build_pronunciations.py`, `generate_audio.py`, `lint_content.py`).
- **Saved-word key is `lemma#sense`.** Highlights use the lemma, so every form of a word lights up. The notebook lives in `localStorage` under `hey-english.words.v1`.
- **Tokenizer.** The real one is the Hugo partial `layouts/_partials/tokenize.html`. `scripts/reader_tokenizer.py` is a second, test-only copy. `tests/test_parity.py` fails if the two read any scene, example or recall line differently. The file was renamed from `tokenize.py` because it shadowed the standard library.
- **Authoring rules.** One sense reads silently. Several senses need `word{sense}`. `[[words|sense]]` forces a phrase, and known phrases match automatically. Unknown or ambiguous words stop the build with a position.
- **Audio is committed.** `static/audio/` holds 64 packs, the indexes and the story passages, about 800 KB, versioned like Frank Korean. CI does not generate audio. `scripts/generate_audio.py` refuses any Lessac model.
- **Pronunciation checks.** `tests/pronunciation.test.mjs` reads the approved 100-word table in `spikes/pronunciation/review.md` and requires the same spelling. It also checks that no hint grows a vowel after a final consonant.
- **Content checks.** `scripts/lint_content.py` checks that generated data is current, every line tokenizes, scenes have matching English and Portuguese line counts, stories declare a known band, a matching CEFR level and a story-context note, and at least 95% of a story's words sit inside its band. Lexicon example sentences are plain text, so they are not required to tokenize.
- **Deploy.** GitHub Pages uses the GitHub Actions source. The workflow runs the Node tests, `hugo --minify --panicOnWarning`, then the Python tests.

## Phase 7 log

M1 started with four pages, still inside the words the learner has already met.

- **Terminações** teaches *-s* and *-ed* with words from the first story.
- **Números** adds one through ten. **Cores** adds red, blue, yellow, green, black, and white. Each new sense has two lexicon sentences, and those sentences only use words already in the lexicon.
- **Ser, estar e perguntar** adds no new lemma. *am* is a form of *be*, and *trees* and *ships* are forms of words the learner already has.
- Reading order is letters, th, endings, stress, silent letters, connected speech, sound practice, then first words, greetings, numbers, colors, questions, animals, directions, present, past, and everyday practice.
- The verb *live* is not in the lexicon. CMUdict's first reading is the adjective (*láiv*), so a lesson would teach the wrong sound. Present tense uses *see* and *walk* instead.
- **Poder e ir** teaches *will* and the modal sense of *can*. It sits just before the everyday practice.
- **Lugares** runs through home, street, market, office, buildings, and digital. **Viagem** is bus and train, hotel, food, and plane. **Para quem fala português** covers the false friends *actually*, *pretend*, *push*, and *library*, the mandatory *it*, word order, and *in* / *on* / *at*.
- **Stories.** Each band has nine. Growing readers adds the old man and the shoe (Grimm, without the helpers), and four original scenes: mother and the girl, the wolf in the woods, the boy and the bear, the birds and the bread. Longer tales adds the man at the river (boto), the night wolf (lobisomem), the woman and the fire (mula sem cabeça), the boy and the horse (Negrinho do Pastoreio, without retelling the harm), and the girl of the woods (Comadre Fulozinha). Classics adds the little key (Alice), the quiet street and the night train (the manner of Holmes, not a case), and four original scenes: the strange bird, the open window, two friends, and the dark woods.

## Appendix A: draft `AGENTS.md` for Hey English

Adapted one-for-one from Frank Korean's rules.

```markdown
# Hey English

Use an ear-first pronunciation style in lessons and vocabulary popups. Prefer a
short sound hint written for Portuguese readers, such as **háus** for **house**.
Pair hints with spoken English and in-page audio. Forms with endings should have
a hint for the form the learner clicked (**asked**, not **ask**). Never add a
vowel after a final consonant in a hint. Keep hints visibly approximate and use
the same legend throughout the site. Keep synthesized speech at the slower study
pace and leave a short pause after the last sound.

Open external references inside an in-page iframe dialog. When a publisher
blocks framing, use a clearly credited embeddable companion on the same topic
where available. Keep the original source available in the same tab. Lesson and
story navigation use ordinary links.

End each story with a short cultural or reading note. Link the source and label
interpretations or regional versions clearly.

Give each popup headword two or three short examples with PT-BR meanings. Give
each lesson or popup example an ear-first reading and in-page audio for the full
phrase. Prefer common phrases and check that the examples match the sense taught
in the lesson or story.

Use recall cards for short prompts learners can answer aloud. Put the spoken
English answer first when the card opens, with an ear-first hint and in-page
audio.

Every word must resolve to a lexicon sense. Never invent an inline gloss that is
not in `data/lexicon.yaml`. Keep each story inside its CEFR band's vocabulary.
Write original retellings; never copy a copyrighted graded reader.
```

## Appendix B: first-week checklist

1. Answer the open questions in section 10.
2. Run the TTS bake-off and pick a voice.
3. Prototype ear-spelling for 100 words and review them with a native reader.
4. Create the `frank-english` repo from the Phase 1 file list.
5. Land the placeholder site on Pages.
