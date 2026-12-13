# Hey English design

Hey English looks like an American schoolhouse reader: cream paper, three
inks, and plain speech. The direction comes from American print and public
design: WPA posters, which got their look from three or four flat inks;
Americana signage and awnings; school notebooks; and the U.S. Web Design
System, whose Public Sans grew out of Franklin Gothic. The site is its own
brand and does not copy Frank Korean's green, serif-italic look.

## Color

Three inks on paper. Do not add a fourth.

| Token | Value | Use |
| --- | --- | --- |
| `--paper` | `#f7f1e3` | Page |
| `--white` | `#fffcf5` | Cards, dialogs |
| `--ink` | `#14213d` | Text, headings |
| `--muted` | `#474f68` | Secondary text |
| `--blue` | `#1f3b73` | Links, buttons, brand mark, rules |
| `--red` | `#b22234` | Eyebrows, emphasis, saved-word underline, awning stripe |
| `--gold` | `#e0a526` | Button shadow, hero sun and stars |
| `--highlight` | `#fbe7a6` | Saved words and the matched word in examples (the school highlighter) |
| `--tint` | `#e2e7f1` | Hover and picture backgrounds |
| `--rule` | `#d6cbb2` | Hairlines (kraft paper) |

Blue and red come from the flag, warmed to sit on cream. Every text pair
passes WCAG AA on its background.

## Type

Besley sets display headings. It is a free Clarendon-style slab serif, the
face of 19th-century American posters and dictionaries. Public Sans sets
Portuguese, English, and navigation. It is a free sans-serif derived from
Libre Franklin, the American gothic. Both are SIL OFL and self-hosted in
`static/fonts/`.

Start body copy at 19 px. Set story text between 24 and 32 px with generous
leading and short paragraphs. Keep the reading measure around 65 characters.

## Shape

Square-cornered like printed cards (`--radius: 0.3rem`). Raised parts, such
as the primary button, the brand mark, dialogs and hovered cards, carry a hard
offset shadow instead of a blur, like a second ink pass slightly off register.
A red and cream awning stripe closes the masthead. Placeholder artwork uses
flat shapes in the three inks.

## Layout

Use an asymmetric illustrated home page, a clear lesson sequence, compact
tables with generous cells, and alternating picture-book spreads. On mobile,
stack artwork and text in reading order. Preserve visible keyboard focus and
room around controls. Teacher emphasis uses bold type, and saved vocabulary
gets the gold highlighter with a red underline. Restrict motion to brief
control feedback.
