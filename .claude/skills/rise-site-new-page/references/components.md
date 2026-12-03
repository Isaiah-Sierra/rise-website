# Page-system components

Source of truth: `pages/components.py` (the
`need()` call in each component lists its required and optional inputs; the build
refuses anything else). Spec: `docs/page-system-design.md`.

## Shared rules

| Rule | Value |
|---|---|
| Content width | `max-w-7xl`, 20px phone / 32px desktop gutters |
| Photo radius | 8px; the closing photo is a full rectangle (0) |
| Slots | landscape 3:2, portrait 3:4, wide 16:9 (art only); 15% crop max, 0% on `has_text` art |
| H1 | text hero 136px desktop / 40px phone; photo, art and plate heroes 89px / 40px |
| H2 | with an eyebrow: 48px split-row; without: 72px full-width (the build picks it from whether you give an eyebrow) |
| Buttons | 44px pills, at most 2 per group; a primary label + href at most twice per page, closing included |
| Section spacing | hero 64/56 phone, 96/80 desktop; every other section 64 phone / 96 desktop |
| Every section | may take `tone` (see Themes) and `id` (lowercase, digits, hyphens; the `#anchor` for in-page links) |
| A hero | must be the first section |

### Buttons

A list of 1 to 2: `{primary: <label>, href: ...}` or `ghost`, `light`, `dark` (bands).
Optional `new_tab: true` and `icon:` (`instagram`, `facebook`, `youtube`, `cal`, `pin`,
`heart`, `clock`, `dl`, `msg`, `copy`). External links open in a new tab automatically.

### Hrefs

`/slug` (must be a live slug), `#id` (must exist on the page), `https:`, `tel:`,
`mailto:`, `sms:`, or `maps` (the church's Google Maps link).

### Copy

Plain text. The build escapes it, then applies house style (RISE in caps, `8a` times)
and refuses em dashes. Two inline marks:

| Mark | Renders |
|---|---|
| `[label](href)` | a text link (same href rules; external opens in a new tab) |
| `**text**` | bold |

Values: `{times}` (from a top-level `times:` list, joined "3p, 4:15p & 5:30p") and
`{url}` (the page URL), plus anything under top-level `values:`.

## Themes and tones

`theme:` in page.yaml (default `rise`). Adjacent sections must use different tones.

| Theme | Tones | Use |
|---|---|---|
| `rise` | `ink` (base), `ink2` (subtle), `navy`, `crimson`, `bone` (light) | every Sunday and ministry page |
| `nativity` | `night` (base), `dusk`, `parchment` (light) | Christmas Eve 2026 (the creative director's art) |
| `witness` | `ink` (base), `ink2`, `navy` | the WITNESS Advent series page /witness (2026-11-28): the site's own tones and type, series accent gold #F3D27A |

A new event palette is a new theme: a system change, escalate.

## Components

| Component | Required | Optional | Notes |
|---|---|---|---|
| `hero.text` | `h1`, `lead` | `eyebrow`, `buttons`, `links`, `note` | no photo; `links` = up to 6 in-page pills `{text, href: '#id'}` |
| `hero.photo` | `h1`, `lead`, `photo` | `eyebrow`, `buttons`, `links`, `note`, `alt` | photo in a 3:2 slot at every width |
| `hero.keyart` | `art`, `h1`, `lead` | `eyebrow`, `buttons`, `h1_visible` | 16:9 titled art full-bleed, never cropped, text under it; H1 visually hidden unless `h1_visible: true`; art must be `has_text` |
| `hero.plate` | `plate`, `h1`, `lead` | `eyebrow`, `tagline`, `buttons` | text-free 16:9 plate, live text over it from 1100px |
| `ticket` | `label`, `date`, `times`, `place`, `address` | `maps_label`, `chips` (up to 2), `note`, `comment`, `times_label` | one when/where card; times 1 to 6 in house style (`8a`, `5:30p`) |
| `facts` | `items` (2 to 3) | `h2`, `eyebrow` | item `{label, value, line?, rows?: [[label, value]], link?: {text, href}, style?: big\|place}`; cards crimson, navy, ink |
| `list` | `h2`, `items` (2 to 8) | `lead`, `note` | item `{title, text}`; two columns from 768px |
| `steps` | `items` (2 to 6) | `h2`, `lead`, `eyebrow` | item `{title, text?, body?, bullets?, quote?, cite?, note?, buttons?, id?, label?}`; short items are numbered cards; items with body, bullets, quote, note or buttons become rows (number as eyebrow over a 48px H2) |
| `cards` | `items` (2 to 12) | `h2`, `eyebrow`, `lead`, `cols` (2, 3, 4), `note`, `photos` (2 to 3 `{photo, caption, alt}`) | item `{title, eyebrow?, meta?, text?, links?: [{text, href, line?}], more?: {summary, links}, photo?, href?, id?, alt?}`; `href` makes the whole card a link |
| `band` | `h2` | `eyebrow`, `body` (text or list), `bullets`, `quote`, `cite`, `note`, `buttons`, `actions` (up to 6 pill links, e.g. `tel:`), `side` | a text callout; `side` is a second column with the same fields (needs `h2`) |
| `split` | `eyebrow`, `h2`, `body`, `photo` | `buttons`, `side` (left/right), `bullets`, `quote`, `cite`, `note`, `caption`, `alt` | one idea, one 3:2 photo |
| `split.portrait` | as `split` | as `split` | 3:4 photo (2:3 and 4:5 photos fit), narrower photo column |
| `gallery` | `h2`, `photos` (3 to 5) | `lead` | names only: lead + up to 4, all 3:2; or exactly 3 `{photo, caption}` as one captioned row |
| `faq` | `h2`, `items` (1 to 7) | `lead`, `eyebrow` | item `{q, a, ref?}` (`ref`: a small line, e.g. scriptures) |
| `invite` | `h2`, `body`, `message`, `graphics` (1 to 3) | `text_label`, `copy_label` | text-a-friend (sms + copy) plus share graphics tagged `role: share`; each label names the format, "Download square (1080x1080)" |
| `sermons` | none | none | the Watch page body (latest message, search, past series) from `pages/past-message-series/sermons.json` |
| `html` | `markup`, `why` | | escape hatch; still linted; two on one page means a missing component |

## Closing (required, top-level `closing:`)

| Field | Required | Rule |
|---|---|---|
| `title` | yes | "See you Sunday" only on `topic: sunday` pages |
| `line` | yes | one or two sentences, house-style times, ending "We can't wait to see you!" |
| `buttons` | yes, 1 to 2 | counts toward the twice-per-page primary limit |
| `photo` | yes | 3:2, tagged with the page topic, not used elsewhere on the page; `rise-lobby-hug.jpg` only on `topic: sunday` |
| `note` | no | one extra paragraph (the "New to RISE?" text) |
| `visit_label` | no | the footer's first column heading; "Sundays" on pages that are not about Sunday morning |

The closing renders the three-column footer too (Visit, Explore with "Local & Global
Outreach", Connect).
