"""Build the Squarespace homepage injection.

FROZEN SOURCE (2026-11-25): the church site is the source of truth. Input is ONLY the copies saved in this folder:
source-vercel.html (the page markup; edit it to change the homepage) and source-vercel.css (the stylesheet), plus
current-series.json. They were captured from the Vercel redesign (rise-site-sage), which is now reference only; this
script never downloads anything. See ../README.md for the edit, rebuild, QA, publish loop.
Output: inject.html  -> pasted into the Welcome page's Page Header Code Injection.

The injection hides the native 7.1 sections on the homepage only, keeps Squarespace's own
header (so the mobile menu works), and renders the redesign's sections plus footer.
Sermons come from the YouTube sermons playlist; events come from Squarespace's /events JSON,
so neither needs a weekly edit.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
VERCEL = "https://rise-site-sage.vercel.app"
PLAYLIST = "PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9"

# Squarespace-hosted copies of the redesign's photos (Custom Files), keyed by the redesign path.
_URLS = json.loads((HERE.parent / "assets" / "urls.json").read_text(encoding="utf-8-sig"))["out"]
ASSETS = {
    "/brand/hero.webp": _URLS["rise-hero-fill.jpg"],
    "/sunday/hero-room.webp": _URLS["rise-hero-room.jpg"],
    "/brand/icon.png": _URLS["rise-icon.png"],
    "/brand/logo.png": _URLS["rise-logo.png"],
    "/sunday/baptism.jpg": _URLS["rise-baptism.jpg"],
    "/sunday/kids-worship.jpg": _URLS["rise-kids-worship.jpg"],
    "/sunday/lobby-hug.jpg": _URLS["rise-lobby-hug.jpg"],
    "/sunday/new-family-dinner.jpg": _URLS["rise-new-family-dinner.jpg"],
    "/sunday/new-here-desk.jpg": _URLS["rise-new-here-desk.jpg"],
    "/sunday/worship.jpg": _URLS["rise-worship.jpg"],
    # Footer photo replaced 2026-11-24: the walk-in photo showed people who no longer attend, at the old venue.
    # Round 3 (2026-11-25): the patio team photo read as a circle of people standing around; the "See you
    # Sunday" photo is now the lobby hug, shown as a full rectangle.
    "/sunday/welcome-walk-in.jpg": _URLS["rise-lobby-hug.jpg"],
}


def asset(path: str) -> str:
    if path not in ASSETS:
        raise SystemExit(f"no Squarespace copy for {path}; upload it and add it to assets/urls.json")
    return ASSETS[path]

# Redesign route -> live Squarespace URL.
LINKS = {
    "/visit": "/planyourvisit", "/kids": "/risekids", "/youth": "/youth", "/groups": "/groups",
    "/events": "/events", "/give": "/give", "/about": "/about", "/contact": "/contact", "/help": "/help",
    "/making-change": "/making-change", "/next-steps": "/next-steps", "/watch": "/past-message-series",
    "/news": "/events", "/outreach": "/missions", "/partners": "/missions", "/resources": "/making-change",
    # Native page (old 7.0 campaign page, live and themed by site/native-theme.css); linked from Give (round 3, O7).
    "/forward": "/forward",
    # WITNESS Advent series page (page system, pages/witness/page.yaml), live 2026-11-28; the homepage series band links it.
    "/witness": "/witness",
    # Series & resources archive (page system, pages/series/page.yaml), live 2026-11-29 in Not Linked; menu + Watch link it.
    "/series": "/series",
    "/": "/",
}

# ---------------------------------------------------------------- house style (round 3, 2026-11-25)
# Review note: "RISE" in caps wherever it names the church or a ministry (RISE Church, RISE Kids, RISE Youth, RISE Team);
# the verb stays lowercase ("rise up"). Times as "8a, 9:30a & 11:15a" and ranges as "5p-6:30p" (no :00, no a.m.).
# Applied to visible text nodes only: attributes, URLs, scripts and styles are left alone.
_SP = r"[   ]*"
_T = r"(\d{1,2})(?::(\d\d))?"


def _t(h, mm, suf):
    return h + (f":{mm}" if mm and mm != "00" else "") + suf


def _end(m, out: str) -> str:
    """Keep the sentence's full stop when "p.m." ended the sentence ("... 4 p.m. We'd" -> "... 4p. We'd")."""
    rest = m.string[m.end():]
    # At the end of a text node only a real sentence keeps it; a label like "Sundays at 8:00, 9:30 & 11:15 a.m." does not.
    sentence = len(m.string[:m.start()].split()) >= 3
    if m.group(0).endswith("m.") and ((not rest.strip() and sentence) or re.match(r"\s+[A-Z]", rest)):
        return out + "."
    return out


def house_text(t: str) -> str:
    # ranges: "9 a.m. to 4 p.m." -> "9a-4p"; "5 to 6:30 p.m." / "6:30 to 7:00 p.m." / "7:00-8:30 p.m." -> "5p-6:30p"
    t = re.sub(_T + _SP + r"([ap])\.?m\.?" + _SP + r"(?:to|-|–)" + _SP + _T + _SP + r"([ap])\.?m\.?(?![a-z])",
               lambda m: _end(m, _t(m[1], m[2], m[3]) + "-" + _t(m[4], m[5], m[6])), t)
    t = re.sub(_T + _SP + r"(?:to|-|–)" + _SP + _T + _SP + r"([ap])\.?m\.?(?![a-z])",
               lambda m: _end(m, _t(m[1], m[2], m[5]) + "-" + _t(m[3], m[4], m[5])), t)
    # lists: "8:00, 9:30 & 11:15 a.m." / "8:00, 9:30 and 11:15 a.m." -> "8a, 9:30a & 11:15a"
    def lst(m):
        nums = re.findall(_T, m[1])
        out = [_t(h, mm, m[2]) for h, mm in nums]
        return _end(m, ", ".join(out[:-1]) + (" &amp; " if "&amp;" in m[0] else " & ") + out[-1])
    t = re.sub(r"((?:\d{1,2}(?::\d\d)?,\s*)+\d{1,2}(?::\d\d)?,?\s*(?:&amp;|&|and)\s*\d{1,2}(?::\d\d)?)" + _SP + r"([ap])\.m\.", lst, t)
    # single: "4:30 p.m." -> "4:30p", "7:00 p.m." -> "7p"
    t = re.sub(_T + _SP + r"([ap])\.m\.", lambda m: _end(m, _t(m[1], m[2], m[3])), t)
    # RISE as a name; "Rise up" (the verb, Isaiah 60:1) stays.
    t = re.sub(r"\bRise\b(?!\s+up\b)", "RISE", t)
    return t


def house(html: str) -> str:
    """house_text() on every text node; <script>/<style> bodies and tag attributes are untouched."""
    parts = re.split(r"(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)", html, flags=re.S | re.I)
    return "".join(p if (p.startswith("<") or not p) else house_text(p) for p in parts)


# The live /next-steps page has no #jesus/#baptism/#dinner ids (audit 2026-11-25); each has its own page.
ANCHOR_LINKS = {"/next-steps#jesus": "/start-with-jesus", "/next-steps#baptism": "/waterbaptism",
                "/next-steps#dinner": "/new", "/next-steps#class": "/next-steps"}


# Event detail pages that are linked directly (each returned 200 on 2026-11-25). Any other /events/<slug> falls back to
# /events, because event pages come and go. Add a slug here only after checking it answers 200 on the live site.
LIVE_EVENTS = {"/events/waterbaptism", "/events/parentchilddedication"}


def map_href(m):
    url = m.group(1)
    if url in ANCHOR_LINKS:
        return f'href="{ANCHOR_LINKS[url]}"'
    path, _, frag = url.partition("#")
    if path in LIVE_EVENTS:
        return f'href="{path}"'
    if path.startswith("/events/"):
        return 'href="/events"'
    if path.startswith("/watch/"):
        return 'href="/past-message-series"'
    if path in LINKS:
        return f'href="{LINKS[path]}{("#" + frag) if frag and LINKS[path] == path else ""}"'
    return m.group(0)


