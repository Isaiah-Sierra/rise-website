---
name: rise-site-new-page
description: >-
  Build a new page on risechurchtx.com, or rebuild an existing code page, from
  a page.yaml spec and the page-system components: pick components, pick
  topic-matched photos from the tag manifest, write the spec, build, lint the
  preview, hand the injection to the publisher, lint the live URL. The page
  comes out consistent by construction (one stylesheet, set spacing, radius,
  type and closing). Use for "make a page for Easter", "we need an event
  landing page", "a page for the new ministry", "rebuild the youth page",
  "seasonal page", "unlisted preview page".
---

# Rise site: new page (page system)

Owner: the creative director. A page is data: one `page.yaml`. The components in this repo
(`pages/components.py`) hold every bit of markup, CSS,
spacing, radius and type. You never write CSS for a page.

All paths below are inside this repo; run commands from the repo root.
Spec: `docs/page-system-design.md` (sections 4 to 8, 14, 15).

## Inputs

- A ticket from **rise-site-request-intake**: topic, slug, listed or unlisted, the one
  action the page asks for, and every fact (dates, times, place, cost) with its source.
- Approved art or photos. Anything not yet on Squarespace goes through
  **rise-site-images** first, with its `assets/tags.json` entry.

## Steps

1. **Intake.** Confirm the facts are sourced. No invented times, prices, places or
   promises. A fact nobody gave you stays out of the page.
2. **Pick components** from `references/components.md`:
   - Hero by what art exists: approved key art with its title baked in, `hero.keyart`;
     a text-free art plate, `hero.plate`; a landscape photo of the subject,
     `hero.photo`; nothing strong, `hero.text`.
   - One `ticket` or one `facts` block for when and where, never both, and no fact
     more than twice above the fold.
   - Adjacent sections alternate tones (the build refuses two in a row).
   - The `closing` is always there.
3. **Pick photos** by `topic` and `subject` from `assets/tags.json`.
   Each photo must fit its slot ratio (3:2 landscape, 3:4 portrait, 16:9 art; 15%
   crop at most, 0% on art with baked-in text), appear once on the page, and not be
   inside a graphic already on the page (`contains`). The closing photo must carry the
   page topic.
4. **Write** `pages/<folder>/page.yaml` (format and two
   worked examples: `references/page-yaml.md`). A brand-new slug must be added to
   `qa/pages.json` with its topic.
5. **Build** (static lint first, then `inject.html` and `preview.html`):
   ```
   python -I pages/build_spec.py <folder-or-slug>
   ```
   Images not uploaded yet: add `--draft` for a local preview only. A `FAIL:` line names
   the field to change; fix the spec, never the components.
6. **QA the preview.** The lint takes http(s) URLs only, so serve the folder locally,
   lint, then stop the server:
   ```
   python -m http.server <free port> --bind 127.0.0.1 --directory ops/website-strategy/squarespace
   python -I qa/lint_page.py http://127.0.0.1:<port>/pages/<folder>/preview.html --topic <topic>
   ```
   No FAIL. Every WARN goes in the ticket with a reason. Look at the preview at 1440
   and 390 yourself. Stop the server (Ctrl+C, or end its process) when done.
7. **Publish.** Copy the page's current Page Header Code Injection into the ticket
   (the "before"), then paste `pages/<folder>/inject.html` into Page settings >
   Advanced > Page Header Code Injection and Save. Unlisted pages also stay out of the
   navigation and carry `noindex: true`.
8. **Lint live** and paste the scorecard into the ticket:
   ```
   python -I qa/lint_page.py <slug>
   ```
   Then run **rise-site-qa**. A FAIL live: paste the "before" back and re-check.

## Guardrails

- Never edit `components.py` tokens, CSS or themes from a page request. That is a
  system change: escalate to the site admin.
- One `html` section is the escape hatch (it still has to pass the lint, and its `why`
  goes in the ticket). A second `html` section means a component is missing: ticket it.
- No page-level CSS, no inline styles in copy.
- Copy rules: RISE in caps, times `8a, 9:30a & 11:15a` and `5p-6:30p`, no em dashes,
  no staff names except Pastor Aaron unless the ticket sources them.
- Give links are never written by hand; the Give page build checks them byte for byte.
- Do not link an unlisted preview page from anywhere until it is approved to go live.

## Done looks like

The ticket has the spec path, the build output, the preview lint (PASS or WARN with
reasons), the live lint scorecard, the rise-site-qa result and the live URL.
