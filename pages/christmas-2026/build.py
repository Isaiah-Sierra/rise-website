"""Build the Christmas 2026 page (unlisted, noindex) as a Squarespace Page Header Code Injection.

Live at /christmas-2026-preview (Pages > Not Linked, enabled, "Hide Page from Search Results" on, in no navigation).
Mimics last year's page (/christmaseveservices, disabled, last edited 2025-12-26: the "Christmas at RISE Church" graphic
and its intro) plus the older Christmas sections restored on 2026-11-25 (restored/christmas-at-rise-church.md FAQs,
new-page-33.md "Plan your visit", new-page-67.md location, christmas-media "invite your friends" images), in the
inner pages' look (markup and classes follow pages/_src/visit.html, kids.html and youth.html).

Round 2 (2026-11-25): reads as finished. No review banner, no "To confirm" tags, no empty slots.
FACTS: date Thursday, Dec 24, 2026 (Planning Center plan "Christmas Eve Services"); location Pedrotti's Ranch, 13715 FM
1560 N, Helotes, TX 78023 (2026-11-25). Service times are NOT known: the page says "Service times announced
soon" and never shows last year's times. No watch-online section (not confirmed). Last year's FAQ answers stay as copy.

Usage:
  python -I build.py            writes inject.html (needs every image in photo-urls.json) and preview.html
  python -I build.py --draft    preview only; images load from ./photos/ and ./graphics/

Images: ./photos/rise-xmas25-*.jpg (Christmas 2025 album) and ./graphics/christmas-2026-*.jpg (key art rendered from
graphics/source.html by graphics/render.py). Each is uploaded to the Squarespace asset library one at a time and its URL
recorded in photo-urls.json; inject.html never hotlinks Google.
"""
import html as htmlmod
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = HERE.parent
sys.path.insert(0, str(PAGES))
import build_page  # noqa: E402  (shared CSS pipeline, footer, injection wrapper, checks)

home = build_page.home
SLUG = "christmas-2026-preview"
MARKER = "rise-page christmas-2026-preview"
URLS_FILE = HERE / "photo-urls.json"
esc = htmlmod.escape

KEY = "christmas-2026-key-1920x1080.jpg"
SQUARE = "christmas-2026-square-1080x1080.jpg"
STORY = "christmas-2026-story-1080x1920.jpg"
ALT = {
    KEY: "Christmas at RISE Church. Christmas Eve, Thursday, Dec 24, Pedrotti's Ranch, Helotes",
    SQUARE: "Christmas at RISE Church social square: Christmas Eve, Thursday, Dec 24, Pedrotti's Ranch, Helotes",
    STORY: "Christmas at RISE Church story: Christmas Eve, Thursday, Dec 24, Pedrotti's Ranch, Helotes",
    "rise-xmas25-074-candlelight-crowd.jpg": "The candlelight moment, the whole room holding candles",
    "rise-xmas25-071-candlelight-hands.jpg": "Hands holding lit candles during the candlelight moment",
    "rise-xmas25-142-worship-congregation.jpg": "Families standing together in worship",
    "rise-xmas25-063-message-fireside.jpg": "Pastor Aaron sharing the Christmas message beside a fireplace set",
    "rise-xmas25-124-family-photo-op.jpg": "A big family at the Christmas photo op",
    "rise-xmas25-102-photo-op-ornament.jpg": "Friends at the photo op holding the Merry Christmas sign",
    "rise-xmas25-089-couple-tree.jpg": "A couple by the Christmas tree in the lobby",
    "rise-xmas25-090-cocoa-table.jpg": "The hot cocoa table on the patio",
    "rise-xmas25-058-strings-stage.jpg": "Strings and guitar on stage under snowflake lights",
    "rise-xmas25-070-candlelight-pass.jpg": "One candle lighting the next",
    "rise-xmas25-207-worship-silhouettes.jpg": "The congregation singing carols, silhouetted against stage light",
}
GALLERY = ["rise-xmas25-074-candlelight-crowd.jpg", "rise-xmas25-142-worship-congregation.jpg", "rise-xmas25-124-family-photo-op.jpg",
           "rise-xmas25-063-message-fireside.jpg", "rise-xmas25-058-strings-stage.jpg", "rise-xmas25-090-cocoa-table.jpg",
           "rise-xmas25-102-photo-op-ornament.jpg", "rise-xmas25-070-candlelight-pass.jpg", "rise-xmas25-207-worship-silhouettes.jpg"]