def clean(html: str) -> str:
    html = re.sub(r"<!-- -->", "", html)
    html = re.sub(r"<script.*?</script>", "", html, flags=re.S)
    # Motion's starting offset (no JS here, so drop it).
    html = re.sub(r"transform:translateY\(\d+px\);?", "", html)
    html = re.sub(r' style=""', "", html)
    # next/image -> the original static file on the Vercel deploy (temporary host).
    html = re.sub(r'srcSet="[^"]*"', "", html)
    html = re.sub(r'sizes="[^"]*"', "", html)
    html = re.sub(r'src="/_next/image\?url=([^&"]+)[^"]*"',
                  lambda m: 'src="%s"' % asset(m.group(1).replace("%2F", "/")), html)
    html = re.sub(r'url\((/(?:brand|sunday|people|partners|content)/[^)]+)\)', lambda m: f"url({asset(m.group(1))})", html)
    html = html.replace("A Rise team member greets people with a handshake on the path into Pedrotti&#x27;s Ranch",
                        "Two men hug in the lobby after a Sunday service while others talk nearby")
    # Round 5: the hero service chip is always visible; without JavaScript it reads "Watch latest" (LIVE_JS sets the state).
    chip = '<a id="rise-hero-live" class="hx-live" href="/watch" aria-hidden="true" tabindex="-1">Streaming now</a>'
    # Only fragments that carry the hero (the homepage) must have the chip; making-change passes just the footer.
    if 'id="rise-hero-live"' in html and html.count(chip) != 1:
        raise SystemExit("FAIL: hero chip markup changed; update clean() (round 5 service chip)")
    html = html.replace(chip, '<a id="rise-hero-live" class="hx-live is-latest" href="/watch"><span class="hx-dot" aria-hidden="true"></span>'
                              '<span class="hx-txt">Watch latest</span></a>')
    html = re.sub(r'href="(/[^"]*)"', map_href, html)
    html = re.sub(r'<p class="[^"]*">Test site\. The live site is risechurchtx\.com\.</p>', "", html)
    # The maps.google.com short link chains two 302s; the full URL answers 200 directly.
    html = html.replace("https://maps.google.com/?q=", "https://www.google.com/maps?q=")
    # Class names like bg-[url(/sunday/...)] must keep their original text to match the CSS selector.
    html = re.sub(r"bg-\[url\(https://[^)]*/(rise-hero-room\.jpg)\)\]", "bg-[url(/sunday/hero-room.webp)]", html)
    return html


# Platform brand marks, from Simple Icons (CC0, simpleicons.org): youtube, spotify, applepodcasts.
# Each sits on its own backing shape so the cut-out reads correctly on light and dark buttons.
_YT_PATH = ("M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186"
            "C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505"
            "a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z")
_SPOTIFY_PATH = ("M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141"
                 "-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3"
                 "c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141"
                 "C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721"
                 "-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z")
_APPLE_PATH = ("M5.34 0A5.328 5.328 0 000 5.34v13.32A5.328 5.328 0 005.34 24h13.32A5.328 5.328 0 0024 18.66V5.34A5.328 5.328 0 0018.66 0z"
               "m6.525 2.568c2.336 0 4.448.902 6.056 2.587 1.224 1.272 1.912 2.619 2.264 4.392.12.59.12 2.2.007 2.864a8.506 8.506 0 01-3.24 5.296"
               "c-.608.46-2.096 1.261-2.336 1.261-.088 0-.096-.091-.056-.46.072-.592.144-.715.48-.856.536-.224 1.448-.874 2.008-1.435"
               "a7.644 7.644 0 002.008-3.536c.208-.824.184-2.656-.048-3.504-.728-2.696-2.928-4.792-5.624-5.352-.784-.16-2.208-.16-3 0"
               "-2.728.56-4.984 2.76-5.672 5.528-.184.752-.184 2.584 0 3.336.456 1.832 1.64 3.512 3.192 4.512.304.2.672.408.824.472"
               ".336.144.408.264.472.856.04.36.03.464-.056.464-.056 0-.464-.176-.896-.384l-.04-.03c-2.472-1.216-4.056-3.274-4.632-6.012"
               "-.144-.706-.168-2.392-.03-3.04.36-1.74 1.048-3.1 2.192-4.304 1.648-1.737 3.768-2.656 6.128-2.656zm.134 2.81"
               "c.409.004.803.04 1.106.106 2.784.62 4.76 3.408 4.376 6.174-.152 1.114-.536 2.03-1.216 2.88-.336.43-1.152 1.15-1.296 1.15"
               "-.023 0-.048-.272-.048-.603v-.605l.416-.496c1.568-1.878 1.456-4.502-.256-6.224-.664-.67-1.432-1.064-2.424-1.246"
               "-.64-.118-.776-.118-1.448-.008-1.02.167-1.81.562-2.512 1.256-1.72 1.704-1.832 4.342-.264 6.222l.413.496v.608"
               "c0 .336-.027.608-.06.608-.03 0-.264-.16-.512-.36l-.034-.011c-.832-.664-1.568-1.842-1.872-2.997-.184-.698-.184-2.024.008-2.72"
               ".504-1.878 1.888-3.335 3.808-4.019.41-.145 1.133-.22 1.814-.211zm-.13 2.99c.31 0 .62.06.844.178.488.253.888.745 1.04 1.259"
               ".464 1.578-1.208 2.96-2.72 2.254h-.015c-.712-.331-1.096-.956-1.104-1.77 0-.733.408-1.371 1.112-1.745.224-.117.534-.176.844-.176z"
               "m-.011 4.728c.988-.004 1.706.349 1.97.97.198.464.124 1.932-.218 4.302-.232 1.656-.36 2.074-.68 2.356-.44.39-1.064.498-1.656.288"
               "h-.003c-.716-.257-.87-.605-1.164-2.644-.341-2.37-.416-3.838-.218-4.302.262-.616.974-.966 1.97-.97z")
_icon_n = [0]


def brand_icon(name: str, size: int = 18) -> str:
    """Inline SVG brand mark in the platform's own colours; decorative (the link keeps its text label)."""
    a = f'width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none;display:block"'
    if name == "youtube":
        return (f'<svg {a}><path fill="#FF0000" d="{_YT_PATH}"/><path fill="#fff" d="M9.545 15.568V8.432L15.818 12z"/></svg>')
    if name == "spotify":
        return f'<svg {a}><circle cx="12" cy="12" r="11" fill="#000"/><path fill="#1ED760" d="{_SPOTIFY_PATH}"/></svg>'
    if name == "apple":
        _icon_n[0] += 1
        gid = f"rise-apg{_icon_n[0]}"
        return (f'<svg {a}><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9933CC"/>'
                f'<stop offset="1" stop-color="#872EC4"/></linearGradient></defs><rect x="1.5" y="1.5" width="21" height="21" rx="4" fill="#fff"/>'
                f'<path fill="url(#{gid})" d="{_APPLE_PATH}"/></svg>')
    raise ValueError(name)


# For long repeated lists (one per sermon card): one hidden sprite, then a short <use> per card.
YT_SPRITE = ('<svg width="0" height="0" aria-hidden="true" style="position:absolute"><symbol id="rise-ico-yt" viewBox="0 0 24 24">'
             f'<path fill="#FF0000" d="{_YT_PATH}"/><path fill="#fff" d="M9.545 15.568V8.432L15.818 12z"/></symbol></svg>')


def yt_use(size: int = 22) -> str:
    return f'<svg width="{size}" height="{size}" aria-hidden="true" focusable="false" style="display:block"><use href="#rise-ico-yt"/></svg>'


YT_CHANNEL_URL = "https://www.youtube.com/channel/UCh9sBxjog6dj1irzGyGeqmQ"


_IG_PATH = ("M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14"
            "C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459"
            " 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072"
            "c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913"
            ".06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126"
            "C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071"
            " 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07"
            " 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164"
            "-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96"
            "-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586"
            ".061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421"
            " 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678c-3.405 0-6.162 2.76-6.162 6.162 0 3.405 2.76 6.162 6.162 6.162 3.405 0"
            " 6.162-2.76 6.162-6.162 0-3.405-2.76-6.162-6.162-6.162zM12 16c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4z"
            "m7.846-10.405c0 .795-.646 1.44-1.44 1.44-.795 0-1.44-.646-1.44-1.44 0-.794.646-1.439 1.44-1.439.793-.001 1.44.645 1.44 1.439z")
