"""Build Squarespace Page Header Code Injections for the inner pages.

FROZEN SOURCE (2026-11-25). The church site is the source of truth. Every page builds ONLY from the copies saved in
this repo: pages/_src/<route>.html (one per page) and pages/_src/site.css (the shared stylesheet). To change a page,
edit its _src/<route>.html, rebuild, QA, hand inject.html to the publisher (see ../README.md). The Vercel redesign
(rise-site-sage.vercel.app, apps/rise-site) is reference only: nothing here reads it unless you pass --from-vercel.

Usage (from any directory):
  python build_page.py              build every page in PAGES
  python build_page.py visit give   build only these routes (or live slugs)
  python build_page.py past-message-series --sermons
                                    add new uploads from the YouTube sermons feed to past-message-series/sermons.json, rebuild
  python build_page.py --strict     fail if any image is still pending upload (publisher's final check)
  python build_page.py --fetch --from-vercel
                                    OVERWRITE _src/ with the Vercel redesign's HTML + CSS. This discards every edit made
                                    to _src since the freeze; --fetch alone refuses.

Per page, writes:
  <slug>/inject.html   paste into that page's Settings > Advanced > Page Header Code Injection
  <slug>/preview.html  local preview: site-wide header + the real injection script, pending images from assets/pending/
and pages/needs-upload.txt listing every image that has no Squarespace copy yet.

Images. Every image must resolve to a Squarespace-hosted URL from ../assets/urls.json. An image with no
Squarespace copy but with a file at ../assets/pending/<name> is written into inject.html as the token
{{rise-asset:<name>}}  (example: {{rise-asset:rise-group-table.jpg}}).
To publish: upload assets/pending/<name> to Squarespace Custom Files, add "<name>": "<url>" under "out" in
assets/urls.json, rebuild (the token becomes the URL), then upload inject.html. A plain find-and-replace of the
token with the URL is equivalent. An image with neither a Squarespace copy nor an original stops the build.

Mechanics are the homepage's (../home/build.py): take <main>, strip scripts and Motion offsets, next/image to a
real URL, map hrefs to live slugs, un-layer Tailwind v4, :where() resets, hide the native 7.1 sections, insert
before #page-regions. The site-wide header is a separate injection (../site/site-header.html) and is not rendered here.
"""
import html as htmlmod
import importlib.util
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
SRC = HERE / "_src"
PENDING = SQ / "assets" / "pending"
URLS_JSON = SQ / "assets" / "urls.json"
VERCEL = "https://rise-site-sage.vercel.app"  # reference only; read only with --fetch --from-vercel
# The two Pushpay links, byte-for-byte (frozen from apps/rise-site/lib/site.ts on 2026-11-25). The build fails if the
# Give page carries anything else, so a stray edit to _src/give.html can never send money to the wrong place.
GIVE_URLS = {"https://pushpay.com/g/risechurchtx",
             "https://pushpay.com/c/eeb5dc50f63743498ce7352361caac47/N32MT7AXP0FKn6KndVoZ9A"}

# Reuse the homepage builder: link map, href mapper, un-layering, footer source, redesign path -> Squarespace URL.
_spec = importlib.util.spec_from_file_location("home_build", SQ / "home" / "build.py")
home = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(home)

# sage route -> live Squarespace slug
PAGES = {
    "visit": "planyourvisit", "watch": "past-message-series", "groups": "groups", "next-steps": "next-steps",
    "give": "give", "kids": "risekids", "youth": "youth", "about": "about", "outreach": "missions",
    "help": "help", "contact": "contact",
}

PLAYLIST = "PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9"
APPLE = "https://podcasts.apple.com/us/podcast/rise-church-weekly-message/id1434616942"
SPOTIFY = "https://open.spotify.com/show/4j2Zf3oM8q5ZEysIm99ox2"
YT_CHANNEL = "https://www.youtube.com/channel/UCh9sBxjog6dj1irzGyGeqmQ"
PLAYLISTS_JSON = HERE / "series-playlists.json"
# Playlists on the channel that are not sermon series; left out of the "Past series" grid.
NOT_SERIES = {"Making Change Sermon Resources", "Hot Seat Videos", "2024"}
# Past series that have their own page on the site: featured first in the "Past series" grid, the art and title link the
# series page, the playlist link stays. (Making Change left the homepage band for WITNESS on 2026-11-28; its page stays.)
SERIES_PAGES = {
    "Making Change": {"url": "/making-change", "alt": "Making Change: A different way to live",
                      "art": "https://images.squarespace-cdn.com/content/v1/586c2259579fb3ccd8b5cd4a/a3d53a86-9a90-4cd9-8e2b-297b1be643aa/mc+website.png?format=1500w"},
}

SERMONS_REFRESH = False
TOKEN = "{{rise-asset:%s}}"
TOKEN_RE = re.compile(r"\{\{rise-asset:([A-Za-z0-9._-]+)\}\}")


# ---------------------------------------------------------------- sources

def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (rise-page-builder)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def source(route: str, refresh: bool) -> str:
    p = SRC / f"{route}.html"
    if refresh:
        SRC.mkdir(exist_ok=True)
        p.write_text(fetch(f"{VERCEL}/{route}"), encoding="utf-8", newline="\n")
    if not p.exists():
        raise SystemExit(f"FAIL: frozen source {p} is missing. Restore it from git (git checkout -- {p.relative_to(SQ).as_posix()}); "
                         "the build no longer downloads pages from Vercel.")
    return p.read_text(encoding="utf-8")