PHOTO_ALT = ALT  # main() counts images with this

DRAFT = "--draft" in sys.argv
URLS = json.loads(URLS_FILE.read_text(encoding="utf-8")) if URLS_FILE.exists() else {}
MAPS = "https://maps.google.com/?q=Rise+Church+13715+FM+1560+N+Helotes+TX+78023"  # clean() rewrites to www.google.com/maps


def local(name: str) -> str:
    for sub in ("graphics", "photos"):
        if (HERE / sub / name).is_file():
            return f"{sub}/{name}"
    raise SystemExit(f"FAIL: image {name} is in neither photos/ nor graphics/")


def photo(name: str, for_preview: bool) -> str:
    rel = local(name)
    if name in URLS:
        return URLS[name]
    if for_preview:
        return rel
    raise SystemExit(f"FAIL: {name} has no Squarespace URL in {URLS_FILE.name}. Upload it (one file at a time) and record the URL, "
                     "or run with --draft for a local preview only.")


NEW_TAB = 'target="_blank" rel="noopener noreferrer"'
EXT = '<span class="sr-only"> (opens in a new tab)</span>'
PIN = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none"><path fill="currentColor" '
       'd="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>')
CAL = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none"><path fill="currentColor" '
       'd="M7 2h2v2h6V2h2v2h3a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3V2zm12 8H5v9h14v-9z"/></svg>')
HEART = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none"><path fill="currentColor" '
         'd="M12 21s-7.5-4.6-9.6-9.1C1 8.8 2.9 5 6.6 5c2.1 0 3.6 1.2 4.4 2.5C11.8 6.2 13.3 5 15.4 5 19.1 5 21 8.8 19.6 11.9 17.5 16.4 12 21 12 21z"/></svg>')
DL = ('<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none"><path fill="currentColor" '
      'd="M11 3h2v9.6l3.3-3.3 1.4 1.4L12 16.4 6.3 10.7l1.4-1.4L11 12.6V3zM5 19h14v2H5z"/></svg>')
WRAP = "mx-auto w-full max-w-7xl px-5 sm:px-8"
H2 = "display text-[clamp(2.4rem,6vw,4.5rem)] text-bone"