_FB_PATH = ("M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1"
            " 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0"
            "-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044"
            "c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z")
_MONO = {"instagram": _IG_PATH, "facebook": _FB_PATH, "youtube": _YT_PATH, "spotify": _SPOTIFY_PATH, "apple": _APPLE_PATH}


def mono_icon(name: str, size: int = 20) -> str:
    """Single-colour brand mark in currentColor (Simple Icons, CC0), for icon-only social buttons and labelled buttons."""
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none;display:block">'
            f'<path fill="currentColor" d="{_MONO[name]}"/></svg>')


SOCIAL = [("instagram", "https://www.instagram.com/risechurchtx/", "Rise Church on Instagram"),
          ("facebook", "https://www.facebook.com/RiseChurchtx", "Rise Church on Facebook"),
          ("youtube", YT_CHANNEL_URL, "Rise Church on YouTube")]


def social_row() -> str:
    return '<div class="rf-social">' + "".join(
        f'<a class="rf-{n}" href="{u}" target="_blank" rel="noopener noreferrer" aria-label="{lab} (opens in a new tab)">{mono_icon(n)}</a>'
        for n, u, lab in SOCIAL) + "</div>"


MAPS_URL = "https://maps.google.com/?q=Rise+Church+13715+FM+1560+N+Helotes+TX+78023"


def site_footer(src_footer: str) -> str:
    """The site footer, rebuilt calmer (2026-11-25): the page's own CTA (title, line, buttons) beside a short photo, then
    three columns (Visit, Explore, Connect) and a slim bottom line. Hrefs use redesign routes; clean() maps them to live slugs.
    Dropped from the redesign footer: News, Mission partners, Resources for churches (no live page), Making Change (the
    homepage band covers the current series), and the repeated logo block."""
    title = re.search(r'<p class="display[^"]*">(.*?)</p>', src_footer, flags=re.S)
    lead = re.search(r'</p><p class="mt-5[^"]*">(.*?)</p>', src_footer, flags=re.S)
    btns = re.search(r'<div class="flex flex-wrap gap-3">(.*?)</div>', src_footer, flags=re.S)
    if not (title and lead and btns):
        raise SystemExit("FAIL: site_footer: the redesign footer CTA changed shape (title/lead/buttons); update site_footer()")
    link = lambda href, text: f'<li><a href="{href}">{text}</a></li>'
    explore = "".join(link(h, t) for h, t in [("/visit", "Visit"), ("/watch", "Watch"), ("/groups", "Groups"), ("/events", "Events"),
                                               ("/next-steps", "Next steps"), ("/give", "Give"), ("/kids", "Rise Kids"), ("/youth", "Rise Youth"),
                                               ("/about", "About Rise"), ("/outreach", "Local &amp; Global Outreach")])
    new_tab = 'target="_blank" rel="noopener noreferrer"'
    ext = '<span class="sr-only"> (opens in a new tab)</span>'
    connect = (link("/contact", "Contact") + link("/help", "Get help")
               + f'<li><a href="https://forms.gle/z11UDhKyPA4Kg9wf7" {new_tab}>Request prayer{ext}</a></li>'
               + f'<li><a href="https://risechurchtx.flowforth.co/subscribe" {new_tab}>Newsletter{ext}</a></li>')
    return (
        '<footer class="rise-footer"><div class="rf-wrap">'
        '<div class="rf-cta"><div class="rf-cta-text">'
        f'<p class="display rf-title">{title.group(1)}</p><p class="rf-lead">{lead.group(1)}</p>'
        f'<div class="rf-btns flex flex-wrap gap-3">{btns.group(1)}</div></div>'
        '<div class="rf-photo"><img alt="A Rise team member greets people with a handshake on the path into Pedrotti&#x27;s Ranch" '
        'loading="lazy" decoding="async" src="/_next/image?url=%2Fsunday%2Fwelcome-walk-in.jpg&amp;w=1200&amp;q=75"></div></div>'
        '<div class="rf-cols">'
        '<div class="rf-col"><p class="rf-h">Visit</p><p class="rf-strong">Sundays at 8:00, 9:30 &amp; 11:15 a.m.</p>'
        f'<p><a href="{MAPS_URL}" {new_tab}>Pedrotti&#x27;s Ranch<br>13715 FM 1560 N, Helotes, TX 78023{ext}</a></p>'
        '<p>Office &amp; Mailing Address:<br>12274 Bandera Rd, Suite 109, Helotes, TX 78023</p></div>'
        f'<nav class="rf-col" aria-label="Explore"><p class="rf-h">Explore</p><ul class="rf-list rf-two">{explore}</ul></nav>'
        f'<div class="rf-col"><p class="rf-h">Connect</p><ul class="rf-list">{connect}</ul>'
        '<p><a href="tel:210-310-3057">210-310-3057</a><br><a href="mailto:hello@risechurchtx.com">hello@risechurchtx.com</a></p>'
        f'{social_row()}</div></div>'
        '<div class="rf-bottom"><img alt="" width="22" height="22" src="/_next/image?url=%2Fbrand%2Ficon.png&amp;w=64&amp;q=75">'
        '<span>&copy; RISE Church, Helotes, Texas</span></div>'
        '</div></footer>')


FOOTER_CSS = """
/* Site footer (home.site_footer). */
.rise-footer { background: #0e1114; color: #e7e3ea; border-top: 1px solid rgba(255,255,255,.08); font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }
.rise-footer .rf-wrap { max-width: 80rem; margin: 0 auto; padding: 56px 20px 28px; }
@media (min-width: 640px) { .rise-footer .rf-wrap { padding: 72px 32px 32px; } }
.rise-footer .rf-cta { display: grid; overflow: hidden; border-radius: 0; background: #151a1f; }  /* full rectangle (review round 3) */
@media (min-width: 900px) { .rise-footer .rf-cta { grid-template-columns: 1.2fr 1fr; } }
.rise-footer .rf-cta-text { padding: 32px 24px; }
@media (min-width: 640px) { .rise-footer .rf-cta-text { padding: 48px; } }
.rise-footer .rf-title { margin: 0; font-size: clamp(2.5rem, 6vw, 4.25rem); line-height: .92; color: #efe9de; }
.rise-footer .rf-lead { margin: 16px 0 0; max-width: 28rem; font-size: 1.0625rem; line-height: 1.55; color: rgba(231,227,234,.85); }
.rise-footer .rf-btns { margin-top: 24px; }
.rise-footer .rf-photo { position: relative; aspect-ratio: 16 / 9; }  /* phones and tablets: 16:9 (2026-11-25) */
@media (min-width: 900px) { .rise-footer .rf-photo { aspect-ratio: auto; min-height: 380px; } }
.rise-footer .rf-photo img { position: absolute; inset: 0; width: 100%; height: 100%; max-width: none; object-fit: cover; object-position: 45% 45%; border-radius: 0; }
.rise-footer .rf-cols { display: grid; gap: 36px; margin-top: 56px; }
@media (min-width: 768px) { .rise-footer .rf-cols { grid-template-columns: 1fr 1.3fr 1fr; gap: 48px; } }
.rise-footer .rf-h { margin: 0; font-size: .8125rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: #f44a6f; font-variation-settings: "wdth" 75; }
.rise-footer .rf-col p:not(.rf-h) { margin: 12px 0 0; font-size: .9375rem; line-height: 1.6; color: rgba(231,227,234,.8); }
.rise-footer .rf-col p.rf-strong { color: #fff; font-weight: 600; }
.rise-footer .rf-list { list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 8px; }
.rise-footer .rf-two { grid-template-columns: 1fr 1fr; column-gap: 24px; }
.rise-footer .rf-col a { color: rgba(231,227,234,.8); text-decoration: none; font-size: .9375rem; line-height: 1.6; }
.rise-footer .rf-col a:hover { color: #fff; text-decoration: underline; text-decoration-color: #e00b40; text-underline-offset: 4px; }
.rise-footer .rf-social { display: flex; gap: 10px; margin-top: 18px; }
.rise-footer .rf-col .rf-social a { width: 40px; height: 40px; border-radius: 999px; background: rgba(255,255,255,.08); color: #e7e3ea;
  display: inline-flex; align-items: center; justify-content: center; transition: background-color .2s, color .2s; }
.rise-footer .rf-col .rf-social a:hover { background: rgba(255,255,255,.15); text-decoration: none; }
.rise-footer .rf-col .rf-social .rf-instagram:hover { color: #E4405F; }
.rise-footer .rf-col .rf-social .rf-facebook:hover { color: #1877F2; }
.rise-footer .rf-col .rf-social .rf-youtube:hover { color: #FF0000; }
.rise-footer .rf-bottom { margin-top: 48px; padding-top: 20px; border-top: 1px solid rgba(255,255,255,.08); display: flex; align-items: center; gap: 10px;
  font-size: .8125rem; color: rgba(231,227,234,.55); }
.rise-footer .rf-bottom img { width: 22px; height: 22px; display: block; }
"""


