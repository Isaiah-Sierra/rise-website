---
name: rise-site-qa
description: >-
  Post-change QA for risechurchtx.com: desktop and 390 px phone screenshots,
  link check, Give links byte-identical and click-tested, header and mobile
  menu working, no "Test site" text, tracking tags still present, no sideways
  scroll. Returns PASS / MISS per check with evidence. Run after EVERY website
  change and whenever someone asks "is the site OK", "check the website",
  "did that change break anything", "QA the page".
---

# Rise site: QA

Run on the live URL after the change is saved (and on the draft preview first, for
events). Look at the real page in a browser; a build passing is not QA.

## Inputs

- The changed URL(s), plus `/` (the homepage pulls events and the series band, so it
  is checked after almost every change).
- The ticket with its before screenshots.

## Checks

| # | Check | How | PASS when |
|---|---|---|---|
| 1 | Desktop render | open at about 1440 px wide, full-page screenshot | matches the request; nothing else moved vs before |
| 2 | Phone render | 390 px wide (Chrome DevTools device toolbar, or resize the window) | readable, no text cut, "RISE" not split, no sideways scroll |
| 3 | Header + menu | on desktop: nav shows Visit, Watch, Groups, Events, Next steps, Give; on 390: hamburger opens the menu and every item navigates | all work |
| 4 | Changed links | click every link that was added or changed | each loads, 200, right page |
| 5 | Give links | on `/give` (and any page that links to giving) read the `href`s | exactly `https://pushpay.com/g/risechurchtx` and `https://pushpay.com/c/eeb5dc50f63743498ce7352361caac47/N32MT7AXP0FKn6KndVoZ9A`; click each, Rise Pushpay page opens |
| 6 | No test text | search page text | no "Test site", "rise-site-sage", "Ask Rise", "lorem", `{{rise-asset:` |
| 7 | Images | every image on the changed area loads | no broken image, none served from vercel.app |
| 8 | Tracking tags | page source (Ctrl+U) | contains `fbq('init', '25864446909893545')`, `G-TB6KRTSNG7`, `AW-789422697`, and `js.churchcenter.com` |
| 9 | Homepage strip | `/` "Coming up" | 3 next events with correct Central dates (or the empty message) |
| 10 | Footer | bottom of page; page lint L4 | one footer, not two (native footer hidden on code pages) |
| 11 | Em dashes | search the changed text for the long dash; page lint L13 | none |
| 12 | Page lint | `python -I qa/lint_page.py <slug or url>` (this repo; live http(s) URLs only) | no FAIL; WARNs listed in the ticket with a reason |

Claude in Chrome: read text and `href`s with the page-reading tools rather than
guessing from a screenshot. Screenshot both widths into the ticket.

Repo extras (the creative director's local setup):
- `python pages/qa.py <slug>` for code pages
  (sage vs ours at 1440 and 390, `scrollWidth` in `qa/metrics.json` must equal the
  width).
- Link check: TODO, the audit's `linkcheck.py` is not in this repo yet; move it
  into the repo so it can be re-run (`python -I linkcheck.py <outdir>`; target:
  broken 0 apart from the Facebook false positive, 0 chains over 1 hop, 0 missing
  anchors).

## Report format

```
QA <url> <YYYY-MM-DD HH:MM CT>
1 Desktop render   PASS  (screenshot: ...)
2 Phone render     PASS
...
5 Give links       PASS  hrefs: <exact values>
8 Tracking tags    PASS
Verdict: PASS | MISS (<which>, what was done)
```

A MISS is not hidden: write what failed and either fix it (then re-run every check)
or put the "before" value back. Still broken after that one rollback: escalate to
the site admin with the ticket.

## Guardrails

- QA reads; it does not edit. A fix goes back through the right skill.
- Do not close or reload the creative director's other tabs. Open the site in a new tab.
- Facebook links answer 400 to scripts; check them by clicking, not by status code.

Details: `references/qa-reference.md`.
