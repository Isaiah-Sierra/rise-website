# Series band reference

Repo: this one (`rise-website`). the creative director's clone path: TODO, confirm at setup.

| Item | Path or value |
|---|---|
| Data file | `home/current-series.json` |
| How-to note | `home/SERIES.md` |
| Build | `python home/build.py` |
| Output | `home/inject.html` (publish), `home/preview.html` (look locally) |
| Publisher script | `home/upload.py` (or manual paste); refuses unless existing box contains `rise-home` |
| Target box | Pages > **Welcome** > Settings (gear) > Advanced > Page Header Code Injection |
| Band position | after "Where are you headed?" on the homepage |

## Current file (2026-11-25)

```json
{
  "title": "Making Change",
  "tagline": "A different way to live",
  "blurb": "Your wallet reveals what you trust. Three weeks on money, wisdom, generosity and peace, plus a free tool for wherever you are.",
  "dates": "Sundays, November 8 to 22",
  "url": "/making-change",
  "cta_label": "Get the free resources",
  "cta_url": "/making-change#mc-downloads",
  "watch_label": "Watch the series",
  "watch_url": "/making-change#mc-sermons",
  "image": "https://images.squarespace-cdn.com/content/v1/586c2259579fb3ccd8b5cd4a/a3d53a86-9a90-4cd9-8e2b-297b1be643aa/mc+website.png?format=1500w",
  "image_alt": "Making Change: A different way to live",
  "start": "2026-11-08",
  "end": "2026-11-29",
  "eyebrow": "Current series",
  "eyebrow_before_start": "New series",
  "theme": { "bg": "#0d1310", "ink": "#efe9de", "word": "#33503d", "accent": "#a9c7a2", "accentOn": "#0d1310" },
  "fallback": {
    "eyebrow": "Messages",
    "title": "Every series, any time",
    "text": "Catch up on Sunday messages and past series on YouTube or in your podcast app.",
    "url": "/past-message-series",
    "cta_label": "Watch past series"
  }
}
```

The band expires after 2026-11-29. Next series: unknown as of 2026-11-25
(the creative director to supply).

## Field rules enforced by build.py

- `start`, `end`: `YYYY-MM-DD`.
- `image`: a Squarespace URL, or a key under `out` in `assets/urls.json`.
- `url`, `cta_url`, `watch_url`: a live slug from `LINKS` in `home/build.py`
  (`/`, `/planyourvisit`, `/risekids`, `/youth`, `/groups`, `/events`, `/give`,
  `/about`, `/contact`, `/help`, `/making-change`, `/next-steps`,
  `/past-message-series`, `/missions`) or a full https URL.
- `fallback`: object, or the string `"hide"`.
- Missing required keys stop the build.