APPLE_URL = "https://podcasts.apple.com/us/podcast/rise-church-weekly-message/id1434616942"
SPOTIFY_URL = "https://open.spotify.com/show/4j2Zf3oM8q5ZEysIm99ox2"


def listen_line(extra: str = "") -> str:
    """Apple Podcasts and Spotify as one text line under the buttons (spacing review 2026-11-25: a third pill orphaned
    Spotify on its own row at 390)."""
    a = 'class="underline decoration-crimson underline-offset-4"'
    return (f'<p class="mt-4 text-sm text-mist/75">Listen on <a {a} href="{APPLE_URL}" target="_blank" rel="noopener">Apple Podcasts{extra}</a>'
            f' or <a {a} href="{SPOTIFY_URL}" target="_blank" rel="noopener">Spotify{extra}</a></p>')


def latest_section() -> str:
    # Top padding 0: it follows "Where are you headed?" on the same ink background (spacing review: a 256 px seam).
    # When the current-series band sits between them, OVERRIDES gives it top padding back (.series-band + #rise-latest).
    return f'''<section id="rise-latest" class="pb-16 sm:pb-24"><div class="mx-auto w-full max-w-7xl px-5 sm:px-8 grid gap-10 lg:grid-cols-[1.5fr_1fr] lg:items-end">
<div class="relative aspect-video w-full overflow-hidden rounded-2xl bg-ink-3"><iframe src="https://www.youtube-nocookie.com/embed/videoseries?list={PLAYLIST}" title="Latest Rise Church message" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen style="position:absolute;inset:0;width:100%;height:100%;border:0"></iframe></div>
<div><p class="eyebrow">Latest message</p><h2 class="display mt-4 text-4xl text-bone sm:text-5xl">Watch recent message</h2><p class="mt-4 text-mist/80">Every message, on YouTube or in your podcast app.</p>
<div class="mt-7 flex flex-wrap gap-3"><a class="btn btn-light" href="/past-message-series">All sermons</a><a class="btn btn-ghost" href="{YT_CHANNEL_URL}" target="_blank" rel="noopener">{brand_icon("youtube")}YouTube</a></div>{listen_line()}</div></div></section>'''


# ---------------------------------------------------------------- current series band (home/current-series.json)

SERIES_JSON = HERE / "current-series.json"
RISE_THEME = {"bg": "#0e1114", "ink": "#e7e3ea", "word": "#222c3a", "accent": "#f44a6f", "accentOn": "#fff", "fill": "#e00b40", "fillHover": "#c20a37"}
SQ_IMG = re.compile(r"^https://(images\.squarespace-cdn\.com|static1\.squarespace\.com)/")


def _series_image(v: str) -> str:
    if SQ_IMG.match(v):
        return v
    if v in _URLS:
        return _URLS[v]
    raise SystemExit(f"current-series.json image {v!r} is not a Squarespace URL or an assets/urls.json key; "
                     "upload it to Squarespace Custom Files, add it under \"out\" in assets/urls.json, and rebuild")


def _live_href(v: str, field: str) -> str:
    path = v.split("#")[0]
    if v.startswith("https://") or path in set(LINKS.values()) | set(ANCHOR_LINKS.values()):
        return v
    raise SystemExit(f"current-series.json {field} {v!r} is not a live slug (see LINKS in build.py) or an https URL")


def series_section() -> str:
    """The redesign's SeriesBand (app/page.tsx), driven by current-series.json. The fallback block ships alongside and
    SERIES_JS keeps whichever one today's Central date calls for."""
    from html import escape as e
    c = json.loads(SERIES_JSON.read_text(encoding="utf-8"))
    # "end" is optional: without it the band stays up until the next series replaces current-series.json.
    for k in ("title", "tagline", "dates", "url", "cta_label", "image", "start"):
        if not c.get(k):
            raise SystemExit(f"current-series.json is missing {k!r}")
    c.setdefault("end", "9999-12-31")
    for k in ("start", "end"):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", c[k]):
            raise SystemExit(f"current-series.json {k} must be YYYY-MM-DD, got {c[k]!r}")
    # As the redesign's themeVars(): a series theme without fill/fillHover uses its accent and ink, never Rise crimson.
    t = c.get("theme") or RISE_THEME
    missing = [k for k in ("bg", "ink", "word", "accent", "accentOn") if k not in t]
    if missing:
        raise SystemExit(f"current-series.json theme is missing {missing}")
    tv = lambda t: (f'--series-bg:{t["bg"]};--series-ink:{t["ink"]};--series-word:{t["word"]};--accent:{t["accent"]};'
                    f'--accent-fill:{t.get("fill", t["accent"])};--accent-fill-hover:{t.get("fillHover", t["ink"])};--accent-on:{t["accentOn"]}')
    img = _series_image(c["image"])
    url = _live_href(c["url"], "url")
    cta = _live_href(c.get("cta_url") or c["url"], "cta_url")
    blurb = (" " + e(c["blurb"])) if c.get("blurb") else ""
    watch = ""
    if c.get("watch_label"):
        watch = f'<a class="btn btn-ghost" href="{e(_live_href(c.get("watch_url") or c["url"], "watch_url"))}">{e(c["watch_label"])}</a>'
    band = (
        f'<section id="rise-series" class="series-band" data-start="{c["start"]}" data-end="{c["end"]}" data-before="{e(c.get("eyebrow_before_start", "New series"))}" '
        f'style="{tv(t)}" aria-labelledby="rise-series-title">'
        f'<img class="series-band-art" src="{e(img)}" alt="" loading="lazy" decoding="async">'
        f'<span aria-hidden="true" class="series-word" data-word="{e(c["title"])}"></span>'
        '<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 rs-pad"><div class="rs-grid"><div class="glass rs-card">'
        # Phones: the art sits inside the card, on top (2026-11-28); from 1024px it stays beside the card.
        f'<a class="rs-art rs-art-in" href="{e(url)}" tabindex="-1" aria-hidden="true"><img src="{e(img)}" alt="" width="1366" height="768" loading="lazy" decoding="async"></a>'
        f'<p class="eyebrow" data-rs-eyebrow>{e(c.get("eyebrow", "Current series"))}</p>'
        f'<h2 id="rise-series-title" class="display rs-title">{e(c["title"])}</h2>'
        f'<p class="font-label rs-tag">{e(c["tagline"])}</p>'
        f'<p class="rs-text">{e(c["dates"])}.{blurb}</p>'
        f'<div class="rs-actions"><a class="btn btn-primary" href="{e(cta)}">{e(c["cta_label"])}</a>{watch}</div></div>'
        f'<a class="rs-art rs-art-out" href="{e(url)}" tabindex="-1" aria-hidden="true"><img src="{e(img)}" alt="" width="1366" height="768" loading="lazy" decoding="async"></a>'
        "</div></div></section>")
    fb = c.get("fallback", "hide")
    fallback = ""
    if isinstance(fb, dict):
        fallback = (
            f'<section id="rise-series-fallback" class="series-band" hidden style="{tv(RISE_THEME)}">'
            '<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 rs-pad"><div class="glass rs-card rs-solo">'
            f'<p class="eyebrow">{e(fb.get("eyebrow", "Messages"))}</p><h2 class="display rs-title">{e(fb["title"])}</h2>'
            f'<p class="rs-text">{e(fb.get("text", ""))}</p>'
            f'<div class="rs-actions"><a class="btn btn-primary" href="{e(_live_href(fb["url"], "fallback.url"))}">{e(fb["cta_label"])}</a></div>'
            "</div></div></section>")
    elif fb != "hide":
        raise SystemExit('current-series.json fallback must be an object or "hide"')
    return band + fallback


