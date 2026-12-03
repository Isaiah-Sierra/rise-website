---
name: rise-site-series
description: >-
  Swap the "Current series" band on the risechurchtx.com homepage when a new
  sermon series starts: title, tagline, blurb, dates, art, colours, links, and
  when the band shows and expires. Explains what needs this repo and
  the publisher versus what can be done in the Squarespace UI. Use for "change
  the current series to X", "new series starts Sunday", "put the new series
  art on the website", "the homepage still shows Making Change".
---

# Rise site: current series

The band lives on the homepage, a **code page**. It is driven by one file in the
this repo, `home/current-series.json`, and
built into the Welcome page's Page Header Code Injection by `home/build.py`.
There is **no UI-only way** to change it: editing the hidden native sections does
nothing.

The band dates itself in the visitor's browser (America/Chicago):
- before `start`: eyebrow says "New series";
- `start` to `end`: "Current series";
- after `end`: it swaps to `fallback` ("Every series, any time" linking to
  `/past-message-series`), or hides if `fallback` is `"hide"`. A late swap never
  shows a stale series.

## Inputs to get from the requester

| Field | Example (Making Change) |
|---|---|
| title | Making Change |
| tagline | A different way to live |
| blurb, 1 to 2 sentences | Your wallet reveals what you trust... |
| dates (display text) | Sundays, November 8 to 22 |
| start, end (YYYY-MM-DD, Central; end = last day it shows) | 2026-11-08, 2026-11-29 |
| url (series page or `/past-message-series`) | /making-change |
| cta_label + cta_url, watch_label + watch_url | optional |
| art: approved series graphic, 16:9 or wider, 1500 px+ | from the creative team's series kit |
| image_alt | Making Change: A different way to live |
| theme colours (bg, ink, word, accent, accentOn) or "use Rise colours" | optional |

Approved art only: the series graphic must be the one the pastor approved.

## Steps

**A. Art (Claude in Chrome)**
1. Upload the art via **rise-site-images**; record its URL in the ticket.

**B. Band (the creative director, in this repo)**
1. `git pull` this repo so you start from the latest version.
2. Copy the current `home/current-series.json` into the ticket (before value).
3. Edit `home/current-series.json` with the ticket values. `image` is the
   Squarespace URL or a key under `out` in `assets/urls.json`. Delete `theme` to use
   Rise colours.
4. Build: `python home/build.py`. It fails loudly on
   a bad date, a non-Squarespace image, or a link that is not a live slug. Paste the
   output into the ticket.
5. Open `home/preview.html` locally at desktop and 390 px; screenshot both into the
   ticket. the creative director approves.
6. Publish `home/inject.html` into Pages > Welcome > Settings > Advanced > Page
   Header Code Injection (the manual paste in rise-site-page-text, or `home/upload.py`).
   The existing box must contain `rise-home`; if it does not, stop and escalate.
7. `git commit --only` the json and built files, and push.

## Guardrails

- Never edit `home/inject.html` by hand; edit the json and rebuild.
- Do not shorten `end` to "today" to force a swap; set the new series instead.
- If the next series is unknown, leave it: the band falls back by itself.

## Verify (done means all PASS)

| Check | How |
|---|---|
| Build passed | build.py output pasted, no FAIL |
| Band text | live `/` shows the new title, tagline, dates |
| Art | loads from `static1.squarespace.com` or `images.squarespace-cdn.com`, not vercel.app |
| Links | CTA and watch buttons open the right pages |
| Phone | 390 px: no sideways scroll, title not split mid-word |
| Rest of homepage | events strip, latest message, footer unchanged |
| QA | rise-site-qa on `/` |

Current values and field rules: `references/series-reference.md`.