def stylesheet(sample_html: str, refresh: bool) -> str:
    p = SRC / "site.css"
    if not refresh and not p.exists():
        raise SystemExit(f"FAIL: frozen stylesheet {p} is missing. Restore it from git; the build no longer downloads CSS from Vercel.")
    if refresh:
        hrefs = sorted(set(re.findall(r'/_next/static/[^"]*\.css', sample_html)))
        if len(hrefs) != 1:
            raise SystemExit(f"expected exactly one stylesheet on the sage page, found {hrefs}; update stylesheet()")
        p.write_text(fetch(VERCEL + hrefs[0]), encoding="utf-8", newline="\n")
    return p.read_text(encoding="utf-8")


# ---------------------------------------------------------------- images

URLS = json.loads(URLS_JSON.read_text(encoding="utf-8-sig"))["out"]
PENDING_USED: dict = {}  # name -> (original path, set of slugs)


def asset_name(path: str) -> str:
    return "rise-" + path.rsplit("/", 1)[-1]


def image(path: str, slug: str) -> str:
    """Redesign public path (/sunday/x.jpg) -> Squarespace URL, or a pending-upload token."""
    path = path.split("?")[0]
    if path in home.ASSETS:
        return home.ASSETS[path]
    name = asset_name(path)
    if name in URLS:
        return URLS[name]
    original = PENDING / name
    if not original.is_file():
        raise SystemExit(f"FAIL: {slug}: image {path} has no Squarespace copy in assets/urls.json and no file at {original}. "
                         f"Put the image at that path (upload it to Squarespace Custom Files and add \"{name}\" to assets/urls.json to publish), then rebuild.")
    prev = PENDING_USED.get(name)
    if prev and prev[0] != original:
        raise SystemExit(f"FAIL: pending name collision {name}: {prev[0]} vs {original}; extend asset_name()")
    PENDING_USED.setdefault(name, (original, set()))[1].add(slug)
    return TOKEN % name


# ---------------------------------------------------------------- markup

def clean(markup: str, slug: str) -> str:
    m = re.sub(r"<!-- -->", "", markup)
    m = re.sub(r"<script.*?</script>", "", m, flags=re.S)
    m = re.sub(r"transform:translateY\(\d+px\);?", "", m)
    m = re.sub(r' style=""', "", m)
    m = re.sub(r'srcSet="[^"]*"', "", m)
    m = re.sub(r'sizes="[^"]*"', "", m)
    m = re.sub(r'src="/_next/image\?url=([^&"]+)[^"]*"',
               lambda x: 'src="%s"' % image(x.group(1).replace("%2F", "/"), slug), m)
    m = re.sub(r'src="(/(?!/)[^"]+\.(?:jpe?g|png|webp|gif|svg))"', lambda x: 'src="%s"' % image(x.group(1), slug), m)
    # Inline background images; a Tailwind class like bg-[url(/x)] keeps its text so it still matches the CSS selector.
    m = re.sub(r"(?<!bg-\[)url\((/(?:brand|sunday|people|partners|content)/[^)]+)\)", lambda x: f"url({image(x.group(1), slug)})", m)
    m = m.replace("A Rise team member greets people with a handshake on the path into Pedrotti&#x27;s Ranch",
                  "Rise Team volunteers welcoming people on the patio on a Sunday")
    m = re.sub(r'href="(/[^"]*)"', home.map_href, m)
    m = re.sub(r'<p class="[^"]*">Test site\. The live site is risechurchtx\.com\.</p>', "", m)
    m = m.replace("https://maps.google.com/?q=", "https://www.google.com/maps?q=")
    # Church Center dropped the fall-groups-2026 group type (404 on 2026-11-25); the groups index lists every open group.
    m = m.replace("https://risechurchtx2018.churchcenter.com/groups/fall-groups-2026?enrollment=open_signup%2Crequest_to_join&amp;filter=enrollment",
                  "https://risechurchtx2018.churchcenter.com/groups")
    m = m.replace("https://risechurchtx2018.churchcenter.com/groups/fall-groups-2026?enrollment=open_signup%2Crequest_to_join&filter=enrollment",
                  "https://risechurchtx2018.churchcenter.com/groups")
    # Kids and Youth hero buttons to their Instagram accounts carry the Instagram mark.
    m = re.sub(r'(<a href="https://www\.instagram\.com/rise(?:kids|youth)tx/"[^>]*>)', lambda x: x.group(1) + home.mono_icon("instagram", 18), m)
    return m


def sections(main_html: str) -> list:
    """Split <main>'s children at top level (sections and divs)."""
    inner = main_html[main_html.index(">") + 1:]
    out, i, depth, start = [], 0, 0, 0
    for t in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^>]*?(/?)>", inner):
        name = t.group(2).lower()
        if name in ("img", "br", "hr", "input", "meta", "link", "source", "path", "circle", "rect", "line", "polyline", "polygon") or t.group(3):
            continue
        if t.group(1):
            depth -= 1
            if depth == 0:
                out.append(inner[start:t.end()])
        else:
            if depth == 0:
                start = t.start()
            depth += 1
    return out


SERMONS_JSON = HERE / "past-message-series" / "sermons.json"
FEED = f"https://www.youtube.com/feeds/videos.xml?playlist_id={PLAYLIST}"
PAGE_SIZE = 12        # sermons before "Show more" on desktop (and in the raw HTML)
PAGE_SIZE_PHONE = 6   # on phones (under 640px)
CHIPS = 8


