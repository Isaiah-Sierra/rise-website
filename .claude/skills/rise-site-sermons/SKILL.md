---
name: rise-site-sermons
description: >-
  Weekly sermon refresh for risechurchtx.com: what updates by itself (homepage
  latest message, YouTube playlist, podcast feed) and what does not (the Watch
  page message list at /past-message-series, rebuilt with
  build_page.py --sermons). Holds the YouTube playlist, channel, Apple and
  Spotify facts. Use for "add this Sunday's message", "the Watch page is
  missing last week", "where do sermons come from", "the podcast link is
  wrong", "fix the series playlist link".
---

# Rise site: sermons

## What updates by itself

| Where | Source | Weekly edit? |
|---|---|---|
| Homepage "latest message" | YouTube playlist embed `PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9` | No. Upload to the playlist and it shows. |
| Watch page video player | Same playlist embed | No |
| Podcast apps | Apple and Spotify, from the podcast feed | No (the media team publishes the episode) |
| `/podcast` blog posts | Native Squarespace blog | TODO: confirm whether 2026 episodes are still posted here (live posts end 2025-12-21) |

## What does not

The Watch page (`/past-message-series`, a code page) lists every message as cards
(search, series chips, "Show more"). That list is baked in at build time from
`pages/past-message-series/sermons.json`. A new Sunday message appears in the player
right away but **not** in the card list until someone refreshes and republishes.

Series pages work the same way: a page-system page with a `messages:` section (`series: Witness`) lists
every sermons.json entry for that series, so `/witness` also needs the rebuild and republish.

Cadence: the site admin's machine runs this automatically (Mon-Fri, after the upload lands) and publishes both
pages. Do these steps by hand only when that run reports a failure, or for a sermon it skipped.

## Inputs

- Confirmation the message is on YouTube in the sermons playlist, with a title in the
  form `<Message title> | <Series name> Series` (the build splits on ` | ` to get the
  series; without it the card has no series chip).
- A ticket (routine; the creative director approves).

## Steps (the creative director, in this repo)

1. `git pull` this repo so you start from the latest version.
2. Run:
   `python pages/build_page.py past-message-series --sermons`, then
   `python -I pages/build_spec.py <series page folder>` for the series page (for example `witness`)
   It merges the playlist feed (newest ~15 uploads) with
   `apps/rise-site/content/sermons/*.json` (curated entries win), dedupes by YouTube
   id, newest first, replaces em dashes, and writes `sermons.json` and `inject.html`.
   Paste the line `sermons.json: N messages (K new from the YouTube feed)`.
3. Expect K = number of new uploads. K = 0 when a message was uploaded means the title
   or playlist is wrong: stop and fix on YouTube first.
4. Check `pages/past-message-series/preview.html` at desktop and 390 px: the newest
   card is this week's message, with the right date and series.
5. Publish `pages/past-message-series/inject.html` into the Watch page's Page Header
   Code Injection (manual paste in rise-site-page-text, or `pages/upload_page.py`; the
   existing box must contain `rise-page`).
6. `git commit --only` the changed files, and push.

## Guardrails

- Do not hand-edit `sermons.json` for a title fix; fix the YouTube title (or the
  curated json under `apps/rise-site/content/sermons/`) and rebuild.
- Never remove videos from the sermons playlist to "clean up": the homepage embed and
  25 old series redirects depend on YouTube playlists.
- Feed-only messages have no speaker line. That is expected.

## Verify (done means all PASS)

| Check | How |
|---|---|
| Build output | `K new` matches uploads; no FAIL |
| Live Watch page | newest card = this Sunday, date in Central, plays |
| Search | typing a word from the new title finds it |
| Links | Watch on YouTube, Apple Podcasts, Spotify buttons open |
| Phone | 390 px, no sideways scroll |
| QA | rise-site-qa on `/past-message-series` |

IDs and links: `references/sermons-reference.md`.
