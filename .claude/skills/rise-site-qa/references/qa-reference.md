# QA reference

## Expected values

| Item | Expected |
|---|---|
| Give link | `https://pushpay.com/g/risechurchtx` |
| FORWARD link | `https://pushpay.com/c/eeb5dc50f63743498ce7352361caac47/N32MT7AXP0FKn6KndVoZ9A` |
| Source of truth for both | `GIVE_URLS` in `pages/build_page.py` |
| Meta pixel | `fbq('init', '25864446909893545')` via `connect.facebook.net/en_US/fbevents.js` |
| Google Analytics 4 | `G-TB6KRTSNG7` |
| Google Ads | `AW-789422697` |
| Church Center | `js.churchcenter.com` script in site-wide Code Injection > Header |
| Header markers | `<!-- RISE-HEADER START -->` ... `<!-- RISE-HEADER END -->`, then `<!-- RISE-THEME START -->` ... `<!-- RISE-THEME END -->` |
| Code page marker | element `#rise-home` (home) or `#rise-page[data-page="<slug>"]` (inner pages) |
| Service times | `Sundays at 8:00, 9:30 & 11:15 a.m.` |
| Address | `Pedrotti's Ranch, 13715 FM 1560 N, Helotes, TX 78023` |

Tracking IDs were read from the saved live events page on 2026-11-25
(`site/native-qa/build/events-after.html`). TODO: confirm which injection box holds
them so nobody removes them while editing that box.

## Pages to spot-check after a site-wide change

`/`, `/planyourvisit`, `/past-message-series`, `/give`, `/events`, one event
detail, `/podcast`, `/waterbaptism` (native, accordion), `/making-change`.

## Repo QA tools (this repo)

| Tool | Does |
|---|---|
| `pages/qa.py [slug ...]` | sage vs preview screenshots at 1440 and 390, `compare-*.png`, `metrics.json` |
| `site/qa_native.py before\|after [name ...]` | native-theme screenshots against saved live pages |
| `pages/build_page.py --strict` | fails if any image is still pending upload |

Both screenshot tools run a private headless Chrome with its own profile and kill only
their own processes. Never use anyone's own Chrome for scripted shots.

## Known false positives

- Facebook (`https://www.facebook.com/RiseChurchtx`) returns 400 to scripted requests.
- The YouTube embed shows Error 153 under `file://`; preview over http instead.
- Headless Chrome clamps `--window-size` to about 548 px; 390 shots need device
  emulation (the repo tools do this).