def preached_date(title: str, day) -> str:
    """The date a message was preached, from the day it went up on YouTube (uploads land Monday to Wednesday, and
    some go up a week late): the Sunday on or before it, except a Christmas Eve message, which is December 24."""
    from datetime import date, timedelta
    d = day if isinstance(day, date) else date.fromisoformat(str(day)[:10])
    if "christmas eve" in (title or "").lower():
        return date(d.year if d.month == 12 else d.year - 1, 12, 24).isoformat()
    return (d - timedelta(days=(d.weekday() + 1) % 7)).isoformat()


def redate_sermons(sermons: list) -> int:
    """Date every entry to the day preached (idempotent; the upload day is kept once in "uploaded")."""
    n = 0
    for s in sermons:
        want = preached_date(s.get("title", ""), s.get("uploaded") or s["date"])
        if s["date"] != want:
            s.setdefault("uploaded", s["date"])
            s["date"] = want
            n += 1
    return n


def refresh_sermons() -> list:
    """Add the YouTube playlist feed's uploads (newest ~15) to the frozen past-message-series/sermons.json, dedupe by
    YouTube id (an entry already in sermons.json wins, so hand edits there stick), newest first, and rewrite it."""
    import xml.etree.ElementTree as ET
    from datetime import datetime
    from datetime import timedelta, timezone
    if not SERMONS_JSON.exists():
        raise SystemExit(f"FAIL: {SERMONS_JSON} is missing. Restore it from git; it is the frozen sermon list.")
    by_id = {s["youtubeId"]: s for s in json.loads(SERMONS_JSON.read_text(encoding="utf-8"))["sermons"]}
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}
    root = ET.fromstring(fetch(FEED))
    added = 0
    for e in root.findall("a:entry", ns):
        vid = e.findtext("yt:videoId", namespaces=ns)
        if not vid or vid in by_id:
            continue
        raw = (e.findtext("a:title", namespaces=ns) or "").strip()
        title, series = raw, None
        if " | " in raw:
            title, tail = raw.rsplit(" | ", 1)
            series = re.sub(r"\s+Series$", "", tail.strip()) or None
        pub = datetime.fromisoformat(e.findtext("a:published", namespaces=ns)).astimezone(timezone(timedelta(hours=-6)))  # Central standard time; no tzdata on Windows Python
        desc = (e.findtext("media:group/media:description", namespaces=ns) or "").strip().split("\n")[0]
        # dated to the day it was preached (preached_date), not the upload day
        by_id[vid] = {"youtubeId": vid, "title": title.strip(), "series": series, "speaker": None,
                      "date": preached_date(title, pub.date()), "uploaded": pub.date().isoformat(), "summary": desc[:300], "source": "youtube-feed"}
        added += 1
    for s in by_id.values():  # house style: no em dashes in anything published
        for k, v in s.items():
            if isinstance(v, str):
                s[k] = re.sub(r"\s*\u2014\s*", ", ", v)
    redate_sermons(list(by_id.values()))
    sermons = sorted(by_id.values(), key=lambda s: (s["date"], s["youtubeId"]), reverse=True)
    SERMONS_JSON.parent.mkdir(parents=True, exist_ok=True)
    SERMONS_JSON.write_text(json.dumps({"feed": FEED, "count": len(sermons), "sermons": sermons}, ensure_ascii=False, indent=1),
                            encoding="utf-8", newline="\n")
    print(f"sermons.json: {len(sermons)} messages ({added} new from the YouTube feed)")
    return sermons


def nice_date(iso: str) -> str:
    y, m, d = (int(x) for x in iso[:10].split("-"))
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    return f"{months[m - 1]} {d}, {y}"


BROWSER_JS = r"""
(function(){
  var root = document.getElementById('rise-sermons'); if (!root) return;
  // Phones show 6 before "Show more", desktop 12 (2026-11-25). The HTML ships 12 visible for no-JS readers.
  var PAGE = window.matchMedia('(max-width: 639px)').matches ? %d : %d, shown = PAGE, active = null, q = '';
  var cards = [].slice.call(root.querySelectorAll('[data-sermon]'));
  var input = root.querySelector('input[type=search]'), count = root.querySelector('[data-count]');
  var more = root.querySelector('[data-more]'), none = root.querySelector('[data-none]'), toggle = root.querySelector('[data-all-series]');
  var chips = [].slice.call(root.querySelectorAll('[data-chip]'));
  var ON = ['bg-mist','text-ink'], OFF = ['bg-ink-2','text-mist/85','hover:bg-ink-3'];
  function render(){
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean), n = 0;
    cards.forEach(function(c){
      var ok = (!active || c.getAttribute('data-series') === active) && terms.every(function(t){ return c.getAttribute('data-hay').indexOf(t) >= 0; });
      if (ok) n++;
      c.hidden = !(ok && n <= shown);
    });
    count.textContent = n + (n === 1 ? ' message' : ' messages');
    more.hidden = shown >= n; none.hidden = n !== 0;
    chips.forEach(function(b){ var on = (b.getAttribute('data-chip') || null) === active; b.setAttribute('aria-pressed', on ? 'true' : 'false');
      ON.forEach(function(k){ b.classList.toggle(k, on); }); OFF.forEach(function(k){ b.classList.toggle(k, !on); }); });
  }
  input.addEventListener('input', function(){ q = input.value; shown = PAGE; render(); });
  chips.forEach(function(b){ b.addEventListener('click', function(){ active = b.getAttribute('data-chip') || null; shown = PAGE; render(); }); });
  more.addEventListener('click', function(){ shown += PAGE; render(); });
  if (toggle) toggle.addEventListener('click', function(){
    var open = toggle.getAttribute('aria-expanded') !== 'true'; toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    chips.forEach(function(b){ if (b.hasAttribute('data-extra')) b.hidden = !open; });
    toggle.textContent = open ? 'Fewer series' : toggle.getAttribute('data-label');
  });
  render();
})();
""" % (PAGE_SIZE_PHONE, PAGE_SIZE)


