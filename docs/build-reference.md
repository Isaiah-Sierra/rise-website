# Build reference: risechurchtx.com (Squarespace 7.1)

All commands run from the repo root.

**Source of truth: the live church site.** Since 2026-11-25 every page builds only from the frozen copies in this repo.
The Vercel redesign (rise-site-sage.vercel.app, `apps/rise-site`) is reference only. No build reads it.

## Where each page's source lives

| Page | Edit this | Build | Output for the publisher |
|---|---|---|---|
| Home `/` | `home/source-vercel.html` (markup), `home/current-series.json` (series band) | `python -I home/build.py` | `home/inject.html` -> Welcome page, Page Header Code Injection |
| **Page-system pages** (have a `page.yaml`: about, contact, give, groups, help, missions, next-steps, past-message-series, planyourvisit, risekids, series, witness, youth, christmas-2026). New series and campaign pages are made this way. | `pages/<folder>/page.yaml` | `python -I pages/build_spec.py <folder>` (`--draft` previews before images are uploaded) | `pages/<folder>/inject.html` -> that page, Page Header Code Injection |
| Legacy inner pages (no `page.yaml`; `build_page.py` refuses a page that has one) | `pages/_src/<route>.html` (`visit`, `watch`, `groups`, `next-steps`, `give`, `kids`, `youth`, `about`, `outreach`, `help`, `contact`) | `python -I pages/build_page.py [route ...]` | `pages/<slug>/inject.html` -> that page, Page Header Code Injection |
| Shared CSS (home + pages) | `pages/_src/site.css`, `home/source-vercel.css` | (rebuild both) | (inside each inject) |
| Sermon list `/past-message-series` | `pages/past-message-series/sermons.json` | `python -I pages/build_page.py watch` (`--sermons` adds new YouTube uploads) | `pages/past-message-series/inject.html` |
| Site header (every page) | `site/build_header.py` | `python -I site/build_header.py` | `site/site-header.html` -> Code Injection > Header, `RISE-HEADER` block |
| Native-page theme (every page) | `site/native-theme.css` | none | Code Injection > Header, `RISE-THEME` block (`site/upload_theme.py`) |
| Contact pop-up `/contact-form` + modal | `site/contact_form.py` (inboxes, reasons, block ids) | `python -I site/contact_form.py`, then `python -I site/build_header.py` | `pages/contact-form/inject.html` -> /contact-form Page Header Code Injection; the modal ships inside `site/site-header.html` |
| Making Change `/making-change` | `making-change/build.py` (layout + copy fixes); the page itself is a native Code Block | `python -I making-change/build.py` | `making-change/inject.html` -> Making Change, Page Header Code Injection |

Shared pieces (footer, link map, live event slugs, brand icons) live in `home/build.py` and are imported by the others.

## How to edit a page

1. **Edit the source.** Change the copy in the HTML file from the table. Only `<main>` and the footer's closing call to
   action are read. Keep the existing Tailwind classes; a class missing from `site.css` is printed as `classes-not-in-css`.
   No em dashes (the build fails on one).
2. **Rebuild.** Run the build from the table. It fails loudly on: an em dash, a relative image, an internal link that is
   not a live slug (`LINKS`, `ANCHOR_LINKS`, `LIVE_EVENTS` in `home/build.py`), a changed or dropped external link, or
   Give links that are not byte-identical to the two Pushpay URLs (`GIVE_URLS` in `pages/build_page.py`).
3. **QA.** Screenshot at 1440 and a true 390 with a hidden headless Chrome on its own temp profile:
   `python -I pages/qa.py <slug>` (inner pages) or `node site/cdp_shot.mjs <profileDir> <jobs.json>`. Check no sideways
   scroll (`scrollWidth` equals the width), links answer 200, and the page reads the same with JavaScript off (the copy
   is literal HTML in the injection, see `seo/crawlable-text.md`).
4. **Hand to the publisher.** Open the `inject.html` and paste it over the page's Page Header Code
   Injection in your own logged-in Squarespace session. Copy the old contents into the ticket first.

## Rules

- `--fetch` refuses. `python -I pages/build_page.py --fetch --from-vercel` re-imports `_src/` from Vercel and discards
  every edit made since the freeze; review `git diff pages/_src/` before building if you ever do it.
- Copy on the site must be sourced: the requester in writing, an approved graphic, or the old
  site (the site admin holds the 2026-11-24 backup). Numbers, prices, dates, places, names, phone numbers and program formats included.
- Images: Squarespace-hosted URLs from `assets/urls.json` only. An image not uploaded yet sits in `assets/pending/` and
  builds as a `{{rise-asset:<name>}}` token (`pages/needs-upload.txt`).
- Site header and homepage go out together: the header drops its spacer on `/` and the homepage hero pads itself instead.