def markup(for_preview: bool) -> str:
    p = lambda n: photo(n, for_preview)
    img = lambda n, cls="", extra="": f'<img src="{p(n)}" alt="{esc(ALT[n])}" loading="lazy" decoding="async"{(" class=" + chr(34) + cls + chr(34)) if cls else ""}{extra}>'

    # Hero: the Plan Your Visit hero (text left, art right), with the key graphic as the art and homepage-style info chips.
    chips = (
        '<div class="xm-chips" aria-label="Christmas Eve details">'
        f'<span class="xm-chip">{CAL}Thursday, Dec 24</span>'
        f'<a class="xm-chip" href="{MAPS}" {NEW_TAB}>{PIN}Pedrotti&#x27;s Ranch, Helotes{EXT}</a>'
        f'<span class="xm-chip">{HEART}Free, all ages</span></div>')
    hero = (
        '<section class="relative isolate overflow-hidden">'
        f'<div class="{WRAP} grid gap-10 pb-14 pt-16 sm:pb-20 sm:pt-24 lg:grid-cols-2 lg:items-center">'
        '<div><p class="eyebrow">Christmas Eve at RISE</p>'
        '<h1 class="display mt-4 text-[clamp(2.5rem,9.5vw,8.5rem)] text-bone [overflow-wrap:anywhere] lg:text-[clamp(3rem,6.2vw,6.5rem)]">Christmas at RISE</h1>'
        f'{chips}'
        '<p class="mt-6 max-w-xl text-lg text-mist/85 sm:text-xl">Join us for a Christmas Eve service. Each service includes inspiring music, a message from '
        'Pastor Aaron, Christmas photo ops and a special candlelight moment for the entire family.</p>'
        '<div class="mt-8 flex flex-wrap gap-3"><a href="/planyourvisit" class="btn btn-primary">Plan your visit</a>'
        f'<a href="{MAPS}" {NEW_TAB} class="btn btn-ghost">Get directions{EXT}</a></div></div>'
        f'<div class="xm-key">{img(KEY, extra=chr(32) + "width=" + chr(34) + "1920" + chr(34) + " height=" + chr(34) + "1080" + chr(34)).replace(" loading=" + chr(34) + "lazy" + chr(34), " fetchpriority=" + chr(34) + "high" + chr(34))}</div>'
        '</div></section>')

    # When and where: the Visit page's two cards.
    cards = (
        f'<div class="{WRAP} grid gap-6 pb-14 sm:grid-cols-2">'
        '<div class="rounded-lg bg-crimson p-6 sm:p-8"><h2 class="text-sm font-bold text-white">Christmas Eve</h2>'
        '<p class="display mt-2 text-4xl text-white sm:text-5xl">Thursday, Dec 24</p>'
        '<p class="xm-times">Service times announced soon</p></div>'
        '<div class="rounded-lg bg-navy p-6 sm:p-8"><h2 class="text-sm font-bold text-mist/85">Location</h2>'
        '<p class="mt-2 text-2xl font-extrabold text-white">Pedrotti&#x27;s Ranch</p>'
        '<p class="text-mist/85">13715 FM 1560 N, Helotes, TX 78023</p>'
        f'<a href="{MAPS}" {NEW_TAB} class="mt-3 inline-block font-semibold text-white underline decoration-crimson underline-offset-4">Open in Maps{EXT}</a></div>'
        '</div>')

    expect_items = [
        ("Inspiring music", "Christmas carols and worship led by the RISE band."),
        ("A message from Pastor Aaron", "The Christmas story and what it means for you and your family."),
        ("Christmas photo ops", "Grab a photo with your family before or after the service."),
        ("Candlelight moment", "We light candles together and sing carols like Silent Night."),
        ("Made for the whole family", "Every Christmas Eve service is family friendly for all ages, and completely free."),
    ]
    expect = (
        f'<div class="{WRAP} pb-20"><div class="mb-10 max-w-3xl"><h2 class="{H2}">What to expect</h2></div>'
        '<dl class="grid gap-4 md:grid-cols-2">'
        + "".join(f'<div class="border-t border-white/10 pt-5 md:last:odd:col-span-2"><dt class="text-lg font-extrabold text-white">{esc(t)}</dt>'
                  f'<dd class="mt-2 text-mist/80">{esc(d)}</dd></div>' for t, d in expect_items)
        + '</dl></div>')

    # Candlelight: the Kids page's photo + text split.
    candle = (
        f'<div class="{WRAP} grid gap-10 pb-20 lg:grid-cols-2 lg:items-center">'
        f'<div class="xm-photo xm-tall">{img("rise-xmas25-071-candlelight-hands.jpg")}</div>'
        '<div><p class="eyebrow">The candlelight moment</p><h2 class="display mt-3 text-3xl text-bone sm:text-5xl">Silent night, holy night</h2>'
        '<p class="mt-5 max-w-xl text-lg text-mist/85">During this moment in the service, our ushers help you light the candle you received on your way in, '
        'while we sing Christmas carols like Silent Night. As a family, it is a moment to remember the nativity story, the birth of Jesus, and God&#x27;s love for us.</p>'
        '</div></div>')

    gallery = (
        f'<div class="{WRAP} pb-20"><div class="mb-10 max-w-3xl"><h2 class="{H2}">Last Christmas Eve</h2>'
        '<p class="mt-4 text-lg text-mist/80">Photos from Christmas Eve 2025 at RISE.</p></div>'
        '<div class="xm-gallery">' + "".join(f'<figure>{img(n)}</figure>' for n in GALLERY) + '</div></div>')

    faqs = [
        ("When and where is it?", "Christmas Eve, Thursday, December 24, at Pedrotti's Ranch, 13715 FM 1560 N in Helotes. Service times are announced soon."),
        ("Do I need to register?", "You do not need to register to attend our Christmas services. Each service is completely free."),
        ("Are all the services the same?", "Yes. All of our Christmas candlelight services feature the same music, worship and message."),
        ("Is childcare provided?", "No. For our Christmas Eve services we create a family-friendly service for all ages."),
        ("What happens in the candlelight moment?", "Our ushers help you light the candle you received on your way in while we sing Christmas carols like Silent Night."),
    ]
    faq = (
        f'<div class="{WRAP} pb-20"><div class="mb-10 max-w-3xl"><h2 class="{H2}">Questions</h2></div>'
        '<div class="divide-y divide-white/10 border-y border-white/10">'
        + "".join(
            '<details class="group py-4"><summary class="flex cursor-pointer list-none items-center justify-between gap-4 font-bold text-white">'
            f'{esc(q)}<span aria-hidden="true" class="text-2xl text-crimson-text transition-transform group-open:rotate-45">+</span></summary>'
            f'<p class="mt-3 max-w-3xl text-mist/80">{esc(a)}</p></details>' for q, a in faqs)
        + '</div></div>')

    invite_card = lambda n, label, cls: (
        f'<figure class="xm-invite-card {cls}"><a href="{p(n)}" {NEW_TAB} class="xm-invite-img">{img(n)}{EXT}</a>'
        f'<figcaption><span class="font-bold text-white">{label}</span>'
        f'<a class="xm-dl" href="{p(n)}" download="{n}" {NEW_TAB}>{DL}Download{EXT}</a></figcaption></figure>')
    invite = (
        f'<div class="{WRAP} grid gap-10 pb-20 lg:grid-cols-[1fr_1.2fr] lg:items-center">'
        f'<div><h2 class="{H2}">Invite someone</h2>'
        '<p class="mt-5 max-w-xl text-lg text-mist/85">Christmas Eve is the easiest night of the year to bring a friend. '
        'Download these images to invite your friends and family.</p></div>'
        '<div class="xm-invite">' + invite_card(SQUARE, "Social square", "xm-sq") + invite_card(STORY, "Story", "xm-st") + '</div></div>')

    new_here = (
        f'<div class="{WRAP} grid gap-10 pb-20 lg:grid-cols-2 lg:items-center">'
        f'<div class="xm-photo">{img("rise-xmas25-089-couple-tree.jpg")}</div>'
        '<div><p class="eyebrow">New to RISE?</p><h2 class="display mt-3 text-3xl text-bone sm:text-5xl">Plan your visit</h2>'
        '<p class="mt-5 max-w-xl text-lg text-mist/85">That&#x27;s great! We know it can be hard to try a new place for Christmas, and we want to help you find the '
        'answers you&#x27;re looking for. Our Plan Your Visit page covers parking, RISE Kids and what a service is normally like.</p>'
        '<div class="mt-8 flex flex-wrap gap-3"><a class="btn btn-primary" href="/planyourvisit">Plan your visit</a>'
        '<a class="btn btn-ghost" href="/about">Meet Pastor Aaron</a></div></div></div>')

    footer_src = ('<footer><p class="display">See you Christmas Eve</p><p class="mt-5 x">Thursday, Dec 24 at Pedrotti&#x27;s Ranch, Helotes. '
                  'Service times are announced soon.</p><div class="flex flex-wrap gap-3"><a class="btn btn-primary" href="/visit">Plan your visit</a>'
                  f'<a class="btn btn-ghost" href="{MAPS}" {NEW_TAB}>Get directions{EXT}</a></div></footer>')
    footer = home.site_footer(footer_src)

    body = hero + cards + expect + candle + gallery + invite + faq + new_here
    return f'<div id="rise-page" data-page="{SLUG}" class="bg-ink text-mist">{body}{footer}</div>'