YOUTH_ADDITIONS = HERE / "youth" / "additions.html"
YOUTH_EMAIL = "youth@risechurchtx.com"


def _youth_blocks() -> dict:
    """Split youth/additions.html (draft, 2026-11-25) into its lettered blocks: '<!-- A. ...' up to the next '<!-- X.'."""
    src = YOUTH_ADDITIONS.read_text(encoding="utf-8")
    marks = list(re.finditer(r"<!-- ([A-I])\. ", src))
    if [m.group(1) for m in marks] != list("ABCDEFGHI"):
        raise SystemExit("FAIL: youth/additions.html lost its A to I block markers; update youth_main()")
    out = {}
    for i, m in enumerate(marks):
        body = src[m.start():marks[i + 1].start() if i + 1 < len(marks) else len(src)]
        out[m.group(1)] = re.sub(r"<!--.*?-->", "", body, flags=re.S).strip()
    return out


def _swap(s: str, old: str, new: str, what: str) -> str:
    if s.count(old) != 1:
        raise SystemExit(f"FAIL: youth: {what}: expected one match, found {s.count(old)}; the draft or the sage page changed")
    return s.replace(old, new)


def youth_main(main_html: str) -> tuple:
    """Merge the approved parts of youth/additions.html into the youth page (2026-11-25).
    The rule (2026-11-25): only what the ORIGINAL old /youth page had, plus the redesign's existing youth content.
    In: A hero CTAs (old "Plan Your Visit" form 746789), B location line, C what a night looks like, G for parents,
        H two extra questions (grades, pick-up; the first-night answer without check-in specifics).
    Out: D coming-up events and E camp (not on the old page), F year rhythm, the text line, the parents photo,
        check-in and safety specifics, leaders, the serve-team form. Open questions go to the youth team, no placeholders.
    Contact email is youth@risechurchtx.com, as the old page used."""
    b = _youth_blocks()
    m = main_html
    # A. hero buttons
    m = re.sub(r'<div class="mt-8 flex flex-wrap gap-3"><a href="https://www\.instagram\.com/riseyouthtx/".*?</a></div>',
               lambda _: re.sub(r">\s+<", "><", b["A"]), m, count=1, flags=re.S)
    if "people/forms/746789" not in m:
        raise SystemExit("FAIL: youth: hero CTA row not replaced; the sage hero changed")
    # B. location under the Sunday nights list
    m = _swap(m, "</dd></div></dl></div>", "</dd></div></dl>" + b["B"] + "</div>", "Sunday nights </dl>")
    # C. what a night looks like, without check-in specifics
    c = _swap(b["C"], "A trained volunteer walks your student through check-in.", "A volunteer gets your student settled in.", "C step 1")
    # G. parents: no photo (unapproved), no text line (unconfirmed); single column
    g = re.sub(r"<img [^>]*DSCF3103[^>]*/>\s*", "", b["G"])
    g = _swap(g, "grid gap-10 pb-14 lg:grid-cols-2 lg:items-center", "pb-14", "G layout")
    g = re.sub(r"<li><strong class=\"text-white\">Weekly text updates:</strong>.*?</li>\s*", "", g, flags=re.S)
    if "210-985-9854" in g:
        raise SystemExit("FAIL: youth: text line still in G")
    # H. extra questions: drop the text-line one, keep check-in out of the first-night answer
    h = [d for d in re.findall(r"<details.*?</details>", b["H"], flags=re.S) if "stay in the loop" not in d]
    h = [_swap(d, " Students move up from Rise Kids the summer before 6th grade, on Move Up Sunday.", "", "H grades")
         if "What grades" in d else d for d in h]
    h = [_swap(d, "We connect your student with one of our trained volunteers, who walks them through check-in, introduces them to students their age and hangs out with them during service.",
               "A volunteer introduces your student to students their age and hangs out with them during service.", "H first night")
         if "first night" in d else d for d in h]
    if len(h) != 3:
        raise SystemExit(f"FAIL: youth: expected 3 extra questions, got {len(h)}")
    tidy = lambda s: re.sub(r">\s+<", "><", s)
    m = _swap(m, '<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 pb-20"><div class="mb-10 max-w-3xl"><h2 class="display text-[clamp(2.4rem,6vw,4.5rem)] text-bone">First night questions',
              tidy(c + g) + '<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 pb-20"><div class="mb-10 max-w-3xl"><h2 class="display text-[clamp(2.4rem,6vw,4.5rem)] text-bone">First night questions',
              "insert before First night questions")
    last_q = "a team member will get them connected.</p></details>"
    m = _swap(m, last_q, last_q + "".join(h), "append questions")
    m = m.replace("mailto:hello@risechurchtx.com?subject=Rise%20Youth", f"mailto:{YOUTH_EMAIL}?subject=Rise%20Youth")
    return m, ""