SERIES_JS = r"""
(function(){
  var band = document.getElementById('rise-series'); if (!band) return;
  var p = {}; new Intl.DateTimeFormat('en-US',{timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value;});
  var today = p.year + '-' + p.month + '-' + p.day, fb = document.getElementById('rise-series-fallback');
  if (today > band.getAttribute('data-end')) { band.parentNode.removeChild(band); if (fb) fb.hidden = false; return; }
  if (fb) fb.parentNode.removeChild(fb);
  if (today < band.getAttribute('data-start')) { var eb = band.querySelector('[data-rs-eyebrow]'); if (eb) eb.textContent = band.getAttribute('data-before'); }
})();
"""

SERIES_CSS = """
/* Current-series band (home/current-series.json). Layout written out because the redesign's arbitrary utilities are not in the CSS. */
#rise-series .series-band-art { width: 100%; height: 100%; object-fit: contain; }  /* titled art: never cropped (page system L1) */
/* Page system phase 3: path cards 3:2 at every width; hero backdrop full width at natural height (no crop);
   the closing photo 3:2 on phones and tablets (it was 16:9, a 16% crop of the 3:2 photo). */
#rise-home .hm-path { aspect-ratio: 3 / 2; }
#rise-home > section:first-child > div[aria-hidden="true"].bg-cover { background-size: 100% auto !important; background-repeat: no-repeat; }
@media (max-width: 639px) { #rise-home > section:first-child > div[aria-hidden="true"].bg-cover { background-position: 50% 0 !important; } }
@media (max-width: 899px) { #rise-home .rise-footer .rf-photo { aspect-ratio: 3 / 2; } }
#rise-home .rs-pad { padding-top: 4rem; padding-bottom: 4rem; position: relative; }  /* feature-section scale, 64 / 96 */
@media (min-width: 640px) { #rise-home .rs-pad { padding-top: 6rem; padding-bottom: 6rem; } }
#rise-home .rs-grid { display: grid; gap: 2.5rem; align-items: center; }
@media (min-width: 1024px) { #rise-home .rs-grid { grid-template-columns: 1fr 1.1fr; } }
#rise-home .rs-card { padding: 1.75rem; }
@media (min-width: 640px) { #rise-home .rs-card { padding: 2.5rem; } }
#rise-home .rs-solo { max-width: 40rem; }
#rise-home .rs-title { margin-top: .75rem; font-size: 3rem; line-height: .95; }
@media (min-width: 640px) { #rise-home .rs-title { font-size: 3.75rem; } }
#rise-home .rs-tag { margin-top: .75rem; text-transform: uppercase; letter-spacing: .16em; opacity: .8; }
#rise-home .rs-text { margin-top: 1.25rem; max-width: 28rem; opacity: .9; }
#rise-home .rs-actions { margin-top: 1.75rem; display: flex; flex-wrap: wrap; gap: .75rem; }
#rise-home .rs-art img { display: block; width: 100%; height: auto; border-radius: .5rem; box-shadow: 0 25px 50px -12px rgb(0 0 0 / .5); }
#rise-home .rs-art-in { display: block; margin: -1.75rem -1.75rem 1.5rem; }
@media (min-width: 640px) { #rise-home .rs-art-in { margin: -2.5rem -2.5rem 2rem; } }
#rise-home .rs-art-in img { box-shadow: none; border-radius: .5rem .5rem 0 0; }
#rise-home .rs-art-out { display: none; }
@media (min-width: 1024px) { #rise-home .rs-art-in { display: none; } #rise-home .rs-art-out { display: block; } }
#rise-home .btn-primary:hover { background: var(--accent-fill-hover, #c20a37); }
"""


# Service chip (round 5, 2026-11-25; the team wanted the old countdown back, done better). One chip in the hero's top row:
#   * up to COUNTDOWN_HOURS before a service: "Next service in 2h 14m", then "in 14m 05s" under an hour -> Church Online
#     (2026-11-29: the button goes where the stream is; it used to go to Plan a visit)
#   * while Church Online is live (its own schedule, read from its public GraphQL; static window as fallback): the
#     pulsing crimson "Live now" -> Church Online
#   * any other time: "Watch latest" -> the latest message
# Never an end time. The schedule is ONE object at the top of the script (staff edit it there): Sundays 8a, 9:30a and
# 11:15a Central (hero, header and JSON-LD), streaming 9:30a-1p (the old 7.0 widget's window and live link, backup
# pages/welcome/index.html). Without JavaScript the chip reads "Watch latest".
LIVE_JS = r"""
(function(){
  // ===== SERVICE SCHEDULE: edit here. Times are Central (America/Chicago), 24-hour "HH:MM"; day 0 = Sunday. =====
  var SCHEDULE = {
    services: [{day: 0, start: '08:00'}, {day: 0, start: '09:30'}, {day: 0, start: '11:15'}],
    stream: {day: 0, start: '09:30', end: '13:00', url: 'https://risechurch.online.church/'},
    countdownHours: 24,           // show "Next service in ..." only this close to a service
    visitUrl: '/planyourvisit',   // where the countdown chip goes
    latestUrl: '/past-message-series'
  };
  // ==============================================================================================================
  var link = document.getElementById('rise-hero-live'); if (!link) return;
  var txt = link.querySelector('.hx-txt') || link, DAYS = {Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6}, WEEK = 604800;
  var fmt = new Intl.DateTimeFormat('en-US', {timeZone: 'America/Chicago', weekday: 'short', hour: 'numeric', minute: 'numeric', second: 'numeric', hourCycle: 'h23'});
  function sec(day, hhmm){ var t = hhmm.split(':'); return day * 86400 + Number(t[0]) * 3600 + Number(t[1]) * 60; }
  function now(){ var p = {}; fmt.formatToParts(new Date()).forEach(function(x){ p[x.type] = x.value; });
    return DAYS[p.weekday] * 86400 + (Number(p.hour) % 24) * 3600 + Number(p.minute) * 60 + Number(p.second); }
  function two(n){ return (n < 10 ? '0' : '') + n; }
  // Church Online's own schedule (public, CORS-open to risechurchtx.com): the live window is the stream's real start and
  // end, so Christmas Eve or a moved service lights up "Live now" with no edit here. If it can't be read, SCHEDULE.stream
  // above is the fallback.
  var co = null, pulled = 0;
  function pull(){
    pulled = Date.now();
    try { fetch(SCHEDULE.stream.url.replace(/\/?$/, '/graphql'), {method: 'POST', headers: {'content-type': 'application/json'},
        body: JSON.stringify({query: '{ currentService(onEmpty: LOAD_NEXT) { startTime endTime } }'})})
      .then(function(r){ return r.json(); }).then(function(j){ var s = j && j.data && j.data.currentService;
        if (s && s.startTime && s.endTime) { co = {a: Date.parse(s.startTime), b: Date.parse(s.endTime)}; tick(); } })
      .catch(function(){}); } catch (e) {}
  }
  var state = '', timer = null;
  function set(next, text, href){
    if (state !== next) { state = next; link.className = 'hx-live is-' + next; link.href = href;
      if (/^https?:/.test(href)) { link.target = '_blank'; link.rel = 'noopener'; } else { link.removeAttribute('target'); link.removeAttribute('rel'); } }
    if (txt.textContent !== text) txt.textContent = text;
  }
  function tick(){
    var n = now(), s = SCHEDULE.stream, a = sec(s.day, s.start), b = sec(s.day, s.end), wait = Infinity;
    SCHEDULE.services.forEach(function(v){ var d = ((sec(v.day, v.start) - n) % WEEK + WEEK) % WEEK; if (d > 0 && d < wait) wait = d; });
    var delay = 30000, t = Date.now(), on = co ? (t >= co.a && t < co.b) : (n >= a && n < b);
    if (co) { var ca = Math.round((co.a - t) / 1000); if (ca > 0 && ca < wait) wait = ca; }
    if (co && t >= co.b && t - pulled > 60000) pull();
    else if (t - pulled > 600000) pull();
    if (on) set('live', 'Live now', s.url);
    else if (wait <= SCHEDULE.countdownHours * 3600) {
      // 2026-11-29: the countdown goes where the stream will be (Church Online shows its own countdown there).
      var h = Math.floor(wait / 3600), m = Math.floor(wait % 3600 / 60), x = wait % 60;
      if (h > 0) { set('soon', 'Next service in ' + h + 'h ' + two(m) + 'm', s.url); delay = (x || 60) * 1000; }
      else { set('soon', 'Next service in ' + m + 'm ' + two(x) + 's', s.url); delay = 1000; }
    }
    else set('latest', 'Watch latest', SCHEDULE.latestUrl);
    clearTimeout(timer); timer = setTimeout(tick, delay);
  }
  tick(); pull();
  document.addEventListener('visibilitychange', function(){ if (!document.hidden) tick(); });
})();
"""

