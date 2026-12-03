## Swap the current series (one file)
1. Edit `home/current-series.json`: title, tagline, blurb, dates, url, cta/watch labels and urls, start, and optionally end (last day the band shows, Central time; leave it out to keep the band up until the next series replaces it).
2. image: a Squarespace URL, or a file name already listed under "out" in `assets/urls.json` (upload new art to Custom Files first).
3. theme: the series colours (bg, ink, word, accent, accentOn); delete the key to use Rise colours.
4. Rebuild: `python home/build.py`, then paste `home/inject.html` into the Welcome page's Page Header Code Injection.
5. After `end` (when set), the band swaps itself for `fallback` (or disappears if "fallback" is "hide"), so a late swap never shows a stale series.

## Notes

- Series strip (2026-11-28): a slim "New series: <title> · <short_dates> →" link above the site menu on every page except the series page, built by site/build_header.py from this same file (`short_dates`, `url`, `end`, `theme.accent`). After swapping this file, rebuild and push BOTH home/build.py (Welcome page) and site/build_header.py (site-wide header box).

- The band renders after "Where are you headed?", where the redesign (apps/rise-site/app/page.tsx, SeriesBand) puts it.
- The date check runs in the visitor's browser against America/Chicago, so the band expires without a rebuild.
- Making Change: Sundays were November 8, 15 and 22 (apps/rise-site/lib/series.ts and the live /making-change page list three weeks). The series ended November 22. Since 2026-11-25 the band is a "Group resources" band with no `end`, because groups keep using the resources; it stays until the creative director's next series replaces it.
- Making Change art is the same image the /making-change hero uses (already on Squarespace, mc+website.png); no upload needed.
- WITNESS (Advent, 2026-11-28): the band links /witness (page system, `pages/witness/page.yaml`) and /witness#christmas-eve. Copy: Pastor Aaron's "Homepage promo block" (WITNESS_Website_Page-Copy.docx). Art: witness-series-graphic-1920x1080.jpg (asset library). `start` 2026-11-28, no `end`: it stays until the next series replaces it. Theme: near-black with the series gold #F3D27A.
- Making Change left the homepage on 2026-11-28; /making-change is unchanged and is now the featured card in Past series on /past-message-series (`SERIES_PAGES` in pages/build_page.py).
- A new series page is a copy of `pages/witness/`: swap page.yaml copy, the hero plate, the theme accent (a theme in pages/components.py), add the slug to `qa/pages.json` and `LINKS` in home/build.py, build, create the page in Not Linked, paste the injection.