def watch_main(main_html: str, sermons: list) -> str:
    """Watch: the redesign's layout (hero, latest message, SermonBrowser) rendered from sermons.json at build time,
    with the live playlist embed as the player, podcast buttons, and a Past series playlist grid below."""
    hero = sections(main_html)[0]
    if "<h1" not in hero:
        raise SystemExit("FAIL: watch: first block of <main> is not the hero; the sage page changed, update watch_main()")
    hero = hero.replace("The latest message, every series, and the full audio archive.",
                        "The latest message, every series, and the podcast.")
    esc = htmlmod.escape
    ext = '<span class="sr-only"> (opens in a new tab)</span>'
    new_tab = 'target="_blank" rel="noopener noreferrer"'
    first = sermons[0]
    meta = " / ".join(x for x in (first["series"], first["speaker"]) if x)
    latest = (
        '<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 grid gap-8 py-12 lg:grid-cols-[1.6fr_1fr] lg:items-center">'
        f'<div class="relative aspect-video w-full overflow-hidden rounded-2xl bg-ink-3"><iframe src="https://www.youtube-nocookie.com/embed/videoseries?list={PLAYLIST}" title="Latest Rise Church message" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen style="position:absolute;inset:0;width:100%;height:100%;border:0"></iframe></div>'
        f'<div><p class="eyebrow">Latest · {nice_date(first["date"])}</p><h2 class="display mt-2 text-4xl text-white">{esc(first["title"])}</h2>'
        + (f'<p class="mt-3 text-mist/80">{esc(meta)}</p>' if meta else "")
        + f'<div class="mt-5 flex flex-wrap gap-3"><a class="btn btn-light" href="https://www.youtube.com/watch?v={first["youtubeId"]}" {new_tab}>{home.brand_icon("youtube")}Watch on YouTube{ext}</a></div>'
        + home.listen_line(ext) + '</div></div>')
    # Series chips: newest series first, as getSeries() sorted by latest date.
    order = []
    for s in sermons:
        if s["series"] and s["series"] not in order:
            order.append(s["series"])
    chip_cls = "shrink-0 rounded-full px-4 py-2 text-sm font-semibold"
    chips = f'<button type="button" data-chip="" aria-pressed="true" class="{chip_cls} bg-mist text-ink">All series</button>'
    for i, name in enumerate(order):
        extra = " data-extra hidden" if i >= CHIPS else ""
        label = re.sub(r"_{2,}", "…", name)
        chips += f'<button type="button" data-chip="{esc(name)}"{extra} aria-pressed="false" class="{chip_cls} bg-ink-2 text-mist/85 hover:bg-ink-3">{esc(label)}</button>'
    if len(order) > CHIPS:
        lab = f"All {len(order)} series"
        chips += f'<button type="button" data-all-series data-label="{lab}" aria-expanded="false" class="{chip_cls} text-mist underline decoration-crimson underline-offset-4">{lab}</button>'
    cards = []
    for i, s in enumerate(sermons):
        hay = " ".join(x for x in (s["title"], s["series"], s["speaker"], s["summary"]) if x).lower()
        series_txt = (" · " + esc(s["series"])) if s["series"] else ""
        cards.append(
            f'<a class="group block" data-sermon data-series="{esc(s["series"] or "")}" data-hay="{esc(hay)}"{" hidden" if i >= PAGE_SIZE else ""} '
            f'href="https://www.youtube.com/watch?v={s["youtubeId"]}" {new_tab}>'
            '<div class="relative aspect-video overflow-hidden rounded-lg bg-ink-3"><img alt="" loading="lazy" decoding="async" class="object-cover transition-transform duration-300 group-hover:scale-[1.03]" '
            f'style="position:absolute;height:100%;width:100%;left:0;top:0;right:0;bottom:0;color:transparent" src="https://i.ytimg.com/vi/{s["youtubeId"]}/hqdefault.jpg">'
            f'<span style="position:absolute;left:10px;bottom:10px">{home.yt_use(22)}</span></div>'
            f'<p class="mt-4 text-sm text-mist/70">{nice_date(s["date"])}{series_txt}</p>'
            f'<h3 class="mt-1 text-lg font-bold leading-snug text-white group-hover:underline group-hover:decoration-crimson group-hover:underline-offset-4">{esc(s["title"])}{ext}</h3>'
            + (f'<p class="mt-0.5 text-sm text-mist/75">{esc(s["speaker"])}</p>' if s["speaker"] else "") + "</a>")
    browser = (
        '<section id="rise-sermons" aria-labelledby="all-messages"><div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">'
        '<h2 id="all-messages" class="display text-3xl text-white sm:text-4xl">All messages</h2><label class="w-full sm:w-80"><span class="sr-only">Search messages</span>'
        '<input type="search" placeholder="Search by title, topic or speaker" class="min-h-12 w-full rounded-full bg-ink-2 px-5 text-base text-white placeholder:text-mist/50 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal"></label></div>'
        f'<div class="-mx-4 mt-5 flex gap-2 overflow-x-auto px-4 pb-2 sm:mx-0 sm:flex-wrap sm:px-0" role="group" aria-label="Filter by series">{chips}</div>'
        f'<p class="mt-4 text-sm text-mist/60" aria-live="polite" data-count>{len(sermons)} messages</p>'
        f'<div class="mt-6 grid gap-x-6 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">{"".join(cards)}</div>'
        '<p class="mt-6 text-mist/80" data-none hidden>No messages match. Try a different word or clear the series filter.</p>'
        f'<button type="button" class="btn btn-ghost mt-10" data-more{"" if len(sermons) > PAGE_SIZE else " hidden"}>Show more messages</button></section>')
    playlists = json.loads(PLAYLISTS_JSON.read_text(encoding="utf-8"))
    pcards = []
    for title, pid in playlists.items():
        if title in NOT_SERIES:
            continue
        label = re.sub(r"\s+Series$", "", title).rstrip(".")
        sp = SERIES_PAGES.get(title)
        if sp:
            # Featured: two columns wide and two rows tall, the series art (16:9, never cropped) in the sermon-card frame.
            pcards.insert(0,
                f'<div class="group flex flex-col gap-3 overflow-hidden rounded-lg bg-ink-2 p-5 col-span-2" style="grid-row:span 2">'
                f'<a class="relative block aspect-video overflow-hidden rounded-lg bg-ink-3" href="{sp["url"]}" tabindex="-1" aria-hidden="true">'
                f'<img alt="{esc(sp["alt"])}" loading="lazy" decoding="async" src="{sp["art"]}" '
                'style="position:absolute;height:100%;width:100%;left:0;top:0;right:0;bottom:0;object-fit:cover"></a>'
                f'<span class="eyebrow">Series</span><a class="display text-xl text-white" href="{sp["url"]}">{esc(label)}</a>'
                f'<a class="text-sm font-semibold text-mist/75" href="https://www.youtube.com/playlist?list={pid}" {new_tab} style="display:inline-flex;align-items:center;gap:8px">'
                f'{home.brand_icon("youtube")}Playlist{ext}</a></div>')
            continue
        pcards.append(
            # RHYTHM 2026-11-25: text cards, no empty 16:9 frame; two-up on phones, four-up on desktop.
            f'<a class="group flex flex-col gap-3 overflow-hidden rounded-lg bg-ink-2 p-5 transition-colors hover:bg-ink-3" href="https://www.youtube.com/playlist?list={pid}" {new_tab}>'
            f'<span class="eyebrow">Series</span><span class="display text-xl text-white">{esc(label)}</span>'
            f'<span class="text-sm font-semibold text-mist/75 group-hover:underline group-hover:decoration-crimson group-hover:underline-offset-4" style="display:inline-flex;align-items:center;gap:8px">{home.brand_icon("youtube")}Playlist{ext}</span></a>')
    grid = (
        '<section aria-labelledby="past-series" class="mt-16"><div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">'
        '<h2 id="past-series" class="display text-3xl text-white sm:text-4xl">Past series</h2>'
        f'<a href="{YT_CHANNEL}" {new_tab} class="btn btn-ghost">{home.brand_icon("youtube")}YouTube channel{ext}</a></div>'
        f'<div class="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">{"".join(pcards)}</div>'
        # 2026-11-29: the archive of every series since 2025 with its notes and downloads (pages/series).
        '<p class="mt-8"><a class="font-semibold text-white underline decoration-crimson underline-offset-4" href="/series">'
        'See every series and its resources &rarr;</a></p></section>')
    return "<main>" + home.YT_SPRITE + hero + latest + f'<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 pb-20">{browser}{grid}</div></main>'


