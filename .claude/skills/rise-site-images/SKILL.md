---
name: rise-site-images
description: >-
  Get an image onto risechurchtx.com and get its permanent URL: upload through
  Squarespace Design > Custom CSS > Manage Custom Files, copy the
  static1.squarespace.com URL, and record it in the repo's
  assets/urls.json so code pages can use it. Includes image size and weight
  guidance. Use for "put this photo on the website", "upload the new series
  art", "I need a link to this image", "the image on the page is blurry or
  slow", "replace the hero photo".
---

# Rise site: images

Code pages cannot use the Squarespace image block, so every image they show is a
file hosted in **Custom Files** and referenced by URL. Native pages and events can
upload images directly in their own editor; use this skill when a code page, the
series band, or an email needs the image by URL.

Never hot-link from rise-site-sage.vercel.app, Google Drive, Canva or Dropbox. The
site must not depend on a personal account.

## Inputs

- The final image file (approved art only; for series art, pastor-approved).
- Where it will go (page and spot) and alt text: what is in the photo, one plain
  sentence, no "image of".
- A ticket if it replaces something live.

## Prepare the file

| Use | Size | Format | Weight |
|---|---|---|---|
| Full-width hero / band | 2400 px wide (1500 px minimum) | JPG, quality ~80 | under 500 KB |
| Card / half-width photo | 1200 to 1600 px wide | JPG | under 300 KB |
| Event thumbnail | 16:9, 1500 x 844 or larger | JPG | under 400 KB |
| Logo / icon with transparency | 2x display size | PNG or SVG | under 100 KB |

Name it `rise-<what>.jpg`, lowercase, hyphens, no spaces (spaces become `+` in the
URL and break copy-paste). Strip phone EXIF location data. People in photos: kids
only with the parent consent policy in force (TODO: Rise's photo consent rule).

## Upload (Claude in Chrome, the creative director logged in)

1. Open https://risechurchtx.squarespace.com/config/pages.
2. Go to **Design > Custom CSS** (7.1: Website > Website Tools > Custom CSS; TODO
   confirm label in the current UI). Click **Manage Custom Files**.
3. **Upload images or fonts**, pick the file (the creative director picks it; the file dialog is
   hers). Wait for the thumbnail.
4. Click the thumbnail: Squarespace inserts its URL into the CSS editor at the
   cursor. Copy that URL into the ticket, then **remove the inserted text** from the
   CSS editor and make sure the CSS is exactly as before. Do not Save the CSS if
   anything changed. TODO: confirm a cleaner way to read the URL on first run.
5. Open the URL in a new tab: the image must load.

## Record it (the creative director, in this repo)

Add `"rise-<what>.jpg": "<url>"` under `out` in
`assets/urls.json`, and in the same commit its entry in
`assets/tags.json`: `kind` (photo, graphic, logo),
`topic` (the pages it may close or lead: `sunday`, `kids`, `youth`, ...), `subject`
(what is in the frame), `w` and `h` (native size), `alt`; for a graphic also
`contains` (every photo or artwork inside it), `has_text`, `text` and `min_text_px`,
and `role: share` plus `set` for download versions. The page builder refuses an image
with no tag. Slot ratios and the `contains` rule: `references/images-reference.md`. Pages waiting on an image carry
the token `{{rise-asset:<name>}}` and are listed in `pages/needs-upload.txt`;
rebuild and `build_page.py --strict` must pass before publishing.

## Guardrails

- Do not delete files from Custom Files: live pages reference them by URL. Removal is
  an escalation to the site admin.
- Do not edit Custom CSS rules. Only the file manager is used here.
- Replacing an image means a new upload with a new name, then pointing the page at it.

## Verify (done means all PASS)

| Check | How |
|---|---|
| URL loads | opens in a browser, right image |
| Host | starts `https://static1.squarespace.com/static/586c2259579fb3ccd8b5cd4a/` |
| Custom CSS unchanged | CSS box text identical to before |
| Weight | file under the table limit |
| Used on page | after the page change, image loads on desktop and 390 px, not stretched |

Known URLs and the manifest: `references/images-reference.md`.