XM_CSS = """
/* Christmas 2026 page (pages/christmas-2026/build.py). Markup reuses the inner pages' classes; these rules cover the rest. */
/* Hero chips: the homepage hero's .hx-dir chip, exactly (home/build.py HERO_CSS). */
#rise-page .xm-chips { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 24px; }
#rise-page .xm-chip { display: inline-flex; align-items: center; gap: 8px; min-height: 40px; padding: 0 16px; border-radius: 999px; overflow: hidden;
  font-size: 14px; font-weight: 650; line-height: 1; text-decoration: none; white-space: nowrap;
  background: rgba(255,255,255,.10); color: #fff; -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
#rise-page a.xm-chip:hover { background-color: rgba(255,255,255,.18); }
@media (max-width: 639px) { #rise-page .xm-chips { gap: 8px; } #rise-page .xm-chip { font-size: 13px; min-height: 38px; padding: 0 12px; gap: 6px; } }
/* Key graphic in the hero's art column (16:9, uncropped). */
#rise-page .xm-key { overflow: hidden; border-radius: .5rem; background: #151a1f; box-shadow: 0 30px 80px rgba(0,0,0,.45); }
#rise-page .xm-key img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; max-width: none; }
/* The one styled line for times in the Christmas Eve card. */
#rise-page .xm-times { margin-top: 14px; display: inline-flex; align-items: center; gap: 10px; font-weight: 700; font-size: 1.0625rem; color: rgba(255,255,255,.92); }
#rise-page .xm-times::before { content: ""; width: 22px; height: 2px; background: rgba(255,255,255,.7); }
/* Photos in the split rows (Kids page uses rounded-3xl). */
#rise-page .xm-photo { position: relative; overflow: hidden; border-radius: 1.5rem; aspect-ratio: 3 / 2; background: #151a1f; }
#rise-page .xm-photo.xm-tall { aspect-ratio: 4 / 3; }
#rise-page .xm-photo img, #rise-page .xm-gallery img { position: absolute; inset: 0; width: 100%; height: 100%; max-width: none; object-fit: cover; }
#rise-page .xm-tall img { object-position: 50% 35%; }
/* Gallery: one wide lead photo, then a 3-up grid (2-up on phones). */
#rise-page .xm-gallery { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
@media (min-width: 900px) { #rise-page .xm-gallery { grid-template-columns: repeat(3, 1fr); gap: 16px; } }
#rise-page .xm-gallery figure { position: relative; margin: 0; aspect-ratio: 4 / 3; overflow: hidden; border-radius: .5rem; background: #151a1f; }
#rise-page .xm-gallery figure:first-child { grid-column: 1 / -1; aspect-ratio: 16 / 9; }
@media (min-width: 900px) { #rise-page .xm-gallery figure:first-child { grid-column: span 2; grid-row: span 2; aspect-ratio: auto; } }
#rise-page .xm-gallery figure:first-child img { object-position: 50% 35%; }
/* Invite images with download links. */
#rise-page .xm-invite { display: grid; grid-template-columns: 1fr .5625fr; gap: 16px; align-items: end; }
@media (min-width: 640px) { #rise-page .xm-invite { gap: 24px; } }
#rise-page .xm-invite-card { margin: 0; }
#rise-page .xm-invite-img { position: relative; display: block; overflow: hidden; border-radius: .5rem; background: #151a1f; }
#rise-page .xm-sq .xm-invite-img { aspect-ratio: 1 / 1; }
#rise-page .xm-st .xm-invite-img { aspect-ratio: 9 / 16; }
#rise-page .xm-invite-img img { position: absolute; inset: 0; width: 100%; height: 100%; max-width: none; object-fit: cover; transition: transform .3s; }
#rise-page .xm-invite-img:hover img { transform: scale(1.02); }
#rise-page .xm-invite-card figcaption { margin-top: 12px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; font-size: .9375rem; }
#rise-page .xm-dl { display: inline-flex; align-items: center; gap: 6px; font-weight: 650; font-size: .875rem; color: #fff; text-decoration: underline;
  text-decoration-color: #e00b40; text-underline-offset: 4px; }
"""