def watch_blocks() -> str:
    """The Watch page's body for the page-system `sermons` component (phase 3): latest message, the searchable list and
    the Past series grid from watch_main(), without its hero and outer wrapper (the component's section wraps it).
    Headings move onto the ladder: each H2 gets an eyebrow and the 48px split-row size."""
    sermons = refresh_sermons() if SERMONS_REFRESH else json.loads(SERMONS_JSON.read_text(encoding="utf-8"))["sermons"]
    h = source("watch", False)
    m = watch_main(h[h.index("<main"):h.index("</main>") + len("</main>")], sermons)
    start = m.index('<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 grid gap-8 py-12')
    body = m[start:m.rindex("</main>")]
    h2 = "display ps-h2 text-3xl sm:text-5xl"
    for old, new in [
        ('<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 grid gap-8 py-12 lg:grid-cols-[1.6fr_1fr] lg:items-center">',
         '<div class="ps-latest grid gap-8 lg:grid-cols-[1.6fr_1fr] lg:items-center">'),
        ('<h2 class="display mt-2 text-4xl text-white">', f'<h2 class="{h2} ps-mt-3">'),
        ('<div class="mx-auto w-full max-w-7xl px-5 sm:px-8 pb-20">', '<div class="ps-watch">'),
        ('<h2 id="all-messages" class="display text-3xl text-white sm:text-4xl">All messages</h2>',
         f'<div><p class="eyebrow">Messages</p><h2 id="all-messages" class="{h2} ps-mt-3">All messages</h2></div>'),
        ('<h2 id="past-series" class="display text-3xl text-white sm:text-4xl">Past series</h2>',
         f'<div><p class="eyebrow">Playlists</p><h2 id="past-series" class="{h2} ps-mt-3">Past series</h2></div>'),
        ('class="relative aspect-video w-full overflow-hidden rounded-2xl bg-ink-3"', 'class="relative aspect-video w-full overflow-hidden rounded-lg bg-ink-3"'),
    ]:
        if body.count(old) != 1:
            raise SystemExit(f"FAIL: watch_blocks: expected one {old[:70]!r}, found {body.count(old)}; watch_main changed")
        body = body.replace(old, new)
    return home.YT_SPRITE + body.replace('<section aria-labelledby="past-series" class="mt-16">', '<section aria-labelledby="past-series" class="ps-past">')


# ---------------------------------------------------------------- page CSS and script

