---
name: rise-site-page-text
description: >-
  Change words, links, buttons or photos on a risechurchtx.com page. For a
  code page (home, Visit, Watch, Groups, Next steps, Give, Kids, Youth, About,
  Outreach, Help, Contact) it edits the frozen source in this repo,
  rebuilds and re-pastes that page's Page Header Code Injection. For a native
  page (Start with Jesus, Baptism, New Family Dinner, Leadership, Beliefs,
  Values, FORWARD) it edits in the Squarespace editor. Use for "fix the typo
  on the kids page", "change the youth night day", "swap the link on Groups",
  "change the photo on About".
---

# Rise site: page text, links and images

Owner: the creative director. She approves her own routine edits. First look up the page in
`rise-site/references/site-map.md`. Code or native decides everything below.

**Never redeploy or edit the Vercel redesign** (rise-site-sage.vercel.app) to change
the church site. It is a reference example only.

## Inputs

- Page URL, the exact current text (or a screenshot), the exact new text.
- For a link: the new URL, opened once to prove it loads.
- For a photo: the image, uploaded with rise-site-images first.
- A ticket from rise-site-request-intake.

## Native page (Squarespace editor, Claude in Chrome)

1. Open the live page, screenshot the area (before).
2. Open https://risechurchtx.squarespace.com/config/pages, click the page, then
   **Edit** (top left of the preview).
3. Click into the block and change only the requested words or link. For a button:
   click it, the pencil, then edit the label and link.
4. Copy the old text into the ticket before changing it.
5. **Save** (top left). On 7.1, Save publishes. Then **Exit**.
6. Check the live page (not the editor) on desktop and 390 px.

Do not change Site Styles, fonts, colours or section backgrounds: the RISE-THEME
block restyles native pages, and editor style changes fight it.

## Code page (the creative director, in this repo)

The visible words are frozen source in the repo. **Frozen-source path: TODO** until
the builder lands it (expected `pages/<slug>/_src/`
or similar; today's snapshot is `pages/_src/<route>.html`). Built output is
`pages/<slug>/inject.html`; the homepage is `home/` (see the reference file).

1. `git pull` so you start from the latest version.
2. Edit the words or link in the page's frozen source file. Change only the
   requested text; keep the markup around it.
3. Rebuild that page, **without `--fetch`** (`--fetch` re-downloads from Vercel and
   overwrites the frozen source):
   `python pages/build_page.py <slug>`
   Homepage: `python home/build.py`.
   The build fails on em dashes, relative image paths, links that are not live slugs,
   and any external link that changed (Give links included). Paste the output into
   the ticket.
4. `python pages/qa.py <slug>`; look at
   `pages/<slug>/qa/compare-1440.png` and `compare-390.png`.
5. Publish into Pages > `<page>` > Settings (gear) > Advanced > Page Header Code
   Injection. Either the publisher script (`pages/upload_page.py`, see the
   reference file) or a manual paste:
   a. open the gear, Advanced; confirm the URL slug field equals the slug (some
      titles appear twice in the panel);
   b. click into the box, Ctrl+A, Ctrl+C, paste into the ticket as "before";
   c. confirm "before" contains `rise-page` (or `rise-home`); if not, stop and
      escalate;
   d. open `inject.html` in a text editor, Ctrl+A, Ctrl+C; back in the box Ctrl+A,
      Ctrl+V; **Save**.
6. Run rise-site-qa on the live page.
7. `git commit --only <changed files>` and push.

## Escalate to the site admin instead

- Any Give or Pushpay link, or anything on `/give` and `/forward` near them.
- Site-wide facts: service times, address, menu, header, footer. They live in
  `site/build_header.py` and every code page, inside the RISE-HEADER markers.
- Removing a section, page or block.
- The page is broken after one rollback.

## Guardrails

- Never edit the hidden native sections of a code page; nobody sees them.
- Never hand-edit `inject.html`; edit the source and rebuild.
- No em dashes; Rise style for times: `8:00, 9:30 & 11:15 a.m.`

## Verify (done means all PASS)

| Check | How |
|---|---|
| New text live | live URL shows it, desktop and 390 px |
| Old text gone | search the page for the old phrase |
| Links | every changed link clicked, loads 200 |
| Give | untouched: both Pushpay links byte-identical |
| Rest of page | header, footer, other sections unchanged vs before shot |
| Repo | source + built files committed |
| QA | rise-site-qa on the page |

Paths and selectors: `references/page-text-reference.md`.