EVENTS_JS = r"""
(function(){
  var box = document.getElementById('rise-events'); if (!box) return;
  fetch('/events?format=json', {credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
    var up = (j.upcoming || []).slice(0, 3);
    if (!up.length) { box.innerHTML = '<p class="text-mist/80">New events are posted soon. See the full calendar.</p>'; return; }
    var mon = ['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];
    var esc = function(s){ var d = document.createElement('div'); d.textContent = (s || '').replace(/\bRise\b(?!\s+up\b)/g, 'RISE'); return d.innerHTML; };
    box.innerHTML = up.map(function(e){
      var d = new Date(e.startDate), cp = {};
      // Month and day in Central, like the weekday and time below, so late-evening events never shift a day for viewers elsewhere.
      new Intl.DateTimeFormat('en-US', {timeZone:'America/Chicago', month:'numeric', day:'numeric'}).formatToParts(d).forEach(function(x){ cp[x.type] = x.value; });
      // House time style (round 3): "7p", "9:30a".
      var tp = {}; new Intl.DateTimeFormat('en-US', {timeZone:'America/Chicago', hour:'numeric', minute:'2-digit', hour12:true}).formatToParts(d).forEach(function(x){ tp[x.type] = x.value; });
      var when = d.toLocaleDateString('en-US', {weekday:'long', month:'long', day:'numeric', timeZone:'America/Chicago'}) + ', ' + tp.hour + (tp.minute !== '00' ? ':' + tp.minute : '') + (/^p/i.test(tp.dayPeriod) ? 'p' : 'a');
      var ex = (e.excerpt || '').replace(/<[^>]+>/g,'').trim();
      return '<a class="group flex h-full gap-5 border-t border-white/10 pt-5" href="' + e.fullUrl + '"><span class="display w-16 shrink-0 text-crimson-text"><span class="block text-sm tracking-[0.2em]">' + mon[Number(cp.month)-1] + '</span><span class="block text-5xl">' + Number(cp.day) + '</span></span><span class="min-w-0"><h3 class="text-lg font-semibold text-white group-hover:underline">' + esc(e.title) + '</h3><span class="block text-sm text-mist/75">' + when + '</span>' + (ex ? '<span class="mt-1 line-clamp-2 block text-sm text-mist/80">' + esc(ex) + '</span>' : '') + '</span></a>';
    }).join('');
  }).catch(function(){});
})();
"""

# Display width: Archivo wdth 125, the redesign's own .display / .series-word setting (source CSS), restored 2026-11-25
# (round 6). Round 3 (O10) had narrowed it to 80 site-wide; Decision: "RISE CHURCH" read scrunched. the reviewer's note was
# about the open mobile menu only, which is now smaller with tight leading (site/build_header.py) instead of narrower.
# Shared with the inner pages (pages/build_page.py), making-change and the footer.
DISPLAY_WDTH = 125
DISPLAY_CSS = """
.photo-type { white-space: nowrap; }
"""

HERO_CSS = """
/* Hero top row: service chip (round 5: countdown / Streaming now / Watch latest). Round 6: the Get directions pill (O4) is
   gone; the location on the times line is the directions link instead. */
#rise-home .hx-top { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
#rise-home .hx-live { display: inline-flex; align-items: stretch; min-height: 40px; border-radius: 999px; overflow: hidden;
  font-size: 14px; font-weight: 650; line-height: 1; text-decoration: none; white-space: nowrap; }
#rise-home .hx-live { align-items: center; gap: 8px; padding: 0 16px; background: rgba(255,255,255,.10); color: #fff;
  -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); font-variant-numeric: tabular-nums; }
#rise-home .hx-live .hx-dot { flex: none; width: 8px; height: 8px; border-radius: 999px; background: #f44a6f; }
#rise-home .hx-live:hover { background: rgba(255,255,255,.18); }
#rise-home .hx-live.is-live { background: #e00b40; }
#rise-home .hx-live.is-live .hx-dot { background: #fff; animation: hx-pulse 1.4s ease-in-out infinite; }
#rise-home .hx-live.is-live:hover { background: #c20a37; }
@keyframes hx-pulse { 50% { opacity: .25; } }
/* Service times, bigger and bolder, with the location on the same line (D2), after the Visit page's Sundays/Location cards. */
#rise-home .hx-when { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 14px; row-gap: 6px; margin: 0; color: #fff; }
@media (min-width: 640px) { #rise-home .hx-when { flex: 1 1 auto; } }
#rise-home .hx-day { font-weight: 900; font-variation-settings: "wdth" 125; text-transform: uppercase; letter-spacing: .02em; color: #f44a6f; font-size: clamp(1.35rem, 5.6vw, 2rem); line-height: 1; }
#rise-home .hx-times { font-weight: 900; font-variation-settings: "wdth" 125; font-size: clamp(1.5rem, 7.2vw, 2.75rem); line-height: 1; white-space: nowrap; }
#rise-home .hx-sep { width: 1px; height: 1.4em; align-self: center; background: rgba(255,255,255,.3); }
#rise-home .hx-where { display: inline-flex; align-items: center; gap: 6px; font-weight: 750; font-size: clamp(1.05rem, 4.4vw, 1.35rem); line-height: 1.2; color: #efe9de; white-space: nowrap; }
/* Round 6: the location is the Google Maps directions link (it replaced the Get directions pill). */
#rise-home a.hx-where { text-decoration: none; border-radius: 4px; }
#rise-home a.hx-where .hx-where-t { text-decoration: underline; text-decoration-thickness: 2px; text-decoration-color: rgba(244,74,111,.75); text-underline-offset: 5px; }
#rise-home a.hx-where:hover { color: #fff; } #rise-home a.hx-where:hover .hx-where-t { text-decoration-color: #f44a6f; }
#rise-home a.hx-where:focus-visible { outline: 2px solid #f44a6f; outline-offset: 4px; color: #fff; }
@media (max-width: 639px) { #rise-home .hx-sep { display: none; } #rise-home .hx-where { flex-basis: 100%; } }
/* Desktop: bigger times, and the row sits a little lower so the RISE headline keeps its sage position (h1 ~277px at 1440). */
@media (min-width: 1024px) { #rise-home .hx-times { font-size: 3.25rem; } #rise-home .hx-day { font-size: 2.125rem; }
  #rise-home h1 + div { margin-top: 3rem; } #rise-home > section:first-child > div.mx-auto { padding-bottom: 6rem; } }
/* Round 6: at the restored wdth 125 the times line is wider, so on desktop the location sits on its own line under the
   times (no divider) and the two buttons stay side by side; the bottom padding gives back that line's height so the
   headline keeps its position (h1 ~277px at 1440). */
@media (min-width: 1024px) { #rise-home .hx-sep { display: none; } #rise-home .hx-where { flex-basis: 100%; }
  #rise-home h1 + div > .flex-wrap { flex-wrap: nowrap; flex: none; }
  #rise-home > section:first-child > div.mx-auto { padding-bottom: 4rem; } }
/* Phones: the service chip sits alone on its row, so the headline stays where it was (h1 ~164px at 390). */
@media (max-width: 639px) { #rise-home .hx-top { gap: 8px; flex-wrap: nowrap; } #rise-home .hx-live { font-size: 13px; min-height: 38px; padding: 0 12px; gap: 6px; } }
/* Round 6 (Pastor Aaron): the scrolling bar is back in place of round 3's fade loop (D1). Same .marquee as before round 3
   (38s linear, translate -50% over two identical halves, so the loop has no jump; pauses on hover), now carrying
   "Reaching people" / "Building lives" with the RISE icon as the separator where the red triangle sat. */
#rise-home .hx-band .marquee { animation: 38s linear infinite marquee; }
#rise-home .hx-band .marquee:hover { animation-play-state: paused; }
#rise-home .hx-mq-icon { display: block; flex: none; width: 32px; height: 32px; }
@media (min-width: 640px) { #rise-home .hx-mq-icon { width: 44px; height: 44px; } }
/* Reduced motion: the bar stands still (first half in view). */
@media (prefers-reduced-motion: reduce) {
  #rise-home .hx-band .marquee { animation: none !important; transform: none; }
  #rise-home .hx-live.is-live .hx-dot { animation: none; }
}
"""

