# rise-website

Everything Claude needs to edit **risechurchtx.com** safely: the page sources, the build scripts that
turn them into Squarespace code, and the `rise-site` skills that walk each kind of request from
"someone asked for this" to "it's live and checked on a phone".

> **DRAFT, 2026-12-02.** Built from how the site was rebuilt in November. To be refined after the
> 2026-12-03 meeting with the creative director.
> Nothing here has been run on the creative director's machine yet.

## What the creative director can do with it

| Request | Skill | Where it happens |
|---|---|---|
| New series starts: homepage band + series page | `rise-site-series`, `rise-site-new-page` | repo, then paste into Squarespace |
| Seasonal / campaign / event landing page | `rise-site-new-page` | repo, then paste |
| Add or change an event | `rise-site-events` | Squarespace editor |
| Change words, links, buttons or photos on a page | `rise-site-page-text` | repo (code pages) or editor (native pages) |
| Get a photo onto the site | `rise-site-images` | Squarespace Custom Files |
| A short link like `/christmas` | `rise-site-redirects` | Squarespace URL Mappings |
| Weekly sermon list refresh | `rise-site-sermons` | repo, then paste |
| "Is the site OK?" / check a change | `rise-site-qa` | her browser + repo screenshots |
| Turn an email request into a ticket | `rise-site-request-intake` | Claude |

Start with the `rise-site` skill; it routes everything. Rules for Claude: [CLAUDE.md](CLAUDE.md).

## Setup (one time)

### 1. Access (site admin)

- [ ] Squarespace: Settings > Permissions & Ownership > Invite contributor > the creative director's church email.
      Role: **Administrator**. The skills need Code Injection and URL Mappings, which (unverified)
      sit outside the narrower editor role; confirm in the invite dialog.
- [ ] GitHub: host this repo where she can clone it and give her write access.

### 2. the creative director's computer

- [ ] Claude Code, signed in with her Rise Claude account.
- [ ] Claude in Chrome extension, allowed on `risechurchtx.squarespace.com` and `www.risechurchtx.com`.
- [ ] Git, Python 3.11+ (`python -m pip install pyyaml pillow`), Node.js LTS, Google Chrome.
- [ ] `git clone <repo url>` and open the folder in Claude Code. The skills in `.claude/skills/` load
      automatically; no plugin install.

### 3. Smoke test (nothing changes on the site)

```
python -I home/build.py
python -I pages/build_spec.py give
python -I site/build_header.py
git status
```

Pass = each build prints its sizes / `static lint: PASS`, and `git status` shows no changed `inject.html`
(the repo already matches the live site). Then ask Claude: "read the Pages panel and the URL Mappings
box on risechurchtx.com without changing anything".

## Layout

| Folder | What it is |
|---|---|
| `.claude/skills/` | the 10 `rise-site` skills |
| `home/` | homepage source, series band (`current-series.json`), build |
| `pages/` | every code page: `page.yaml` specs, legacy `_src/`, `components.py`, builds, `qa.py` |
| `site/` | site-wide header, theme, contact form (the site admin only) |
| `qa/` | the page lint (`lint_page.py`) |
| `assets/` | `urls.json` (every uploaded image's Squarespace URL), `tags.json` (photo tags) |
| `seo/` | structured data, crawl rules |
| `docs/` | build reference, page-system spec |

## What these skills will not do

Delete anything, change billing, domains, permissions or Give links, type passwords, edit the site-wide
header/theme blocks by hand, or redeploy the old Vercel redesign. Those go to the site admin.
