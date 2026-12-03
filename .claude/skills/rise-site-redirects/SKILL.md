---
name: rise-site-redirects
description: >-
  Add or fix a redirect on risechurchtx.com in Squarespace URL Mappings, always
  with a full https://www.risechurchtx.com/... destination so it is one hop.
  Use for "make risechurchtx.com/christmas go to the Christmas Eve event", "the
  old /easter link is broken", "this printed QR code points at an old page",
  "we renamed a page", "short link for the invite", "redirect loop".
---

# Rise site: redirects (URL Mappings)

Squarespace answers a **relative** destination with `301 http://www...` then a
second `301` to https: two hops, slower, and worse for search. Every destination is
written as an absolute https URL.

Format, one per line:

```
/old-path -> https://www.risechurchtx.com/new-path 301
```

Use `301` (permanent) for retired or renamed pages, `302` (temporary) for seasonal
short links that will point somewhere else next year (`/christmas`, `/easter`).

## Inputs

- The short or old path (lowercase, leading slash, no trailing slash, no domain).
- The destination, opened once to prove it loads 200.
- Permanent or seasonal.
- A ticket. Note any printed material pointing at the path: that path must then
  never be reused for something else.

Routine (the creative director): adding or fixing a handful of lines. **Escalate to the site admin**: more
than about 5 lines at once, bulk edits to existing series mappings, or removing a
mapping.

## Steps (Claude in Chrome, the creative director logged in)

1. Test the path live first: open `https://www.risechurchtx.com/<path>` and note
   where it lands (ticket: "before").
2. Open https://risechurchtx.squarespace.com/config/settings/developer-tools/url-mappings.
3. **Copy the whole box into the ticket** before changing anything (Ctrl+A, Ctrl+C
   inside the editor, or read it). The box has no history. 113 lines on 2026-11-25.
4. Search the box for the path. If it exists, edit that line; never add a second line
   for the same path (the first match wins and the second silently does nothing).
5. Add or edit the line in the format above. Keep lines grouped as they are; add new
   ones at the top. Do not touch other lines.
6. Click **Save**.
7. Test in a private window (cached redirects lie):
   `https://www.risechurchtx.com/<path>` lands on the destination in **one** hop.

## Rules

- Destination is a full `https://www.risechurchtx.com/...` URL, or a full external
  URL (YouTube playlist, Church Center). Never relative, never `http://`.
- Never map a path that is a live page's own slug: the page wins and the mapping is
  dead weight, or worse, it hides the page later.
- Never point a mapping at another mapped path (chain). Point at the final page.
- No loops: destination must not map back.
- External registration links die after the event (`/teamnight` pointed at a 404
  Church Center registration). Point seasonal paths at the Squarespace event page
  instead, which can link to registration.
- Old URLs are never just dropped: a retired page gets a mapping.

## Verify (done means all PASS)

| Check | How |
|---|---|
| Before saved | full box text in the ticket |
| One hop | path returns one 301/302 straight to the destination, final 200 (`curl -sI` or a browser network tab) |
| Destination right | the landed page is the intended one |
| Nothing else changed | box diff vs before shows only your line(s) |
| No duplicates | the path appears once in the box |

Current mappings, known fixes still pending: `references/redirects-reference.md`.