OVERRIDES = """
/* Homepage only: hide the converted 7.0 sections and the native footer; the redesign renders instead. */
#page-regions, #sections, #footer-sections { display: none !important; }
body { background: #0e1114 !important; }
/* Squarespace header in the redesign's colours. */
#header, .header-announcement-bar-wrapper { background: #0e1114 !important; }
#header .header-nav-item a, #header .header-nav-folder-title,
#header .header-menu-nav-item a, #header .header-actions a { color: #e7e3ea !important; font-family: Archivo, Arial, sans-serif !important; letter-spacing: .02em; }
#header .burger-inner > div { background-color: #e7e3ea !important; }
.header-menu { background: #0e1114 !important; }
.header-menu .header-menu-nav-item a, .header-menu .header-menu-nav-folder-content a { color: #e7e3ea !important; }
/* Neutralise Squarespace's own heading/paragraph typography inside the redesign; :where keeps it weaker than the redesign's classes. */
:where(#rise-home) :is(h1,h2,h3,h4,h5,h6,p,a,span,li) { letter-spacing: normal; text-transform: none; font-family: inherit; }
:where(#rise-home) :is(h1,h2,h3,h4,h5,h6) { font-size: inherit; line-height: inherit; font-weight: inherit; color: inherit; margin: 0; }
:where(#rise-home) p { margin: 0; }
/* Squarespace sets overflow-wrap:break-word, which split "RISE" mid-word on phones. */
#rise-home, #rise-home * { overflow-wrap: normal; word-break: normal; }
#rise-home .photo-type { white-space: nowrap; }
#rise-events .line-clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
@media (max-width: 639px) { #rise-home .photo-type { font-size: 25vw; } }
html { font-size: 16px !important; }
#rise-home { font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }
""" + DISPLAY_CSS + HERO_CSS + """
/* RHYTHM 2026-11-25: see ops/website-strategy/2026-11-25-spacing-review.md */
/* The hero runs under the fixed, transparent site header (site/build_header.py drops the 64px spacer on "/"); this
   padding keeps the hero's content below the header. The ceiling stops tall monitors growing the hero: 50rem, not the
   review's 48rem, so at 1440x900 the headline lands where it does on rise-site-sage (88svh = 792px, under 800px). */
#rise-home > section:first-child { padding-top: 4rem; }
@media (min-width:640px){ #rise-home .sm\\:min-h-\\[88svh\\]{ min-height:min(88svh,50rem); } }
/* "Catch up on Sunday" drops its top padding (same ink as the block above), except when the series band sits between. */
#rise-home .series-band + #rise-latest { padding-top: 4rem; }
@media (min-width:640px){ #rise-home .series-band + #rise-latest { padding-top: 6rem; } }
@media (max-width:639px){
  #rise-home .aspect-\\[4\\/5\\]{ aspect-ratio:4/3; }
  #rise-home .mb-10.grid.sm\\:grid-cols-3, #rise-home .mb-14.grid.sm\\:grid-cols-3{ display:flex; gap:12px; overflow-x:auto; scroll-snap-type:x mandatory; margin-inline:-20px; padding-inline:20px; scroll-padding-inline:20px; scrollbar-width:none; }
  #rise-home .mb-10.grid.sm\\:grid-cols-3::-webkit-scrollbar, #rise-home .mb-14.grid.sm\\:grid-cols-3::-webkit-scrollbar{ display:none; }
  #rise-home .mb-10.grid.sm\\:grid-cols-3 > *, #rise-home .mb-14.grid.sm\\:grid-cols-3 > *{ flex:0 0 78%; scroll-snap-align:start; }
}
"""


def unlayer(css: str) -> str:
    """Remove @layer wrappers so the redesign's rules are unlayered and can beat Squarespace's own (unlayered) CSS."""
    css = re.sub(r"@layer[^{;]*;", "", css)
    out, i = [], 0
    while True:
        j = css.find("@layer", i)
        if j < 0:
            out.append(css[i:]); break
        k = css.find("{", j)
        out.append(css[i:j])
        depth, m = 1, k + 1
        while depth:
            if css[m] == "{": depth += 1
            elif css[m] == "}": depth -= 1
            m += 1
        out.append(unlayer(css[k + 1:m - 1]))
        i = m
    return "".join(out)


