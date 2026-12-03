# Page text reference

## Slug to source

Frozen source path: **TODO** until the builder lands it (expected
`pages/<slug>/_src/` or similar). Today's snapshot of each page is
`pages/_src/<route>.html`. The redesign (`apps/rise-site`, rise-site-sage.vercel.app)
is reference only: never edit or redeploy it to change the church site.

| Build name (route) | Live slug | Frozen source (today) | Built output |
|---|---|---|---|
| `visit` | `planyourvisit` | `pages/_src/visit.html` | `pages/planyourvisit/inject.html` |
| `watch` | `past-message-series` | `pages/_src/watch.html` + `sermons.json` | `pages/past-message-series/inject.html` |
| `groups` | `groups` | `pages/_src/groups.html` | `pages/groups/inject.html` |
| `next-steps` | `next-steps` | `pages/_src/next-steps.html` | `pages/next-steps/inject.html` |
| `give` | `give` | `pages/_src/give.html` | `pages/give/inject.html` |
| `kids` | `risekids` | `pages/_src/kids.html` | `pages/risekids/inject.html` |
| `youth` | `youth` | `pages/_src/youth.html` | `pages/youth/inject.html` |
| `about` | `about` | `pages/_src/about.html` | `pages/about/inject.html` |
| `outreach` | `missions` | `pages/_src/outreach.html` | `pages/missions/inject.html` |
| `help` | `help` | `pages/_src/help.html` | `pages/help/inject.html` |
| `contact` | `contact` | `pages/_src/contact.html` | `pages/contact/inject.html` |
| `/` | `/` (Welcome) | `home/source-vercel.html` (TODO: frozen name) | `home/inject.html` |
| n/a | `making-change` | Code Block on the page | `making-change/inject.html` (frame only) |

All built paths are relative to this repo's root.

## Build commands

```
python pages/build_page.py <route-or-slug>    # never --fetch
python pages/build_page.py --strict     # final check: no pending images
python home/build.py
python pages/qa.py <slug>
```

## Publisher script

`pages/upload_page.py <slug> "<Page title>" <out.js> <targetId>` writes a CDP command
for `cdp-session.mjs` against a logged-in Chrome tab on `/config/pages`. TODO: package
`cdp-session.mjs` into the repo for the creative director's machine; until then use the manual paste.

## What the build checks (fails the build)

- `/_next/` leftovers, "Ask Rise" chat, em dashes, "Test site" banner.
- Relative image paths.
- Internal links that are not live slugs (`LINKS` / `ANCHOR_LINKS` in `home/build.py`).
- Any external `https:`, `tel:` or `mailto:` link that changed or dropped vs the source.
- Give page: Pushpay links must equal `lib/site.ts` `give` and `forward`.

## Squarespace UI path

| Action | Path |
|---|---|
| Pages panel | https://risechurchtx.squarespace.com/config/pages |
| Page settings | hover the page, gear icon (`button[aria-label="Page settings <Title>"]`) |
| Injection box | Page settings > **Advanced** tab > Page Header Code Injection (CodeMirror editor) |
| Save | the dialog's **Save** button |
| Native edit | click the page, **Edit**, change block, **Save**, **Exit** |

Safety marker for code pages: the existing injection must contain `rise-page`
(inner pages) or `rise-home` (homepage). Anything else in that box: stop and escalate to the site admin.

## Anchors

Homepage links to Next Steps go to separate pages, not anchors:
`/start-with-jesus`, `/waterbaptism`, `/new`, `/next-steps`.