OVERRIDES = """
/* Inner page: hide the native 7.1 sections and footer; the redesign renders instead. */
#page-regions, #sections, #footer-sections { display: none !important; }
body { background: #0e1114 !important; }
/* Neutralise Squarespace's heading/paragraph typography inside the redesign; :where keeps it weaker than the redesign's classes. */
:where(#rise-page) :is(h1,h2,h3,h4,h5,h6,p,a,span,li,summary,dt,dd) { letter-spacing: normal; text-transform: none; font-family: inherit; }
:where(#rise-page) :is(h1,h2,h3,h4,h5,h6) { font-size: inherit; line-height: inherit; font-weight: inherit; color: inherit; margin: 0; }
:where(#rise-page) :is(p,ul,ol,dl,dd,figure,blockquote) { margin: 0; }
:where(#rise-page) :is(ul,ol) { padding: 0; }
/* Squarespace sets overflow-wrap:break-word, which splits display words mid-word on phones. */
#rise-page, #rise-page * { overflow-wrap: normal; word-break: normal; }
#rise-page .photo-type { white-space: nowrap; }
@media (max-width: 639px) { #rise-page .photo-type { font-size: 25vw; } }
html { font-size: 16px !important; }
/* Squarespace leaves form fields content-box, so w-full + padding overflowed the 390 layout (search on /past-message-series). */
#rise-page *, #rise-page *::before, #rise-page *::after { box-sizing: border-box; }
#rise-page { font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }
/* RHYTHM 2026-11-25: see ops/website-strategy/2026-11-25-spacing-review.md */
/* Photo heroes (visit, groups, next-steps, about, missions): cap the photo at 5:4 so it no longer sets an 815px hero. */
@media (min-width:1024px){ #rise-page > section:first-child .lg\\:aspect-\\[4\\/5\\]{ aspect-ratio:5/4; } }
@media (min-width:640px){ #rise-page[data-page=next-steps] .first\\:border-t-0.sm\\:py-20{ padding-block:4rem; } }
@media (max-width:639px){
  #rise-page > .pb-20{ padding-bottom:4rem; }
  #rise-page .mt-16.grid.sm\\:grid-cols-3{ display:flex; gap:12px; overflow-x:auto; scroll-snap-type:x mandatory; margin-inline:-20px; padding-inline:20px; scroll-padding-inline:20px; scrollbar-width:none; }
  #rise-page .mt-16.grid.sm\\:grid-cols-3::-webkit-scrollbar{ display:none; }
  #rise-page .mt-16.grid.sm\\:grid-cols-3 > *{ flex:0 0 78%; scroll-snap-align:start; }
}
"""


def page_css(css: str, slug: str) -> str:
    css = re.sub(r"@font-face\{[^}]*\}", "", css)
    css = css.replace("var(--font-archivo)", "Archivo")
    css = home.unlayer(css)
    css = re.sub(r"url\((/(?:brand|sunday|people|partners|content)/[^)]+)\)", lambda m: f"url({image(m.group(1), slug)})", css)
    return css + OVERRIDES + home.DISPLAY_CSS + home.FOOTER_CSS


def injection(css: str, markup: str, slug: str, extra_js: str = "") -> str:
    return (
        f"<!-- rise-page {slug}: built by pages/build_page.py -->"
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap" rel="stylesheet">'
        "<style>" + css + "</style>"
        # Crawlable text (seo/crawlable-text.md, Fix A): the page is literal HTML in the raw response, so crawlers that do
        # not run JavaScript read the same copy people see. A <div> ends <head> for the parser, so it lands at the top of
        # <body> (the page injection is the last thing in Squarespace's <head>); the script only moves it into place.
        + markup +
        "<script>(function(){function go(){var p=document.getElementById('rise-page');"
        "var s=document.getElementById('page-regions')||document.getElementById('sections');"
        "if(p&&s&&p.nextElementSibling!==s){s.parentNode.insertBefore(p,s);}"
        + home.EVENTS_JS + extra_js +
        "}if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',go);}else{go();}})();</script>"
    )


# ---------------------------------------------------------------- checks

def css_classes(css: str) -> set:
    sel = re.findall(r"\.((?:\\.|[A-Za-z0-9_-])+)", css)
    return {re.sub(r"\\(.)", r"\1", s) for s in sel}


def check(slug: str, route: str, markup: str, inject: str, known: set, src_main: str):
    problems = []
    for bad, why in [("/_next/", "leftover Next.js asset"), ("Ask Rise", "Ask Rise chat"), ("\u2014", "em dash"), ("Test site", "test-site banner")]:
        if bad in inject or bad in markup:
            problems.append(why)
    if re.search(r'(?:src|href)="/(?!/)[^"]*\.(?:jpe?g|png|webp|gif|svg)"', markup) or re.search(r"(?<!bg-\[)url\(/", markup):
        problems.append("relative image path left in markup")
    for t in re.findall(r'href="(/[^"]*)"', markup):
        if t.split("#")[0] not in set(home.LINKS.values()) | set(home.ANCHOR_LINKS.values()) | home.LIVE_EVENTS:
            problems.append(f"internal link {t} is not a live slug")
    if problems:
        raise SystemExit(f"FAIL: {slug}: " + "; ".join(sorted(set(problems))))
    # External links must survive byte-identical.
    ext = lambda s: set(re.findall(r'href="((?:https?:|tel:|mailto:)[^"]*)"', s))
    if route != "watch":
        missing = ext(src_main) - ext(markup)
        if missing:
            raise SystemExit(f"FAIL: {slug}: external links changed or dropped: {sorted(missing)}")
    unknown = set()
    for cls in re.findall(r'class="([^"]*)"', markup):
        for c in cls.split():
            if c not in known and not c.startswith("group"):
                unknown.add(c)
    return sorted(unknown)


def give_links(markup: str) -> list:
    found = re.findall(r'href="(https://pushpay\.com[^"]*)"', markup)
    if set(found) != GIVE_URLS:
        raise SystemExit(f"FAIL: give: Pushpay links {sorted(set(found))} differ from GIVE_URLS {sorted(GIVE_URLS)}")
    return found


# ---------------------------------------------------------------- build