def main():
    if "--legacy" not in sys.argv:
        raise SystemExit("SUPERSEDED (2026-11-25): this page builds from page.yaml now. Run "
                         "python -I pages/build_spec.py christmas-2026. "
                         "This file would overwrite inject.html with the retired layout; pass --legacy only to inspect it.")
    css = build_page.stylesheet("", False)
    pcss = build_page.page_css(css, SLUG) + XM_CSS
    known = build_page.css_classes(css + home.FOOTER_CSS + XM_CSS)

    def finish(for_preview: bool) -> str:
        m = home.house(build_page.clean(markup(for_preview), SLUG))  # round 3 house style: RISE caps, 8a/9:30a times
        inj = build_page.injection(pcss, m, SLUG)
        inj = inj.replace("<!-- rise-page christmas-2026-preview: built by pages/build_page.py -->",
                          f"<!-- {MARKER}: built by pages/christmas-2026/build.py -->"
                          '<meta name="robots" content="noindex, nofollow">', 1)
        if MARKER not in inj or 'name="robots" content="noindex' not in inj:
            raise SystemExit("FAIL: marker or robots noindex missing from the injection")
        for bad, why in [("—", "em dash"), ("a.m.", "a.m. (use 8a, 9:30a)"), ("p.m.", "p.m. (use 8p)"), ("googleusercontent", "hotlinked Google photo")]:
            # Times rule applies to this page's copy; the shared footer and the shared events script keep the site's own format.
            body = inj if bad not in ("a.m.", "p.m.") else m
            if bad in body and not (for_preview and bad == "googleusercontent"):
                raise SystemExit(f"FAIL: {why} in the page")
        if not for_preview:
            for t in re.findall(r'href="(/[^"#]*)', m):
                if t not in set(home.LINKS.values()) | set(home.ANCHOR_LINKS.values()) | home.LIVE_EVENTS:
                    raise SystemExit(f"FAIL: internal link {t} is not a live slug")
            unknown = sorted({c for cls in re.findall(r'class="([^"]*)"', m) for c in cls.split() if c not in known and not c.startswith("group")})
            if unknown:
                print("classes-not-in-css", unknown)
        return inj

    prev_inj = finish(True)
    header = (build_page.SQ / "site" / "site-header.html").read_text(encoding="utf-8")
    preview = ("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
               f"<title>preview {SLUG}</title>{header}</head><body style='margin:0'><main><div id='page-regions'>native sections (hidden)</div></main>"
               + prev_inj.replace('loading="lazy"', 'loading="eager"') + "</body></html>")
    (HERE / "preview.html").write_text(preview, encoding="utf-8", newline="\n")
    print(f"preview.html {len(preview):,} B")
    if not DRAFT:
        inj = finish(False)
        (HERE / "inject.html").write_text(inj, encoding="utf-8", newline="\n")
        print(f"inject.html  {len(inj):,} B  photos {sum(1 for n in PHOTO_ALT if n in inj)}")


if __name__ == "__main__":
    main()