def main():
    h = (HERE / "source-vercel.html").read_text(encoding="utf-8")
    css = (HERE / "source-vercel.css").read_text(encoding="utf-8")
    body = h[h.index("<main"):h.index("</main>")]
    secs = re.split(r"(?=<section)", body)
    # 1 hero, 2 where are you headed, 3 latest message, 4 values, 5 next steps, 6 coming up, 7 recent messages, 8 give.
    # The current-series band sits after "Where are you headed?", as in the redesign's app/page.tsx.
    keep = [secs[1], secs[2], series_section(), latest_section(), secs[4], secs[5], secs[6], secs[8]]
    keep[6] = re.sub(r'<div class="grid gap-4 md:grid-cols-3 md:gap-8">.*?</a></div>',
                     '<div id="rise-events" class="grid gap-4 md:grid-cols-3 md:gap-8"></div>', keep[6], count=1, flags=re.S)
    if 'id="rise-events"' not in keep[6]:
        raise SystemExit("FAIL: Coming up: event grid not found in keep[6]; the section order changed")
    footer = site_footer(h[h.index("<footer"):h.index("</footer>") + len("</footer>")])
    markup = house(clean('<div id="rise-home" class="bg-ink text-mist">' + "".join(keep) + footer + "</div>"))
    # RHYTHM 2026-11-25 (ops/website-strategy/2026-11-25-spacing-review.md): one section scale with the inner pages.
    for old, new, n in [("bg-bone py-24 text-ink sm:py-32", "bg-bone py-16 text-ink sm:py-24", 1),
                        ("py-24 sm:py-32", "py-16 sm:py-24", 3),
                        ("mb-14 grid gap-6 sm:grid-cols-3", "mb-10 grid gap-6 sm:grid-cols-3", 1)]:
        if markup.count(old) != n:
            raise SystemExit(f"FAIL: rhythm: expected {n} x {old!r}, found {markup.count(old)}; the homepage source changed")
        markup = markup.replace(old, new)
    # PAGE SYSTEM phase 3 (2026-11-26, spec section 10 step 6): no photo cropped over 15%, none shown twice.
    # Path cards: 4:5 slots cropped the 3:2 photos 47-52%; they now sit in 3:2 at every width (hm-path).
    # Hero backdrop: was rise-worship.jpg (also the values card) at bg cover + scale(1.05): 19% / 55% crop and a repeat.
    #   Now rise-room-rise-stage.jpg at full width, natural height (same look at 1440, no crop on phones).
    # Values card: was the lobby hug, which is also the closing photo; now the welcome team on the patio.
    # Closing line: "We can't wait to see you!" (section 15).
    stage = _URLS["rise-room-rise-stage.jpg"]
    for old, new, n in [
        ("relative block aspect-[4/5] overflow-hidden rounded-lg", "relative block hm-path overflow-hidden rounded-lg", 3),
        ('style="transform:scale(1.05);background-image:url(' + _URLS["rise-worship.jpg"] + ');background-position:50% 30%"',
         'style="background-image:url(' + stage + ');background-position:50% 30%"', 1),
        ('<img alt="Two men hug in the lobby after a Sunday service while others talk nearby" loading="lazy" decoding="async" data-nimg="fill" class="object-cover"',
         '<img alt="Rise Team volunteers welcoming people on the patio on a Sunday" loading="lazy" decoding="async" data-nimg="fill" class="object-cover"', 1),
        ("<figcaption class=\"mt-3 text-sm text-mist/70\">After service</figcaption>",
         "<figcaption class=\"mt-3 text-sm text-mist/70\">Welcome team on a Sunday</figcaption>", 1),
        ("Helotes. Come as you are.</p>", "Helotes. We can&#x27;t wait to see you!</p>", 1),
    ]:
        if markup.count(old) != n:
            raise SystemExit(f"FAIL: page-system fix: expected {n} x {old[:80]!r}, found {markup.count(old)}; the homepage source changed")
        markup = markup.replace(old, new)
    # Hero backdrop back to the worship photo (2026-11-28: "it used to be a worship image"; phase 3 had swapped in
    # the stage photo without asking). Full width, natural height (the phase 3 no-crop rule above still holds, no scale).
    # The values card no longer repeats it: its "Sunday worship" photo becomes the prayer photo (4:3 like the slot, 0% crop).
    worship, prayer = _URLS["rise-worship.jpg"], _URLS["rise-prayer-before-serving.jpg"]
    hero_old = 'style="background-image:url(' + stage + ');background-position:50% 30%"'
    vals = re.findall(r'<img alt="People worship with hands raised[^>]*?rise-worship\.jpg"', markup)
    if markup.count(hero_old) != 1 or len(vals) != 1 or markup.count(">Sunday worship</figcaption>") != 1:
        raise SystemExit("FAIL: hero/values photo swap: the homepage source changed")
    markup = markup.replace(hero_old, 'style="background-image:url(' + worship + ');background-position:50% 30%"')
    markup = markup.replace(vals[0], vals[0].replace(
        "People worship with hands raised toward the lit stage during a Sunday service",
        "Rise team members with their arms around each other, heads bowed in prayer before sunrise").replace(worship, prayer))
    markup = markup.replace(">Sunday worship</figcaption>", ">Praying together before serving</figcaption>")
    # LANGUAGE AUDIT round 8 (2026-11-26, ops/website-strategy/2026-11-25-language-audit.md, Home table; approved
    # every open line). Old-site wording from the 7.0 backup (pages/welcome, next-steps, give, about), never new copy.
    a = 'class="font-semibold text-white underline decoration-crimson underline-offset-4"'
    for old, new, n in [
        # Next-step band: 2026-11-27 (round 10) restored the pre-audit heading "Where are you headed?", no sub-line.
        ('<span class="eyebrow mt-5 block">Bringing kids</span>', '<span class="eyebrow mt-5 block">RISE Kids &amp; RISE Youth</span>', 1),
        (f'<a {a} href="/risekids">RISE Kids</a> every service. <a {a} href="/youth">RISE Youth</a> on Sunday nights.',
         f'<a {a} href="/risekids">Kids 6 weeks to 5th grade</a> on Sundays. <a {a} href="/youth">Students 6th to 12th grade</a> on Sunday nights.', 1),
        ('<span class="eyebrow mt-5 block">Going deeper</span>', '<span class="eyebrow mt-5 block">Find your next step</span>', 1),
        ('Follow Jesus, get baptized, join a group, find a team.', 'Meet Jesus, get water baptized, join a group, find your place to serve.', 1),
        ('every possibility to rise up in their own', 'every possibility to RISE up in their own', 1),
        ('>There&#x27;s always a next step</h2><p class="mt-5 max-w-xl text-ink/75 sm:text-lg">Wherever you are with God, here is the path most people take at RISE.</p>',
         '>What&#x27;s your next step?</h2>', 1),
        ('group-hover:underline-offset-4">Get baptized</span>', 'group-hover:underline-offset-4">Get water baptized</span>', 1),
        ('group-hover:underline-offset-4">Next Steps class</span>', 'group-hover:underline-offset-4">NEXT Steps class</span>', 1),
        ('>Sign up once, show up ready.</p>', '>Registration will help our team best serve you.</p>', 1),
        ('Your generosity reaches people and builds lives in San Antonio and around the world.',
         'Our mission and vision is directly funded by the generosity of people like you.', 1),
        ('aria-label="Reaching people. Building lives. RISE Church."', 'aria-label="Reaching People. Building Lives. RISE Church."', 1),
    ]:
        if markup.count(old) != n:
            raise SystemExit(f"FAIL: language audit: expected {n} x {old[:80]!r}, found {markup.count(old)}; the homepage source changed")
        markup = markup.replace(old, new)
    # Marquee words: casing only (the band is uppercase on screen); its markup, motion and icons are untouched.
    for old, new in [(">Reaching people</span>", ">Reaching People</span>"), (">Building lives</span>", ">Building Lives</span>")]:
        if markup.count(old) < 2:
            raise SystemExit(f"FAIL: language audit: marquee word {old!r} not found")
        markup = markup.replace(old, new)
    hug = _URLS["rise-lobby-hug.jpg"]
    i = markup.index("Welcome team on a Sunday")
    j = markup.rindex(hug, 0, i)  # the values card's src, just before its caption
    markup = markup[:j] + _URLS["rise-team-footer.jpg"] + markup[j + len(hug):]
    if markup.count(hug) != 1:
        raise SystemExit(f"FAIL: the lobby hug should appear once (the closing), found {markup.count(hug)}")

    css = re.sub(r"@font-face\{[^}]*\}", "", css)
    css = css.replace("var(--font-archivo)", "Archivo")
    css = unlayer(css)
    css = re.sub(r"url\((/(?:brand|sunday|people|partners|content)/[^)]+)\)", lambda m: f"url({asset(m.group(1))})", css)
    inject = (
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap" rel="stylesheet">'
        "<style>" + css + OVERRIDES + SERIES_CSS + FOOTER_CSS + "</style>"
        # Crawlable text (seo/crawlable-text.md, Fix A): literal HTML in the raw response; the script only moves it.
        + markup +
        "<script>(function(){function go(){var p=document.getElementById('rise-home');"
        "var s=document.getElementById('page-regions')||document.getElementById('sections');"
        "if(p&&s&&p.nextElementSibling!==s){s.parentNode.insertBefore(p,s);}"
        + SERIES_JS + EVENTS_JS + LIVE_JS +
        "}if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',go);}else{go();}})();</script>"
    )
    if "<script" in markup:
        raise SystemExit("FAIL: homepage markup contains a <script>; it would run before the page is in place")
    (HERE / "inject.html").write_text(inject, encoding="utf-8", newline="\n")
    (HERE / "preview.html").write_text("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><body>"
                                       + inject.split("<script>")[0] + "</body>", encoding="utf-8", newline="\n")
    print(f"inject.html {len(inject):,} bytes; markup {len(markup):,}; css {len(css):,}")
    left = re.findall(r'href="(/[^"]*)"', markup)
    print("internal links:", sorted(set(left)))
    print("leftover _next refs:", markup.count("/_next/"))


if __name__ == "__main__":
    main()