def preview(slug: str, inject: str) -> str:
    """Site-wide header + this page's real injection script, against a stand-in #page-regions."""
    header = (SQ / "site" / "site-header.html").read_text(encoding="utf-8")
    body = TOKEN_RE.sub(lambda m: "../../assets/pending/" + m.group(1), inject)
    # Preview only: eager images, so a headless full-page screenshot does not race lazy loading below the fold.
    body = body.replace('loading="lazy"', 'loading="eager"')
    return ("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>preview {slug}</title>{header}</head><body style='margin:0'><main><div id='page-regions'>native sections (hidden)</div></main>{body}</body></html>")


def build(route: str, refresh: bool) -> dict:
    slug = PAGES[route]
    if (HERE / slug / "page.yaml").is_file():
        raise SystemExit(f"REFUSED: /{slug} is built from pages/{slug}/page.yaml by build_spec.py (page system phase 3); "
                         f"run python -I pages/build_spec.py {slug}. build_page.py would overwrite its inject.html with the legacy page.")
    h = source(route, refresh)
    css = stylesheet(h, refresh)
    src_main = h[h.index("<main"):h.index("</main>") + len("</main>")]
    extra_js = ""
    if route == "youth":
        src_main, extra_js = youth_main(src_main)
    if route == "watch":
        sermons = refresh_sermons() if SERMONS_REFRESH else json.loads(SERMONS_JSON.read_text(encoding="utf-8"))["sermons"]
        main_html, extra_js = watch_main(src_main, sermons), BROWSER_JS
    else:
        main_html = src_main
    inner = main_html[main_html.index(">") + 1:main_html.rindex("</main>")]
    # The page's own footer: its closing CTA is page-specific (Visit gets "Take your next step"); clean() swaps in the
    # replacement footer photo exactly as the homepage does.
    footer = home.site_footer(h[h.index("<footer"):h.index("</footer>") + len("</footer>")])
    # Round 3 house style (home.house): RISE in caps, times as 8a / 5p-6:30p, on text nodes only.
    markup = home.house(clean(f'<div id="rise-page" data-page="{slug}" class="bg-ink text-mist">' + inner + footer + "</div>", slug))
    pcss = page_css(css, slug)
    inject = injection(pcss, markup, slug, extra_js)
    unknown = check(slug, route, markup, inject, css_classes(css + home.FOOTER_CSS), home.house(clean(src_main, slug)))
    out = HERE / slug
    (out / "qa").mkdir(parents=True, exist_ok=True)
    (out / "inject.html").write_text(inject, encoding="utf-8", newline="\n")
    (out / "preview.html").write_text(preview(slug, inject), encoding="utf-8", newline="\n")
    info = {"slug": slug, "bytes": len(inject), "tokens": sorted(set(TOKEN_RE.findall(inject))), "unknown_classes": unknown}
    if route == "give":
        info["give_links"] = give_links(markup)
    return info


def main(argv):
    global SERMONS_REFRESH
    refresh = "--fetch" in argv
    if refresh and "--from-vercel" not in argv:
        raise SystemExit("REFUSED: --fetch would overwrite the frozen sources in pages/_src/ with the Vercel redesign and discard every "
                         "edit made since 2026-11-25. The church site is the source of truth now: edit pages/_src/<route>.html instead "
                         "(see README.md). If you really mean to re-import from Vercel, pass "
                         "--fetch --from-vercel and review the git diff of pages/_src/ before building.")
    SERMONS_REFRESH = "--sermons" in argv
    strict = "--strict" in argv
    want = [a for a in argv if not a.startswith("--")]
    rev = {v: k for k, v in PAGES.items()}
    routes = [rev.get(a, a) for a in want] or [r for r in PAGES if not (HERE / PAGES[r] / "page.yaml").is_file()]
    if not routes:
        print("every sage page is built from its page.yaml now: python -I pages/build_spec.py <slug>")
    for r in routes:
        if r not in PAGES:
            raise SystemExit(f"unknown page {r}; choose from {sorted(PAGES)} or {sorted(PAGES.values())}")
    for r in routes:
        info = build(r, refresh)
        print(f"{info['slug']:<20} inject {info['bytes']:>7,} B  pending {len(info['tokens'])}"
              + (f"  classes-not-in-css {info['unknown_classes']}" if info["unknown_classes"] else "")
              + (f"\n  give links: {info['give_links']}" if "give_links" in info else ""))
    # needs-upload.txt covers every page, so rescan all built pages rather than only this run's.
    PENDING.mkdir(parents=True, exist_ok=True)
    need = {}
    for slug in PAGES.values():
        f = HERE / slug / "inject.html"
        if f.exists():
            for name in TOKEN_RE.findall(f.read_text(encoding="utf-8")):
                need.setdefault(name, set()).add(slug)
    lines = ["# Images the inner pages need that are not in assets/urls.json yet.",
             "# Upload each file from assets/pending/ to Squarespace Custom Files, add \"<name>\": \"<url>\" under \"out\" in",
             "# assets/urls.json, then rebuild: python pages/build_page.py",
             "# Until then inject.html carries the token {{rise-asset:<name>}} where the URL goes.",
             "# name | original | pages"]
    for name in sorted(need):
        original = PENDING / name
        if not original.is_file():
            raise SystemExit(f"FAIL: pending image {name} is used by {sorted(need[name])} but {original} is missing; put the file there")
        lines.append(f"{name} | {original.relative_to(SQ).as_posix()} | {', '.join(sorted(need[name]))}")
    (HERE / "needs-upload.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"needs-upload.txt: {len(need)} image(s) pending")
    if strict and need:
        raise SystemExit("FAIL (--strict): images still pending upload: " + ", ".join(sorted(need)))


if __name__ == "__main__":
    main(sys.argv[1:])
