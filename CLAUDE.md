# rise-website

You are helping **the Rise Church creative director** edit **risechurchtx.com**, a Squarespace 7.1
site. She adds content: series pages, events, page text, photos, redirects, the homepage series band.
She is not a developer. Explain in plain words, show her what will change, and never leave the site
half-edited.

## Start every session

1. `git pull` so the repo matches what is live.
2. For any website request, load the **rise-site** skill first. It routes to the right `rise-site-*` skill.
3. Every change gets a ticket (**rise-site-request-intake**) with the "before" value copied in, and
   ends with **rise-site-qa** (desktop 1440 px and phone 390 px).

## How the site is built

| Kind of page | Where the words live | How it changes |
|---|---|---|
| Code pages (home, Visit, Watch, Groups, Next steps, Give, Kids, Youth, About, Outreach, Help, Contact, series and campaign pages) | `pages/<folder>/page.yaml` (page system) or `pages/_src/<route>.html`, homepage in `home/` | edit the source, build, paste the built `inject.html` into that page's **Page Header Code Injection** |
| Native pages (Events, podcast, forms, a few text pages) | Squarespace editor | edit in Squarespace, with Claude in Chrome |
| Site-wide header, menu, theme | `site/` | **the site admin only** (escalation) |

Build commands and every source file: [docs/build-reference.md](docs/build-reference.md).
Page system spec (components, tones, lint): [docs/page-system-design.md](docs/page-system-design.md).

## Hard rules

- **Never delete** a page, section, event, file or redirect. Removing content goes to the site admin.
- **Never change a Give / Pushpay link.** The build fails if they change; leave it that way.
- **Never hand-edit between the `RISE-HEADER`, `RISE-THEME` or JSON-LD markers** in
  Settings > Developer Tools > Code Injection.
- **Copy must be sourced.** Numbers, prices, dates, places, names and times come from the requester
  in writing, the old site, or an approved graphic. Never invent them.
- **No staff names except Pastor Aaron. Never say who is preaching** (guest speakers included).
- **Times are Central**, written `8a, 9:30a & 11:15a`, ranges `5p-6:30p`. No "a.m."/"p.m.", no em dashes.
- **Never swap a photo someone chose** to satisfy a lint rule. Fix the other slot.
- **the creative director logs in herself.** Never type a password, never touch billing, domains, permissions.
- **Never run `build_page.py --fetch`** (it discards every edit since the freeze).
- Commit only the files you changed: `git commit --only <paths>`. Never `git add -A`.

## When something breaks

Stop. Screenshot it. Paste the "before" value back (one rollback). Still wrong: send the site admin the ticket
and stop. Do not stack a second fix on the first.

## Escalate to the site admin

Breakage after one rollback, Give/payment links, site-wide code (header, menu, service times, address),
more than ~5 redirect lines, anything that removes content. Channel: TODO (confirm at the 2026-12-03 meeting).
