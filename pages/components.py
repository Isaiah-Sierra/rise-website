"""Page-system component library (phase 2). Spec: docs/page-system-design.md.

A page is data (pages/<slug>/page.yaml); this module holds every bit of markup, CSS, spacing, radius and type. A page
author never writes CSS. Each component validates its inputs and raises SpecError with the field to change.

Rendering rules shared by every component:
  - Content width: max-w-7xl px-5 sm:px-8 (WRAP).
  - Every section has a tone. The page base tone needs no band; the build refuses two adjacent sections in the same
    tone after the hero, so the page alternates the way the reference churches do (spec section 4, "tones").
    A toned section takes band spacing (py-16 sm:py-24 = 64 phone / 96 desktop).
  - Photos are 8px radius and sit in slots of a declared ratio; the build refuses a photo whose native ratio needs more
    than 15% crop (0% for art with baked-in text).
  - H1 89px desktop / 40px phone; full-width H2 72 / 38.4 with no eyebrow; split-row H2 48 / 30 with an eyebrow.

Tokens live here and are mirrored in qa/lint_page.py.
"""
import html as htmlmod
import re
import urllib.parse

esc = htmlmod.escape


class SpecError(Exception):
    pass


# ---------------------------------------------------------------- tokens (spec section 3)

WRAP = "mx-auto w-full max-w-7xl px-5 sm:px-8"
H1_CLS = "display ps-h1 text-[clamp(2.5rem,9.5vw,8.5rem)] lg:text-[clamp(3rem,6.2vw,6.5rem)]"   # 40 phone / 89 desktop
H2_FULL = "display ps-h2 text-[clamp(2.4rem,6vw,4.5rem)]"                                         # 38.4 / 72, no eyebrow
H2_SPLIT = "display ps-h2 text-3xl sm:text-5xl"                                                   # 30 / 48, with eyebrow
SLOTS = {"landscape": 3 / 2, "portrait": 3 / 4, "wide": 16 / 9}
CROP_MAX = 0.15
NEW_TAB = 'target="_blank" rel="noopener noreferrer"'
EXT = '<span class="sr-only"> (opens in a new tab)</span>'
MAPS = "https://maps.google.com/?q=Rise+Church+13715+FM+1560+N+Helotes+TX+78023"  # build_page.clean() rewrites the host

# Themes: one palette per page (an event may take its art's palette; Sunday pages use "rise"). Tones are the section
# backgrounds a page may alternate between. "fg" is the text colour on that tone, "light" marks a light tone.
THEMES = {
    "rise": {
        "fonts": None,
        "tones": {"ink": {"bg": "#0e1114"}, "ink2": {"bg": "#151a1f"}, "navy": {"bg": "#243348"}, "crimson": {"bg": "#e00b40"},
                  "bone": {"bg": "#efe9de", "light": True}},
        "base": "ink", "accent": "#f44a6f", "accent_light": "#b0002c", "text": "#e7e3ea", "card": "#151a1f",
        "fill": "#e00b40", "fill_on": "#fff", "fill_hover": "#c20a37",
        "fill_light": "#e00b40", "fill_light_on": "#fff", "fill_light_hover": "#c20a37",
    },
    # WITNESS Advent series (/witness, 2026-11-28). Pastor Aaron's build guide: the site's own dark look (rise tones and
    # type), with one series accent, gold #F3D27A, on eyebrows, solid buttons and tags. The earlier WITNESS Christmas Eve
    # palette (navy night, Cormorant) was retired with that page and no live page used it; this entry replaces it.
    "witness": {
        "fonts": None,
        "tones": {"ink": {"bg": "#0e1114"}, "ink2": {"bg": "#151a1f"}, "navy": {"bg": "#243348"}},
        "base": "ink", "accent": "#f3d27a", "accent_light": "#7a5c10", "text": "#e7e3ea", "card": "#151a1f",
        "fill": "#f3d27a", "fill_on": "#0e1114", "fill_hover": "#f7e0a3",
        "fill_light": "#0e1114", "fill_light_on": "#fff", "fill_light_hover": "#243348",
    },
    # the creative director's final Christmas Eve art ("Christmas Eve / Come and see.", creative team, 2026-11-25): a nativity tapestry on
    # a navy-charcoal sky, warm gold starlight, cream script, a muted deep red seal. Dark bands are navy gradients with the
    # site's film grain; the light band is warm parchment. Gold is the accent (eyebrows, chips, rules); red is used once.
    "nativity": {
        "fonts": {"link": "family=Great+Vibes&family=Cormorant+Garamond:wght@500;600;700",
                  "serif": "Cormorant Garamond", "script": "Great Vibes", "eyebrow_serif": True},
        "tones": {
            "night": {"bg": "#10151f", "paint": "linear-gradient(180deg,#121826 0%,#0d121b 100%)", "grain": True},
            "dusk": {"bg": "#18202e", "paint": "radial-gradient(120% 70% at 50% 0%,rgba(214,166,80,.13) 0%,rgba(214,166,80,0) 60%),"
                                               "linear-gradient(180deg,#1a2231 0%,#141b28 100%)", "grain": True},
            "parchment": {"bg": "#efe5d0", "paint": "radial-gradient(120% 80% at 50% 0%,#f8f1e3 0%,#ede2cb 70%)", "light": True},
        },
        "base": "night", "accent": "#d9a650", "accent_light": "#8a5d17", "text": "#efe6d4", "card": "#18202e", "red": "#7f2128", "ticket": "#141b28",
        "fill": "#d9a650", "fill_on": "#10151f", "fill_hover": "#e6b866",
        "fill_light": "#10151f", "fill_light_on": "#f3ead8", "fill_light_hover": "#1f2838",
    },
}

GRAIN = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E"
         "%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 1 "
         "0 0 0 0 1 0 0 0 0 1 0 0 0 .55 0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)'/%3E%3C/svg%3E\")")

ICONS = {
    "cal": 'M7 2h2v2h6V2h2v2h3a1 1 0 0 1 1 1v15a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h3V2zm12 8H5v9h14v-9z',
    "pin": 'M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z',
    "heart": 'M12 21s-7.5-4.6-9.6-9.1C1 8.8 2.9 5 6.6 5c2.1 0 3.6 1.2 4.4 2.5C11.8 6.2 13.3 5 15.4 5 19.1 5 21 8.8 19.6 11.9 17.5 16.4 12 21 12 21z',
    "clock": 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm1 10.4 3.6 2.1-1 1.7L11 13V6h2v6.4z',
    "dl": 'M11 3h2v9.6l3.3-3.3 1.4 1.4L12 16.4 6.3 10.7l1.4-1.4L11 12.6V3zM5 19h14v2H5z',
    "msg": 'M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2z',
    "copy": 'M8 2h11a2 2 0 0 1 2 2v13h-2V4H8V2zM4 6h11a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z',
}


def icon(name: str, size: int = 16) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="flex:none">'
            f'<path fill="currentColor" d="{ICONS[name]}"/></svg>')


# ---------------------------------------------------------------- context: what a component needs from the page

class Ctx:
    """Per-page context: theme, asset resolver, tag manifest, shared values ({times}, {url}), and the use log the static
    lint reads (every photo or graphic shown, with the slot it sits in)."""

    def __init__(self, page: dict, theme: str, resolve, tags: dict, dims, values: dict):
        if theme not in THEMES:
            raise SpecError(f"theme: {theme!r} is not one of {sorted(THEMES)}")
        self.page, self.theme_name, self.theme = page, theme, THEMES[theme]
        self.resolve, self.tags, self.dims, self.values = resolve, tags, dims, values
        self.uses = []          # (asset name, slot, where)
        self.notes = []         # build output lines (html escape hatch, etc.)
        self.js = []            # scripts components need (copy button)
        self.css = []           # CSS only some pages need (feature card, star fx), added once per page

    def text(self, s: str, where: str) -> str:
        """Plain text -> escaped HTML, with {times}/{url}/... filled in. Copy is plain text; the build applies house()."""
        if s is None:
            return ""
        if not isinstance(s, str):
            raise SpecError(f"{where}: expected text, got {type(s).__name__}")
        try:
            s = s.format(**self.values)
        except KeyError as e:
            raise SpecError(f"{where}: unknown value {{{e.args[0]}}}; define it at the top of page.yaml") from None
        if "—" in s:
            raise SpecError(f"{where}: em dash in copy; use a period or a comma")
        # A past-tense caption ("last year", "photos from", "last Christmas") must name a past year.
        if re.search(r"\b(last (year|christmas|easter)|photos from|recap of|looking back)\b", s, re.I):
            this_year = __import__("datetime").date.today().year
            future = [y for y in re.findall(r"\b(20\d\d)\b", s) if int(y) >= this_year]
            if future:
                raise SpecError(f"{where}: past-tense copy names {', '.join(future)} (this year or later): {s.strip()[:80]!r}")
        out = esc(s.strip())
        if "**" in out:
            out = re.sub(r"\*\*(.+?)\*\*", r'<strong class="ps-strong">\1</strong>', out)
        if "](" in out:
            out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: self.inline_link(m.group(1), htmlmod.unescape(m.group(2)), where), out)
        return out

    def inline_link(self, label: str, h: str, where: str) -> str:
        """[label](href) inside copy: a text link (underlined, accent decoration); external links open in a new tab."""
        href, ext = self.href(h, where)
        tab = f" {NEW_TAB}" if ext and not href.startswith(("tel:", "mailto:", "sms:")) else ""
        return f'<a class="ps-a" href="{esc(href)}"{tab}>{label}{EXT if tab else ""}</a>'

    def href(self, h: str, where: str) -> tuple:
        """Returns (href, is_external). 'maps' expands to the church's Maps URL."""
        if h == "maps":
            return MAPS, True
        if not isinstance(h, str) or not h:
            raise SpecError(f"{where}: href missing")
        if h.startswith("/") or h.startswith("#"):
            return h, False
        if re.match(r"^(https?:|sms:|tel:|mailto:)", h):
            return h, h.startswith("http")
        raise SpecError(f"{where}: href {h!r} must start with /, #, https:, sms:, tel:, mailto: or be 'maps'")

    def img(self, name: str, slot: str, where: str, cls: str = "", eager: bool = False, alt: str = None) -> str:
        t = self.tags.get(name.lower())
        if t is None:
            raise SpecError(f"{where}: {name} is not in assets/tags.json; tag it at upload (kind, topic, subject, w, h, alt)")
        w, h = self.dims(name, t)
        ratio = w / h
        if slot != "native":
            want = SLOTS[slot]
            crop = 1 - min(ratio / want, want / ratio)
            limit = 0.02 if t.get("has_text") else CROP_MAX
            if crop > limit:
                raise SpecError(f"{where}: {name} is {w}x{h} ({ratio:.2f}); the {slot} slot ({want:.2f}) would crop {crop:.0%} "
                                f"(max {limit:.0%}). Use a photo closer to {want:.2f}, or another slot.")
        self.uses.append((name.lower(), slot, where))
        a = t.get("alt", "") if alt is None else alt
        load = 'fetchpriority="high" decoding="async"' if eager else 'loading="lazy" decoding="async"'
        return (f'<img src="{self.resolve(name)}" alt="{esc(a)}" width="{w}" height="{h}" {load}'
                + (f' class="{cls}"' if cls else "") + ">")

    def buttons(self, items, where: str, max_n: int = 2, on_light: bool = False) -> str:
        if items is None:
            return ""
        if not isinstance(items, list) or not 1 <= len(items) <= max_n:
            raise SpecError(f"{where}: buttons must be a list of 1 to {max_n}")
        out = []
        for k, b in enumerate(items):
            w = f"{where}.buttons[{k}]"
            kinds = [x for x in ("primary", "ghost", "light", "dark") if x in b]
            if len(kinds) != 1:
                raise SpecError(f"{w}: give exactly one of primary / ghost / light / dark (the label)")
            kind = kinds[0]
            unknown = set(b) - {kind, "href", "new_tab", "icon"}
            if unknown:
                raise SpecError(f"{w}: unknown key(s) {sorted(unknown)}")
            href, ext = self.href(b.get("href"), w)
            if kind == "ghost" and on_light:
                kind = "ghost-light"
            cls = {"primary": "btn btn-primary", "ghost": "btn btn-ghost", "ghost-light": "btn btn-ghost ps-btn-on-light",
                   "light": "btn btn-light", "dark": "btn btn-dark"}[kind]
            newtab = ext or b.get("new_tab")
            ico = icon(b["icon"], 18) if b.get("icon") in ICONS else ""
            if b.get("icon") in ("instagram", "facebook", "youtube"):
                import build_page  # the site's brand marks live in home/build.py (mono_icon)
                ico = build_page.home.mono_icon(b["icon"], 18)
            elif b.get("icon") and not ico:
                raise SpecError(f"{w}.icon: {b['icon']!r} is not one of {sorted(ICONS) + ['instagram', 'facebook', 'youtube']}")
            out.append(f'<a class="{cls}" href="{esc(href)}"' + (f" {NEW_TAB}" if newtab else "") + f">{ico}{self.text(b[kind], w)}"
                       + (EXT if newtab else "") + "</a>")
        return '<div class="ps-btns">' + "".join(out) + "</div>"


def need(d: dict, keys: list, where: str, optional: list = ()):
    if not isinstance(d, dict):
        raise SpecError(f"{where}: expected a mapping of inputs")
    missing = [k for k in keys if k not in d or d[k] in (None, "", [])]
    if missing:
        raise SpecError(f"{where}: missing required input(s) {missing}")
    unknown = set(d) - set(keys) - set(optional) - {"tone", "id"}
    if unknown:
        raise SpecError(f"{where}: unknown input(s) {sorted(unknown)}; allowed: {sorted(set(keys) | set(optional) | {'tone', 'id'})}")
    if "id" in d and not re.fullmatch(r"[a-z][a-z0-9-]*", str(d["id"])):
        raise SpecError(f"{where}.id: {d['id']!r} must be lowercase letters, digits and hyphens (it is the #anchor)")


def section(ctx: Ctx, tone: str, inner: str, kind: str, label: str = "", sid: str = "") -> str:
    lab = f' aria-label="{esc(label)}"' if label else ""
    ida = f' id="{sid}"' if sid else ""
    light = " ps-light" if ctx.theme["tones"][tone].get("light") else ""
    return f'<section{ida} class="ps-band ps-tone-{tone}{light}" data-ps="{kind}"{lab}><div class="{WRAP}">{inner}</div></section>'


# ---------------------------------------------------------------- components

def hero_plate(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """Full-width text-free art plate (16:9, never cropped) with live text over it on desktop, under it on phones.
    The reference-church event hero. The H1 is live text; the plate carries no words (has_text must be false)."""
    need(d, ["plate", "h1", "lead"], where, ["eyebrow", "tagline", "buttons", "fx", "fx_at"])
    t = ctx.tags.get(d["plate"].lower(), {})
    if t.get("has_text"):
        raise SpecError(f"{where}.plate: {d['plate']} has baked-in text; hero.plate takes a text-free plate (use hero.keyart for titled art)")
    img = ctx.img(d["plate"], "wide", f"{where}.plate", cls="ps-plate-img", eager=True, alt="")
    body = (('<p class="eyebrow">' + ctx.text(d["eyebrow"], f"{where}.eyebrow") + "</p>" if d.get("eyebrow") else "")
            + f'<h1 class="{H1_CLS} ps-mt-3">{ctx.text(d["h1"], where + ".h1")}</h1>'
            + (f'<p class="ps-tagline">{ctx.text(d["tagline"], where + ".tagline")}</p>' if d.get("tagline") else "")
            + f'<p class="ps-lead">{ctx.text(d["lead"], where + ".lead")}</p>'
            + ctx.buttons(d.get("buttons"), where))
    fx = ""
    if d.get("fx"):
        if d["fx"] != "star":
            raise SpecError(f"{where}.fx: only 'star' (a glowing star over the art, page-only animation)")
        at = d.get("fx_at")
        if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in at)):
            raise SpecError(f"{where}.fx_at: [x%, y%] of the star in the plate art, like [50, 22.6]")
        fx = star_fx(at[0], at[1])
        if FX_CSS not in ctx.css:
            ctx.css.append(FX_CSS)
    return (f'<section class="ps-plate ps-tone-{tone}" data-ps="hero.plate"><div class="ps-plate-media">{img}{fx}</div>'
            f'<div class="ps-plate-body"><div class="{WRAP}"><div class="ps-plate-copy">{body}</div></div></div></section>')


# Star fx (WITNESS, 2026-11-28: "an animation that lights up the screen, like a star", page-only, not snow).
# The plate is never cropped, so the star's % position in the art holds at every width. On load the star blooms and
# a soft wash lights the hero, then the glow breathes, faint rays turn slowly and a few stars twinkle.
# prefers-reduced-motion: a still glow, no movement.
FX_CSS = """/* hero.plate fx: star (page-only). */
#rise-page .ps-plate-media { z-index: 0; isolation: isolate; }  /* keeps the fx under the hero text */
#rise-page .ps-plate-media::after { z-index: 1; }
#rise-page .ps-fx-star { position: absolute; inset: 0; z-index: 2; pointer-events: none; overflow: hidden; }
#rise-page .ps-fx-star i { position: absolute; left: var(--fx-x); top: var(--fx-y); aspect-ratio: 1; opacity: 0; mix-blend-mode: screen; }
#rise-page .ps-fx-g { width: 30%; background: radial-gradient(circle, rgba(255,250,232,.95) 0%, rgba(255,236,180,.55) 7%, rgba(243,210,122,.2) 24%, rgba(243,210,122,0) 60%);
  transform: translate(-50%,-50%); animation: psfx-on 2.8s ease-out .4s forwards, psfx-breathe 7s ease-in-out 3.2s infinite; }
#rise-page .ps-fx-r { width: 62%; background: repeating-conic-gradient(from 0deg, rgba(255,240,200,.12) 0deg .8deg, transparent .8deg 15deg);
  -webkit-mask: radial-gradient(circle, #000 0%, rgba(0,0,0,.35) 16%, transparent 42%); mask: radial-gradient(circle, #000 0%, rgba(0,0,0,.35) 16%, transparent 42%);
  transform: translate(-50%,-50%); animation: psfx-rays-on 3.2s ease-out .9s forwards, psfx-spin 120s linear infinite; }
#rise-page .ps-fx-w { width: 140%; background: radial-gradient(circle, rgba(255,236,190,.28) 0%, rgba(255,236,190,.08) 30%, rgba(255,236,190,0) 55%);
  transform: translate(-50%,-50%); animation: psfx-wash 4.5s ease-out .3s forwards; }
#rise-page .ps-fx-star b { position: absolute; width: 3px; height: 3px; margin: -1.5px 0 0 -1.5px; border-radius: 50%; background: #fff8e6;
  box-shadow: 0 0 6px 2px rgba(255,240,200,.7); opacity: .15; animation: psfx-tw 4s ease-in-out infinite; }
@keyframes psfx-on { 0% { opacity: 0; transform: translate(-50%,-50%) scale(.5); } 45% { opacity: 1; transform: translate(-50%,-50%) scale(1.35); }
  100% { opacity: .8; transform: translate(-50%,-50%) scale(1); } }
@keyframes psfx-breathe { 0%, 100% { opacity: .8; transform: translate(-50%,-50%) scale(1); } 50% { opacity: 1; transform: translate(-50%,-50%) scale(1.08); } }
@keyframes psfx-rays-on { to { opacity: 1; } }
@keyframes psfx-spin { from { rotate: 0deg; } to { rotate: 360deg; } }
@keyframes psfx-wash { 0% { opacity: 0; } 35% { opacity: 1; } 100% { opacity: .35; } }
@keyframes psfx-tw { 0%, 100% { opacity: .15; transform: scale(.7); } 50% { opacity: 1; transform: scale(1.2); } }
@media (prefers-reduced-motion: reduce) {
  #rise-page .ps-fx-star i, #rise-page .ps-fx-star b { animation: none !important; }
  #rise-page .ps-fx-g { opacity: .8; } #rise-page .ps-fx-r { opacity: .6; } #rise-page .ps-fx-w { opacity: .35; } #rise-page .ps-fx-star b { opacity: .6; } }
"""
FEATURE_CSS = """/* feature: the series card, the homepage series band's structure (text card + art, art never cropped). */
#rise-page .ps-feature { display: grid; gap: 40px; align-items: center; }
@media (min-width: 1024px) { #rise-page .ps-feature { grid-template-columns: 1fr 1.1fr; } }
#rise-page .ps-feature-card { border-radius: 8px; background: rgba(255,255,255,.07); padding: 28px; }
@media (min-width: 640px) { #rise-page .ps-feature-card { padding: 40px; } }
#rise-page .ps-feature-art { display: block; }
#rise-page .ps-feature-art img { display: block; width: 100%; height: auto; max-width: none; border-radius: 8px; box-shadow: 0 25px 50px -12px rgb(0 0 0 / .5); }
#rise-page .ps-art-in { margin: -28px -28px 24px; } #rise-page .ps-art-in img { box-shadow: none; border-radius: 8px 8px 0 0; }
@media (min-width: 640px) { #rise-page .ps-art-in { margin: -40px -40px 32px; } }
#rise-page .ps-art-out { display: none; }
@media (min-width: 1024px) { #rise-page .ps-art-in { display: none; } #rise-page .ps-art-out { display: block; } }
"""
TWINKLES = [(8, 12), (15, 30), (24, 7), (31, 21), (40, 12), (44, 33), (57, 9), (61, 27), (66, 5), (71, 17), (77, 31), (69, 40)]


def star_fx(x: float, y: float) -> str:
    tw = "".join(f'<b style="left:{tx}%;top:{ty}%;animation-delay:{(k * 0.73) % 4:.2f}s"></b>' for k, (tx, ty) in enumerate(TWINKLES))
    return (f'<div class="ps-fx-star" aria-hidden="true" style="--fx-x:{x}%;--fx-y:{y}%">'
            f'<i class="ps-fx-w"></i><i class="ps-fx-r"></i><i class="ps-fx-g"></i>{tw}</div>')


def hero_keyart(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """Approved key art with its title baked in (reference church): the art full-bleed at native 16:9 on every width (never
    cropped), and a text block directly under it. The art carries the title, so the H1 is visually hidden by default
    (h1_visible: true shows it); it never sits beside the art (lint L14)."""
    need(d, ["art", "h1", "lead"], where, ["eyebrow", "buttons", "h1_visible"])
    t = ctx.tags.get(d["art"].lower(), {})
    if not t.get("has_text"):
        raise SpecError(f"{where}.art: {d['art']} has no baked-in text; use hero.plate for a text-free plate with live text over it")
    img = ctx.img(d["art"], "wide", f"{where}.art", cls="ps-key-img", eager=True)
    h1cls = H1_CLS + ("" if d.get("h1_visible") else " sr-only")
    body = (f'<h1 class="{h1cls}">{ctx.text(d["h1"], where + ".h1")}</h1>'
            + (f'<p class="eyebrow">{ctx.text(d["eyebrow"], where + ".eyebrow")}</p>' if d.get("eyebrow") else "")
            + f'<p class="ps-lead">{ctx.text(d["lead"], where + ".lead")}</p>' + ctx.buttons(d.get("buttons"), where))
    return (f'<section class="ps-tone-{tone}" data-ps="hero.keyart">{img}'
            f'<div class="{WRAP}"><div class="ps-key-body">{body}</div></div></section>')


def ticket(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """One ticket-style when/where card (reference-church 'Times and place'): date stub, time chips, place + Open in Maps,
    up to two small chips. Replaces fact cards and hero chips: a page has a ticket or chips, not both."""
    need(d, ["label", "date", "times", "place", "address"], where, ["maps_label", "chips", "note", "comment", "times_label"])
    times = d["times"]
    if isinstance(times, str):
        times = [times]
    if not isinstance(times, list) or not 1 <= len(times) <= 6:
        raise SpecError(f"{where}.times: 1 to 6 times")
    for k, x in enumerate(times):
        if not re.fullmatch(r"\d{1,2}(:\d\d)?[ap]|[A-Z][\w ,']+", str(x)):
            raise SpecError(f"{where}.times[{k}]: {x!r} is not house style (8a, 9:30a, 5p) or a short status line")
    chips = d.get("chips") or []
    if len(chips) > 2:
        raise SpecError(f"{where}.chips: at most 2")
    comment = f"<!-- {d['comment']} -->" if d.get("comment") else ""
    if "--" in d.get("comment", ""):
        raise SpecError(f"{where}.comment: no '--' inside an HTML comment")
    time_html = "".join(f'<li class="ps-time">{ctx.text(str(x), where + ".times")}</li>' for x in times)
    chip_html = "".join(f'<span class="ps-chip">{icon(c.get("icon", "heart"))}{ctx.text(c["text"], where + ".chips")}</span>' for c in chips)
    maps_label = ctx.text(d.get("maps_label", "Open in Maps"), where)
    place_txt = ctx.text(d["place"], where + ".place")  # the place name is a Maps link too (round 6)
    date = re.sub(r" (\d{1,2})$", r"&nbsp;\1", ctx.text(d["date"], where + ".date"))  # keep "Dec 24" on one line
    inner = (
        f'<div class="ps-ticket">{comment}'
        f'<div class="ps-stub"><p class="eyebrow">{ctx.text(d["label"], where + ".label")}</p>'
        f'<p class="display ps-serif ps-date">{date}</p>'
        + (f'<p class="ps-note">{ctx.text(d["note"], where + ".note")}</p>' if d.get("note") else "")
        + (f'<div class="ps-tchips">{chip_html}</div>' if chips else "") + "</div>"
        '<div class="ps-ticket-body">'
        f'<div><p class="ps-tlabel">{icon("clock")}{ctx.text(d.get("times_label", "Service times"), where)}</p>'
        f'<ul class="ps-times" aria-label="Service times">{time_html}</ul></div>'
        f'<div><p class="ps-tlabel">{icon("pin")}Location</p>'
        f'<p class="ps-place"><a href="{MAPS}" {NEW_TAB} aria-label="{place_txt}, directions in Google Maps">{place_txt}</a></p><p class="ps-addr">{ctx.text(d["address"], where + ".address")}</p>'
        f'<a class="ps-link" href="{MAPS}" {NEW_TAB}>{maps_label}{EXT}</a></div>'
        "</div></div>")
    return section(ctx, tone, inner, "ticket", "When and where")


def list_(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    need(d, ["h2", "items"], where, ["lead", "note"])
    items = d["items"]
    if not 2 <= len(items) <= 8:
        raise SpecError(f"{where}.items: 2 to 8 items")
    lis = "".join(f'<div class="ps-item"><dt>{ctx.text(i["title"], where + ".title")}</dt><dd>{ctx.text(i["text"], where + ".text")}</dd></div>'
                  for i in items)
    inner = (f'<div class="ps-head"><h2 class="{H2_FULL}">{ctx.text(d["h2"], where + ".h2")}</h2>'
             + (f'<p class="ps-lead">{ctx.text(d["lead"], where + ".lead")}</p>' if d.get("lead") else "")
             + f'</div><dl class="ps-list">{lis}</dl>' + note(ctx, d, where))
    return section(ctx, tone, inner, "list", sid=d.get("id", ""))


def split(ctx: Ctx, d: dict, where: str, tone: str, portrait: bool = False) -> str:
    need(d, ["eyebrow", "h2", "body", "photo"], where, ["buttons", "side", "bullets", "quote", "cite", "note", "caption", "alt"])
    slot = "portrait" if portrait else "landscape"
    side = d.get("side", "left")
    if side not in ("left", "right"):
        raise SpecError(f"{where}.side: left or right")
    photo = f'<div class="ps-photo ps-{slot}">{ctx.img(d["photo"], slot, where + ".photo", alt=d.get("alt"))}</div>'
    if d.get("caption"):
        photo = f'<figure class="ps-fig">{photo}<figcaption class="ps-cap">{ctx.text(d["caption"], where + ".caption")}</figcaption></figure>'
    copy = (f'<div><p class="eyebrow">{ctx.text(d["eyebrow"], where + ".eyebrow")}</p>'
            f'<h2 class="{H2_SPLIT} ps-mt-3">{ctx.text(d["h2"], where + ".h2")}</h2>'
            + paras(ctx, d["body"], where + ".body") + bullets(ctx, d.get("bullets"), where + ".bullets") + quote(ctx, d, where)
            + note(ctx, d, where) + ctx.buttons(d.get("buttons"), where) + "</div>")
    cls = f"ps-split{' ps-split-portrait' if portrait else ''}{' ps-photo-right' if side == 'right' else ''}"
    return section(ctx, tone, f'<div class="{cls}">{photo}{copy}</div>', "split.portrait" if portrait else "split", sid=d.get("id", ""))


def feature(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """The series card (2026-11-28: the homepage series band's structure on series pages): a text card beside
    the art at its own shape (never cropped, so titled art is fine), art on the right from 1024px, under the card on
    phones. Use it wherever a series graphic goes with words (Christmas Eve, a week, a campaign)."""
    need(d, ["h2", "body", "art"], where, ["eyebrow", "buttons", "art_href", "alt", "id"])
    img = ctx.img(d["art"], "native", where + ".art", alt=d.get("alt"))
    art = (f'<a class="ps-feature-art" href="{esc(ctx.href(d["art_href"], where)[0])}">{img}</a>' if d.get("art_href")
           else f'<div class="ps-feature-art">{img}</div>')
    # Phones: the art sits inside the card, on top; from 1024px it sits beside the card (the homepage series band rule).
    art_in = re.sub(r' alt="[^"]*"', ' alt=""', art.replace('class="ps-feature-art"', 'class="ps-feature-art ps-art-in" aria-hidden="true" tabindex="-1"', 1), count=1)
    card = ('<div class="ps-feature-card">' + art_in + eyebrow(ctx, d, where)
            + f'<h2 class="{H2_SPLIT} ps-mt-3">{ctx.text(d["h2"], where + ".h2")}</h2>'
            + paras(ctx, d["body"], where + ".body") + ctx.buttons(d.get("buttons"), where) + "</div>")
    if FEATURE_CSS not in ctx.css:
        ctx.css.append(FEATURE_CSS)
    art = art.replace('class="ps-feature-art"', 'class="ps-feature-art ps-art-out"', 1)
    return section(ctx, tone, f'<div class="ps-feature">{card}{art}</div>', "feature", sid=d.get("id", ""))


def gallery(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    need(d, ["h2", "photos"], where, ["lead"])
    ps = d["photos"]
    if not 3 <= len(ps) <= 5:
        raise SpecError(f"{where}.photos: 3 to 5 photos (lead + up to 4)")
    if any(isinstance(n, dict) for n in ps):
        # captioned photos ({photo, caption}): an even row (3-up), each caption under its photo
        if len(ps) != 3:
            raise SpecError(f"{where}.photos: captioned galleries take exactly 3 photos (one row)")
        tiles = "".join(f'<figure><div class="ps-photo ps-landscape">{ctx.img(n["photo"], "landscape", f"{where}.photos[{k}]", alt=n.get("alt"))}</div>'
                        + (f'<figcaption class="ps-cap">{ctx.text(n["caption"], where)}</figcaption>' if n.get("caption") else "") + "</figure>"
                        for k, n in enumerate(ps))
        grid = f'<div class="ps-figs ps-n3">{tiles}</div>'
    else:
        tiles = "".join(f'<figure class="ps-photo">{ctx.img(n, "landscape", f"{where}.photos[{k}]")}</figure>' for k, n in enumerate(ps))
        grid = f'<div class="ps-gallery">{tiles}</div>'
    inner = (f'<div class="ps-head"><h2 class="{H2_FULL}">{ctx.text(d["h2"], where + ".h2")}</h2>'
             + paras(ctx, d.get("lead"), where + ".lead") + f'</div>{grid}')
    return section(ctx, tone, inner, "gallery", sid=d.get("id", ""))


def faq(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    need(d, ["h2", "items"], where, ["lead", "eyebrow"])
    items = d["items"]
    if not 1 <= len(items) <= 7:
        raise SpecError(f"{where}.items: 1 to 7 questions")
    for k, i in enumerate(items):
        if set(i) - {"q", "a", "ref"}:
            raise SpecError(f"{where}.items[{k}]: give q and a (and an optional ref line, e.g. scriptures)")
    qs = "".join(
        '<details class="group ps-q"><summary>'
        f'{ctx.text(i["q"], where + ".q")}<span aria-hidden="true" class="ps-plus">+</span></summary>'
        + paras(ctx, i["a"], where + ".a", "ps-a-p")
        + (f'<p class="ps-ref">{ctx.text(i["ref"], where + ".ref")}</p>' if i.get("ref") else "") + "</details>" for i in items)
    inner = (f'<div class="ps-head">{h2(ctx, d, where)}' + paras(ctx, d.get("lead"), where + ".lead")
             + f'</div><div class="ps-faq">{qs}</div>')
    return section(ctx, tone, inner, "faq", sid=d.get("id", ""))


COPY_JS = r"""
(function(){
  [].forEach.call(document.querySelectorAll('[data-ps-copy]'), function(b){
    var src = document.getElementById(b.getAttribute('data-ps-copy')), st = document.getElementById(b.getAttribute('data-ps-status'));
    var label = b.querySelector('[data-ps-label]');
    function done(ok){ label.textContent = ok ? 'Copied' : 'Select the text to copy'; if (st) st.textContent = ok ? 'Message copied' : '';
      setTimeout(function(){ label.textContent = b.getAttribute('data-label'); if (st) st.textContent = ''; }, 2200); }
    function fallback(t){ var a = document.createElement('textarea'); a.value = t; a.setAttribute('readonly', ''); a.style.position = 'fixed';
      a.style.top = '0'; a.style.opacity = '0'; document.body.appendChild(a); a.select(); var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) {} document.body.removeChild(a); done(ok); }
    b.addEventListener('click', function(){
      var t = src.getAttribute('data-message');
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(function(){ done(true); }, function(){ fallback(t); }); }
      else { fallback(t); }
    });
  });
})();
"""


def invite(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """Text a friend (7 Hills): a ready-made message, 'Text a friend' (sms: with the body prefilled, the iOS and Android
    safe sms:?&body= form) and 'Copy text' (clipboard, with a 'Copied' confirmation), plus the downloadable invite
    graphics at equal width (stacked on phones), each labelled with its format."""
    need(d, ["h2", "body", "message"], where, ["text_label", "copy_label", "graphics"])
    gs = d.get("graphics") or []
    if not 0 <= len(gs) <= 3:
        raise SpecError(f"{where}.graphics: 0 to 3 (leave it out when the graphic already shows in a feature card)")
    msg_html = ctx.text(d["message"], where + ".message")
    msg = htmlmod.unescape(msg_html)
    sms = "sms:?&body=" + urllib.parse.quote(msg, safe="")
    text_label, copy_label = d.get("text_label", "Text a friend"), d.get("copy_label", "Copy text")
    figs = []
    for k, g in enumerate(gs):
        w = f"{where}.graphics[{k}]"
        if set(g) - {"file", "label"} or not g.get("file") or not g.get("label"):
            raise SpecError(f"{w}: give file and label (the label names the format: 'Download square (1080x1080)')")
        t = ctx.tags.get(g["file"].lower(), {})
        if t.get("role") != "share":
            raise SpecError(f"{w}: {g['file']} is not tagged role: share in assets/tags.json")
        if not re.search(r"\(\d+x\d+\)", g["label"]):
            raise SpecError(f"{w}: the label must name the format, like 'Download story (1080x1920)'")
        src = ctx.resolve(g["file"])
        figs.append(f'<figure class="ps-share-fig"><a class="ps-share-img" href="{src}" {NEW_TAB}>'
                    f'{ctx.img(g["file"], "native", w)}{EXT}</a>'
                    f'<a class="btn btn-light ps-dl" href="{src}" download="{esc(g["file"])}" {NEW_TAB}>{icon("dl")}{ctx.text(g["label"], w)}{EXT}</a></figure>')
    ctx.js.append(COPY_JS)
    inner = (
        '<div class="ps-invite">'
        f'<div class="ps-head"><h2 class="{H2_FULL}">{ctx.text(d["h2"], where + ".h2")}</h2><p class="ps-lead">{ctx.text(d["body"], where + ".body")}</p></div>'
        '<div class="ps-friend">'
        f'<p class="ps-msg" id="ps-invite-msg" data-message="{esc(msg)}">{msg_html}</p>'
        '<div class="ps-btns">'
        f'<a class="btn btn-primary" href="{esc(sms)}">{icon("msg", 18)}{ctx.text(text_label, where)}</a>'
        f'<button type="button" class="btn btn-ghost" data-ps-copy="ps-invite-msg" data-ps-status="ps-invite-status" data-label="{esc(copy_label)}">'
        f'{icon("copy", 18)}<span data-ps-label>{ctx.text(copy_label, where)}</span></button></div>'
        '<p class="sr-only" id="ps-invite-status" aria-live="polite"></p></div></div>'
        + (f'<div class="ps-share{" ps-one" if len(figs) == 1 else ""}">{"".join(figs)}</div>' if figs else ""))
    return section(ctx, tone, inner, "invite")


def html_block(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    need(d, ["markup", "why"], where)
    ctx.notes.append(f"html section: {d['why']}")
    return section(ctx, tone, d["markup"], "html")


# ---------------------------------------------------------------- phase 3: the components the sage pages need
# (hero.text, hero.photo, facts, steps, cards, band, sermons). Same sage classes the pages used before the migration,
# so a migrated page keeps its look; the spacing, radius and type come from the tokens above.

H1_TEXT = "display ps-h1 text-[clamp(2.5rem,9.5vw,8.5rem)]"          # text hero: 40 phone / 136 desktop
HERO_WRAP = WRAP + " pb-14 pt-16 sm:pb-20 sm:pt-24"                   # hero spacing 64/56 phone, 96/80 desktop


def eyebrow(ctx: Ctx, d: dict, where: str) -> str:
    return f'<p class="eyebrow">{ctx.text(d["eyebrow"], where + ".eyebrow")}</p>' if d.get("eyebrow") else ""


def paras(ctx: Ctx, body, where: str, cls: str = "ps-lead") -> str:
    """body: one string or a list of paragraphs."""
    if body is None:
        return ""
    items = body if isinstance(body, list) else [body]
    return "".join(f'<p class="{cls}">{ctx.text(b, f"{where}[{k}]")}</p>' for k, b in enumerate(items))


def bullets(ctx: Ctx, items, where: str) -> str:
    if not items:
        return ""
    if not isinstance(items, list) or len(items) > 8:
        raise SpecError(f"{where}: bullets is a list of up to 8 lines")
    return '<ul class="ps-bullets">' + "".join(f"<li>{ctx.text(b, where)}</li>" for b in items) + "</ul>"


def quote(ctx: Ctx, d: dict, where: str) -> str:
    if not d.get("quote"):
        return ""
    cite = f'<cite class="ps-cite">{ctx.text(d["cite"], where + ".cite")}</cite>' if d.get("cite") else ""
    return f'<blockquote class="ps-quote"><p>{ctx.text(d["quote"], where + ".quote")}</p>{cite}</blockquote>'


def note(ctx: Ctx, d: dict, where: str) -> str:
    return f'<p class="ps-note-line">{ctx.text(d["note"], where + ".note")}</p>' if d.get("note") else ""


def jumps(ctx: Ctx, links, where: str) -> str:
    """In-page anchors (#values ...) as small pills: navigation, not buttons, so a hero keeps at most 2 buttons."""
    if not links:
        return ""
    if not isinstance(links, list) or len(links) > 6:
        raise SpecError(f"{where}.links: up to 6 in-page links")
    out = []
    for k, l in enumerate(links):
        if set(l) - {"text", "href"} or not str(l.get("href", "")).startswith("#"):
            raise SpecError(f"{where}.links[{k}]: give text and an in-page href (#id)")
        out.append(f'<a class="ps-jump" href="{esc(l["href"])}">{ctx.text(l["text"], where + ".links")}</a>')
    return '<nav class="ps-jumps" aria-label="On this page">' + "".join(out) + "</nav>"


def text_links(ctx: Ctx, links, where: str) -> str:
    """A short list of text links with an arrow (card actions)."""
    if not links:
        return ""
    out = []
    for k, l in enumerate(links):
        w = f"{where}.links[{k}]"
        if set(l) - {"text", "href", "line"} or not l.get("text") or not l.get("href"):
            raise SpecError(f"{w}: give text and href (and an optional line under it)")
        href, ext = ctx.href(l["href"], w)
        tab = ext and not href.startswith(("tel:", "mailto:", "sms:"))
        out.append(f'<li><a class="ps-a ps-arrow" href="{esc(href)}"' + (f" {NEW_TAB}" if tab else "") + f'>{ctx.text(l["text"], w)}'
                   + (EXT if tab else "") + "</a>"
                   + (f'<span class="ps-link-line">{ctx.text(l["line"], w)}</span>' if l.get("line") else "") + "</li>")
    return '<ul class="ps-links">' + "".join(out) + "</ul>"


def more(ctx: Ctx, d, where: str) -> str:
    """A collapsed list of resources (<details>): {summary, links}."""
    if not d:
        return ""
    if set(d) - {"summary", "links"} or not d.get("summary") or not d.get("links"):
        raise SpecError(f"{where}.more: give summary and links")
    return (f'<details class="ps-more"><summary>{ctx.text(d["summary"], where + ".more")}<span aria-hidden="true" class="ps-plus">+</span></summary>'
            + text_links(ctx, d["links"], where + ".more") + "</details>")


def h2(ctx: Ctx, d: dict, where: str, key: str = "h2") -> str:
    """The heading rule (spec 3): with an eyebrow, a 48px split-row H2; without, a 72px full-width H2."""
    if not d.get(key):
        return ""
    if d.get("eyebrow"):
        return eyebrow(ctx, d, where) + f'<h2 class="{H2_SPLIT} ps-mt-3">{ctx.text(d[key], where + "." + key)}</h2>'
    return f'<h2 class="{H2_FULL}">{ctx.text(d[key], where + "." + key)}</h2>'


def hero_text(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """No strong photo of the subject (kids, youth, give, help, contact, watch): eyebrow, 136px H1, lead, 1 to 2 buttons."""
    need(d, ["h1", "lead"], where, ["eyebrow", "buttons", "links", "note"])
    body = (eyebrow(ctx, d, where) + f'<h1 class="{H1_TEXT} ps-mt-3">{ctx.text(d["h1"], where + ".h1")}</h1>'
            + paras(ctx, d["lead"], where + ".lead", "ps-hero-lead") + ctx.buttons(d.get("buttons"), where)
            + jumps(ctx, d.get("links"), where) + note(ctx, d, where))
    return f'<section class="ps-hero ps-tone-{tone}" data-ps="hero.text"><div class="{HERO_WRAP}"><div class="ps-hero-copy">{body}</div></div></section>'


def hero_photo(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """A landscape photo of the subject (visit, next-steps, about, missions): text left, the photo right in a 3:2 slot
    at every width (replaces the 4:5-capped-to-5:4 slot that cropped 3:2 photos 17% to 50%)."""
    need(d, ["h1", "lead", "photo"], where, ["eyebrow", "buttons", "links", "note", "alt"])
    img = ctx.img(d["photo"], "landscape", where + ".photo", eager=True, alt=d.get("alt"))
    body = (eyebrow(ctx, d, where) + f'<h1 class="{H1_CLS} ps-mt-3">{ctx.text(d["h1"], where + ".h1")}</h1>'
            + paras(ctx, d["lead"], where + ".lead", "ps-hero-lead") + ctx.buttons(d.get("buttons"), where)
            + jumps(ctx, d.get("links"), where) + note(ctx, d, where))
    return (f'<section class="ps-hero ps-tone-{tone}" data-ps="hero.photo"><div class="{HERO_WRAP} ps-hero-grid">'
            f'<div class="ps-hero-copy">{body}</div><div class="ps-photo ps-landscape">{img}</div></div></section>')


FACT_CARDS = ["ps-fact-crimson", "ps-fact-navy", "ps-fact-ink"]


def facts(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """2 to 3 hard facts (when, where) as cards: crimson, navy, ink, in that order. Chips or cards, not both."""
    need(d, ["items"], where, ["h2", "eyebrow"])
    items = d["items"]
    if not isinstance(items, list) or not 2 <= len(items) <= 3:
        raise SpecError(f"{where}.items: 2 to 3 fact cards")
    cards = []
    for k, it in enumerate(items):
        w = f"{where}.items[{k}]"
        bad = set(it) - {"label", "value", "line", "rows", "link", "style"}
        if bad or not it.get("label") or not it.get("value"):
            raise SpecError(f"{w}: give label and value (optional line, rows, link, style: big|place); unknown {sorted(bad)}")
        style = it.get("style", "big")
        if style not in ("big", "place"):
            raise SpecError(f"{w}.style: big or place")
        val = (f'<p class="display ps-fact-big">{ctx.text(it["value"], w)}</p>' if style == "big"
               else f'<p class="ps-fact-place">{ctx.text(it["value"], w)}</p>')
        rows = ""
        if it.get("rows"):
            rows = '<dl class="ps-rows">' + "".join(f"<div><dt>{ctx.text(a, w)}</dt><dd>{ctx.text(b, w)}</dd></div>" for a, b in it["rows"]) + "</dl>"
        line = f'<p class="ps-fact-line">{ctx.text(it["line"], w)}</p>' if it.get("line") else ""
        link = ""
        if it.get("link"):
            href, ext = ctx.href(it["link"]["href"], w + ".link")
            link = (f'<a class="ps-fact-link" href="{esc(href)}"' + (f" {NEW_TAB}" if ext else "") + f'>{ctx.text(it["link"]["text"], w)}'
                    + (EXT if ext else "") + "</a>")
        cards.append(f'<div class="ps-fact {FACT_CARDS[k]}"><p class="ps-fact-label">{ctx.text(it["label"], w)}</p>{val}{rows}{line}{link}</div>')
    head = f'<div class="ps-head">{h2(ctx, d, where)}</div>' if d.get("h2") else ""
    return section(ctx, tone, head + f'<div class="ps-facts ps-n{len(items)}">{"".join(cards)}</div>', "facts", sid=d.get("id", ""))


def steps(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """A numbered path. Short items render as numbered cards; items with bullets, a quote or buttons render as rows,
    each with its number as the eyebrow over a 48px H2 (the split-row rule), so a long path reads one step at a time."""
    need(d, ["items"], where, ["h2", "lead", "eyebrow"])
    items = d["items"]
    if not isinstance(items, list) or not 2 <= len(items) <= 6:
        raise SpecError(f"{where}.items: 2 to 6 steps")
    rich = any(k in it for it in items for k in ("bullets", "quote", "buttons", "note", "body"))
    out = []
    for k, it in enumerate(items):
        w = f"{where}.items[{k}]"
        bad = set(it) - {"title", "text", "body", "bullets", "quote", "cite", "note", "buttons", "id", "label"}
        if bad or not it.get("title"):
            raise SpecError(f"{w}: give title (optional text/body, bullets, quote, note, buttons, id); unknown {sorted(bad)}")
        if rich:
            lab = it.get("label") or f"{k + 1:02d}"
            ida = f' id="{esc(it["id"])}"' if it.get("id") else ""
            right = (paras(ctx, it.get("body") or it.get("text"), w + ".body") + bullets(ctx, it.get("bullets"), w + ".bullets")
                     + quote(ctx, it, w) + note(ctx, it, w) + ctx.buttons(it.get("buttons"), w))
            out.append(f'<div class="ps-step-row"{ida}><div><p class="eyebrow">{ctx.text(lab, w)}</p>'
                       f'<h2 class="{H2_SPLIT} ps-mt-3">{ctx.text(it["title"], w + ".title")}</h2></div><div>{right}</div></div>')
        else:
            out.append(f'<li class="ps-step"><p class="display ps-num" aria-hidden="true">{k + 1}</p>'
                       f'<h3 class="ps-step-t">{ctx.text(it["title"], w + ".title")}</h3>'
                       + (f'<p class="ps-step-x">{ctx.text(it["text"], w + ".text")}</p>' if it.get("text") else "") + "</li>")
    head = (f'<div class="ps-head">{h2(ctx, d, where)}' + paras(ctx, d.get("lead"), where + ".lead") + "</div>") if d.get("h2") else ""
    body = f'<div class="ps-step-rows">{"".join(out)}</div>' if rich else f'<ol class="ps-steps ps-n{len(items)}">{"".join(out)}</ol>'
    return section(ctx, tone, head + body, "steps", sid=d.get("id", ""))


def cards(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """A grid of 2 to 12 cards (values, classes, groups, ways to give, help topics). A card may be a whole link (href),
    carry text links, a collapsed resource list (more) and a 3:2 photo. Optional photos row (2 to 3, with captions)."""
    need(d, ["items"], where, ["h2", "eyebrow", "lead", "cols", "note", "photos"])
    items = d["items"]
    if not isinstance(items, list) or not 2 <= len(items) <= 12:
        raise SpecError(f"{where}.items: 2 to 12 cards")
    cols = d.get("cols") or (2 if len(items) in (2, 4) else 3)
    if cols not in (2, 3, 4):
        raise SpecError(f"{where}.cols: 2, 3 or 4")
    out = []
    for k, it in enumerate(items):
        w = f"{where}.items[{k}]"
        bad = set(it) - {"eyebrow", "title", "meta", "text", "links", "more", "photo", "href", "id", "alt", "sermon"}
        if bad or not it.get("title"):
            raise SpecError(f"{w}: give title (optional eyebrow, meta, text, links, more, photo, href, id, sermon); unknown {sorted(bad)}")
        if it.get("sermon"):  # a series week card: "sermon: YYYY-MM-DD" links the message preached that Sunday, once it exists
            hit = [x for x in sermons_data() if x["date"] == str(it["sermon"])]
            if hit:
                it = dict(it, links=[{"text": "Watch the message", "href": f"https://www.youtube.com/watch?v={hit[0]['youtubeId']}"}]
                          + list(it.get("links") or []))
            ctx.notes.append(f"{w}.sermon {it['sermon']}: " + (hit[0]["youtubeId"] if hit else "no message yet"))
        photo = f'<div class="ps-photo ps-landscape">{ctx.img(it["photo"], "landscape", w + ".photo", alt=it.get("alt"))}</div>' if it.get("photo") else ""
        inner = (photo + (f'<p class="ps-card-eyebrow">{ctx.text(it["eyebrow"], w)}</p>' if it.get("eyebrow") else "")
                 + f'<h3 class="ps-card-t">{ctx.text(it["title"], w + ".title")}</h3>'
                 + (f'<p class="ps-card-meta">{ctx.text(it["meta"], w)}</p>' if it.get("meta") else "")
                 + paras(ctx, it.get("text"), w + ".text", "ps-card-x") + text_links(ctx, it.get("links"), w) + more(ctx, it.get("more"), w))
        ida = f' id="{esc(it["id"])}"' if it.get("id") else ""
        if it.get("href"):
            href, ext = ctx.href(it["href"], w + ".href")
            tab = ext and not href.startswith(("tel:", "mailto:", "sms:"))
            out.append(f'<a class="ps-card ps-card-link"{ida} href="{esc(href)}"' + (f" {NEW_TAB}" if tab else "") + f">{inner}" + (EXT if tab else "") + "</a>")
        else:
            out.append(f'<div class="ps-card"{ida}>{inner}</div>')
    figs = ""
    if d.get("photos"):
        ps = d["photos"]
        if not 2 <= len(ps) <= 3:
            raise SpecError(f"{where}.photos: 2 to 3 photos")
        figs = f'<div class="ps-figs ps-n{len(ps)}">' + "".join(
            f'<figure><div class="ps-photo ps-landscape">{ctx.img(p["photo"], "landscape", f"{where}.photos[{k}]", alt=p.get("alt"))}</div>'
            + (f'<figcaption class="ps-cap">{ctx.text(p["caption"], where)}</figcaption>' if p.get("caption") else "") + "</figure>"
            for k, p in enumerate(ps)) + "</div>"
    head = (f'<div class="ps-head">{h2(ctx, d, where)}' + paras(ctx, d.get("lead"), where + ".lead") + "</div>") if d.get("h2") else ""
    return section(ctx, tone, head + f'<div class="ps-cards ps-c{cols}">{"".join(out)}</div>' + note(ctx, d, where) + figs,
                   "cards", sid=d.get("id", ""))


def band(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """A text callout: eyebrow + H2, body, bullets, a quote, actions (up to 6 tel/link pills for urgent help), buttons.
    An optional second column (side) holds a related block (Our story | Why RISE, Tithing | FORWARD)."""
    need(d, ["h2"], where, ["eyebrow", "body", "bullets", "quote", "cite", "note", "buttons", "actions", "side", "narrow"])

    def block(b: dict, w: str) -> str:
        acts = ""
        if b.get("actions"):
            if len(b["actions"]) > 6:
                raise SpecError(f"{w}.actions: up to 6")
            acts = '<div class="ps-actions">' + "".join(
                (lambda h: f'<a class="ps-action" href="{esc(h[0])}"' + (f" {NEW_TAB}" if h[1] and not h[0].startswith(("tel:", "sms:")) else "")
                 + f'>{ctx.text(a["text"], w)}' + (EXT if h[1] and not h[0].startswith(("tel:", "sms:")) else "") + "</a>")(ctx.href(a["href"], w))
                for a in b["actions"]) + "</div>"
        return (h2(ctx, b, w) + paras(ctx, b.get("body"), w + ".body") + bullets(ctx, b.get("bullets"), w + ".bullets")
                + quote(ctx, b, w) + note(ctx, b, w) + acts + ctx.buttons(b.get("buttons"), w, on_light=bool(ctx.theme["tones"][tone].get("light"))))

    main = block(d, where)
    side = ""
    if d.get("side"):
        s = d["side"]
        bad = set(s) - {"eyebrow", "h2", "body", "bullets", "quote", "cite", "note", "buttons", "actions"}
        if bad or not s.get("h2"):
            raise SpecError(f"{where}.side: give h2 (optional eyebrow, body, bullets, quote, cite, note, buttons); unknown {sorted(bad)}")
        side = block(s, where + ".side")
    inner = f'<div class="ps-band2"><div>{main}</div><div>{side}</div></div>' if side else f'<div class="ps-callout">{main}</div>'
    return section(ctx, tone, inner, "band", sid=d.get("id", ""))


def sermons(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """The Watch page's latest message, searchable message list and past-series grid, rendered at build time from
    pages/past-message-series/sermons.json and series-playlists.json (build_page.watch_blocks)."""
    need(d, [], where, [])
    import build_page
    ctx.js.append(build_page.BROWSER_JS)
    return section(ctx, tone, build_page.watch_blocks(), "sermons", sid=d.get("id", ""))


def sermons_data() -> list:
    """pages/past-message-series/sermons.json, the one sermon list every page reads (Watch, series pages, week cards)."""
    import json as _json
    from pathlib import Path as _P
    return _json.loads((_P(__file__).resolve().parent / "past-message-series" / "sermons.json").read_text(encoding="utf-8"))["sermons"]


def series_key(name: str) -> str:
    """Normalise a series name so the page's `series:` input matches sermons.json ("WITNESS" == "Witness Series")."""
    return re.sub(r"\s+series$", "", re.sub(r"\s+", " ", (name or "").strip().lower()))


def messages(ctx: Ctx, d: dict, where: str, tone: str) -> str:
    """A series page's message list: every sermon in pages/past-message-series/sermons.json whose `series` matches
    `series` (the YouTube title's "| <Series> Series" tail), oldest first, as YouTube thumbnail cards. Data-driven, so
    the weekly sermon routine only refreshes sermons.json and rebuilds; no page.yaml edit per week. With no messages
    yet it shows `empty` (required, so the section never renders blank)."""
    need(d, ["h2", "series", "empty"], where, ["eyebrow", "lead", "buttons"])
    want = series_key(d["series"])
    rows = sorted((s for s in sermons_data() if series_key(s.get("series")) == want), key=lambda s: s["date"])
    on_light = bool(ctx.theme["tones"][tone].get("light"))
    head = f'<div class="ps-head">{h2(ctx, d, where)}' + paras(ctx, d.get("lead"), where + ".lead") + "</div>"
    if not rows:
        body = paras(ctx, d["empty"], where + ".empty")
    else:
        from datetime import date as _date
        cards_ = []
        for s in rows:
            y, m, dd = map(int, s["date"].split("-"))
            when = f'{_date(y, m, dd).strftime("%b")} {dd}'
            vid = esc(s["youtubeId"])
            cards_.append(
                f'<a class="ps-card ps-card-link" href="https://www.youtube.com/watch?v={vid}" {NEW_TAB}>'
                f'<div style="position:relative;aspect-ratio:16/9;overflow:hidden;border-radius:8px;margin:-4px 0 14px">'
                f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" decoding="async" '
                f'style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></div>'
                f'<p class="ps-card-eyebrow">{esc(when)}</p><h3 class="ps-card-t">{esc(s["title"])}</h3>'
                f'<p class="ps-card-meta">Watch on YouTube</p>{EXT}</a>')
        body = f'<div class="ps-cards ps-c3" data-ps-messages="{esc(want)}">{"".join(cards_)}</div>'
    ctx.notes.append(f"{where}: {len(rows)} message(s) for series {d['series']!r}")
    return section(ctx, tone, head + body + ctx.buttons(d.get("buttons"), where, on_light=on_light), "messages", sid=d.get("id", ""))


COMPONENTS = {
    "hero.plate": hero_plate, "hero.keyart": hero_keyart, "hero.text": hero_text, "hero.photo": hero_photo,
    "ticket": ticket, "feature": feature, "facts": facts, "list": list_, "steps": steps, "cards": cards, "band": band,
    "split": lambda c, d, w, t: split(c, d, w, t), "split.portrait": lambda c, d, w, t: split(c, d, w, t, portrait=True),
    "gallery": gallery, "faq": faq, "invite": invite, "sermons": sermons, "messages": messages, "html": html_block,
}
HEROES = {"hero.plate", "hero.keyart", "hero.text", "hero.photo"}


# ---------------------------------------------------------------- closing (required; spec section 5)

def closing(ctx: Ctx, d: dict, topic: str, social_row: str) -> str:
    """The page's own closing CTA and the site footer, as one page-system component (not home.site_footer()).
    Title, line and buttons are page data; the photo is topic-matched and 3:2 at every width (2026-11-25)."""
    where = "closing"
    need(d, ["title", "line", "buttons", "photo"], where, ["note", "visit_label"])
    if d["title"].strip().lower().rstrip(".") == "see you sunday" and topic != "sunday":
        raise SpecError(f"{where}.title: 'See you Sunday' is only for topic: sunday pages (this page is {topic})")
    t = ctx.tags.get(d["photo"].lower(), {})
    if t.get("default_closing") and topic != "sunday":
        raise SpecError(f"{where}.photo: {d['photo']} is the site-default closing photo, only for topic: sunday")
    if topic not in t.get("topic", []):
        raise SpecError(f"{where}.photo: {d['photo']} is tagged {t.get('topic')}; the page topic is {topic}")
    photo = ctx.img(d["photo"], "landscape", where + ".photo")
    note = f'<p class="rf-lead ps-close-note">{ctx.text(d["note"], where + ".note")}</p>' if d.get("note") else ""
    link = lambda href, text: f'<li><a href="{href}">{text}</a></li>'
    explore = "".join(link(h, t) for h, t in [
        ("/planyourvisit", "Visit"), ("/past-message-series", "Watch"), ("/groups", "Groups"), ("/events", "Events"),
        ("/next-steps", "Next steps"), ("/give", "Give"), ("/risekids", "RISE Kids"), ("/youth", "RISE Youth"),
        ("/about", "About RISE"), ("/missions", "Local &amp; Global Outreach")])
    connect = (link("/contact", "Contact") + link("/help", "Get help")
               + f'<li><a href="https://forms.gle/z11UDhKyPA4Kg9wf7" {NEW_TAB}>Request prayer{EXT}</a></li>'
               + f'<li><a href="https://risechurchtx.flowforth.co/subscribe" {NEW_TAB}>Newsletter{EXT}</a></li>')
    visit_label = esc(d.get("visit_label", "Visit"))
    return (
        '<footer class="rise-footer ps-footer" data-ps="closing"><div class="rf-wrap">'
        '<div class="rf-cta" data-slot="page-system"><div class="rf-cta-text">'
        f'<p class="display rf-title ps-serif">{ctx.text(d["title"], where + ".title")}</p>'
        f'<p class="rf-lead">{ctx.text(d["line"], where + ".line")}</p>{note}'
        f'<div class="rf-btns">{ctx.buttons(d["buttons"], where)}</div></div>'
        f'<div class="rf-photo">{photo}</div></div>'
        '<div class="rf-cols">'
        f'<div class="rf-col"><p class="rf-h">{visit_label}</p><p class="rf-strong">8a, 9:30a &amp; 11:15a</p>'
        f'<p><a href="{MAPS}" {NEW_TAB}>Pedrotti&#x27;s Ranch<br>13715 FM 1560 N, Helotes, TX 78023{EXT}</a></p>'
        # Language audit 2026-11-25 (footer row, TCA #4): the old footer's office and mailing address, restored.
        '<p>Office &amp; Mailing Address:<br>12274 Bandera Rd, Suite 109, Helotes, TX 78023</p></div>'
        f'<nav class="rf-col" aria-label="Explore"><p class="rf-h">Explore</p><ul class="rf-list rf-two">{explore}</ul></nav>'
        f'<div class="rf-col"><p class="rf-h">Connect</p><ul class="rf-list">{connect}</ul>'
        '<p><a href="tel:210-310-3057">210-310-3057</a><br><a href="mailto:hello@risechurchtx.com">hello@risechurchtx.com</a></p>'
        f'{social_row}</div></div>'
        '<div class="rf-bottom"><img alt="" width="22" height="22" src="/_next/image?url=%2Fbrand%2Ficon.png&amp;w=64&amp;q=75">'
        '<span>&copy; RISE Church, Helotes, Texas</span></div>'
        '</div></footer>')


# ---------------------------------------------------------------- CSS (written once, shared by every spec page)

def theme_css(name: str) -> str:
    """The theme layer: palette, tone backgrounds (gradients + the site's film grain), fonts. Sizes stay on the ladder."""
    th = THEMES[name]
    sel = f'#rise-page[data-theme="{name}"]'
    out = [f'{sel}{{background:{th["tones"][th["base"]]["bg"]};color:{th["text"]};--accent:{th["accent"]};--accent-fill:{th["fill"]};'
           f'--accent-on:{th["fill_on"]};--accent-fill-hover:{th["fill_hover"]};--ps-accent:{th["accent"]};--ps-text:{th["text"]};}}',
           f'{sel} .ps-light{{--accent:{th["accent_light"]};--ps-accent:{th["accent_light"]};--accent-fill:{th["fill_light"]};'
           f'--accent-on:{th["fill_light_on"]};--accent-fill-hover:{th["fill_light_hover"]};}}']
    for tone, v in th["tones"].items():
        out.append(f'{sel} .ps-tone-{tone}{{background:{v.get("paint", "") + ("," if v.get("paint") else "")}{v["bg"]};--ps-band-bg:{v["bg"]};}}')
        if v.get("grain"):
            out.append(f'{sel} .ps-tone-{tone}{{position:relative;isolation:isolate;}}'
                       f'{sel} .ps-tone-{tone}::before{{content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;opacity:.06;background-image:{GRAIN};}}')
    out.append(f'{sel} .rise-footer{{background:{th["tones"][th["base"]]["bg"]};}}{sel} .rise-footer .rf-cta{{background:{th["card"]};}}'
               f'{sel} .rise-footer .rf-h{{color:{th["accent"]};}}{sel} .ps-lead{{color:color-mix(in srgb,{th["text"]} 88%,transparent);}}'
               f'{sel} .ps-light .ps-lead{{color:#3d3a35;}}')
    out.append(f'{sel} .ps-ticket{{--accent:{th["accent"]};--ps-accent:{th["accent"]};background:{th.get("ticket", "#0a1532")};}}')
    if th.get("red"):
        out.append(f'{sel} .ps-stub{{box-shadow:inset 0 4px 0 {th["red"]};}}')
    f = th.get("fonts")
    if f:
        serif = f'"{f["serif"]}",Georgia,"Times New Roman",serif'
        reset = 'font-variation-settings:normal !important;font-stretch:normal !important;'
        out.append(f'{sel} .ps-serif, {sel} .ps-h1{{font-family:{serif} !important;{reset}font-weight:500;letter-spacing:.03em;line-height:1;}}')
        if f.get("script"):
            out.append(f'{sel} .ps-h2, {sel} .rise-footer .rf-title{{font-family:"{f["script"]}",{serif} !important;{reset}'
                       'font-weight:400;text-transform:none;letter-spacing:0 !important;line-height:1.1;}')
        else:
            out.append(f'{sel} .ps-h2{{font-family:{serif} !important;{reset}font-weight:500;letter-spacing:.03em;line-height:1;}}')
        if f.get("eyebrow_serif"):
            out.append(f'{sel} .eyebrow{{font-family:{serif};{reset}font-weight:700;letter-spacing:.16em;}}')
    return "\n".join(out)


COMPONENT_CSS = r"""
/* Page-system components (pages/components.py). One stylesheet for every spec page; no page-level CSS. */
#rise-page.ps-page { color: #e7e3ea; }
#rise-page .ps-band { padding: 64px 0; }
@media (min-width: 640px) { #rise-page .ps-band { padding: 96px 0; } }
#rise-page .ps-mt-3 { margin-top: 12px; }
#rise-page .ps-h1, #rise-page .ps-h2 { color: var(--ps-text, #f6f1e6); overflow-wrap: normal; }
#rise-page .ps-light { color: #22293a; }
#rise-page .ps-light .ps-h2, #rise-page .ps-light .ps-serif { color: #141a26; }
#rise-page .ps-lead { margin-top: 20px; max-width: 40rem; font-size: 1.125rem; line-height: 1.6; color: rgba(231,227,234,.85); }
#rise-page .ps-light .ps-lead { color: #3a4155; }
#rise-page .ps-head { max-width: 48rem; margin-bottom: 40px; }
#rise-page .ps-btns { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 32px; }
#rise-page .btn-primary { color: var(--accent-on, #fff); }
#rise-page .ps-btn-on-light { color: #0a1532; background: rgba(10,21,50,.08); }
#rise-page .ps-btn-on-light:hover { background: rgba(10,21,50,.14); }
/* hero.plate: the art plate at native 16:9 (never cropped); text over it from 1100px, under it below that. */
#rise-page .ps-plate { position: relative; overflow: hidden; }
#rise-page .ps-plate-media { position: relative; }
#rise-page .ps-plate-img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; max-width: none; }
#rise-page .ps-plate-body { padding: 40px 0 56px; }
#rise-page .ps-plate .ps-lead { color: rgba(246,241,230,.88); }
#rise-page .ps-tagline { margin-top: 10px; font-family: "Cormorant Garamond", Georgia, serif; font-style: italic; font-size: 1.75rem; line-height: 1.2; color: #f6f1e6; }
@media (min-width: 1100px) {
  #rise-page .ps-plate-media::after { content: ""; position: absolute; inset: 0;
    background: linear-gradient(90deg, rgba(8,16,40,.92) 0%, rgba(8,16,40,.78) 30%, rgba(8,16,40,.25) 52%, rgba(8,16,40,0) 66%); }
  #rise-page .ps-plate-body { position: absolute; inset: 0; display: flex; align-items: center; padding: 0; }
  #rise-page .ps-plate-copy { max-width: 34rem; }
  #rise-page .ps-tagline { font-size: 2.25rem; }
}
/* hero.keyart: titled art full-bleed at native 16:9, text block under it, centred. */
#rise-page .ps-key-img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; max-width: none; }
#rise-page .ps-key-body { position: relative; padding: 40px 0 56px; text-align: center; }
#rise-page .ps-key-body .ps-lead { margin-left: auto; margin-right: auto; max-width: 44rem; }
#rise-page .ps-key-body .ps-btns { justify-content: center; }
@media (min-width: 640px) { #rise-page .ps-key-body { padding: 56px 0 80px; } #rise-page .ps-key-body .ps-lead { font-size: 1.25rem; } }
/* ticket: one when/where card. */
#rise-page .ps-ticket { position: relative; display: grid; border-radius: 8px; background: #0a1532; color: #e7e3ea; box-shadow: 0 24px 60px rgba(10,21,50,.18); }
#rise-page .ps-stub { padding: 28px 24px; border-bottom: 2px dashed rgba(246,241,230,.22); }
#rise-page .ps-ticket .ps-date { margin-top: 8px; font-size: clamp(2.25rem, 4.2vw, 3.25rem); line-height: 1; color: #f6f1e6; }
#rise-page .ps-note { margin-top: 12px; font-size: .9375rem; color: rgba(231,227,234,.8); }
#rise-page .ps-ticket-body { display: grid; gap: 28px; padding: 28px 24px; }
#rise-page .ps-tlabel { display: flex; align-items: center; gap: 8px; font-size: .8125rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: rgba(231,227,234,.7); }
#rise-page .ps-times { list-style: none; margin: 14px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 10px; }
#rise-page .ps-time { display: inline-flex; align-items: center; min-height: 44px; padding: 0 20px; border-radius: 999px; border: 1px solid var(--ticket-accent, var(--ps-accent, #f2b650));
  color: var(--ticket-accent, var(--ps-accent, #f2b650)); font-size: 1.25rem; font-weight: 700; }
#rise-page .ps-place { margin-top: 12px; font-size: 1.375rem; font-weight: 800; color: #fff; }
#rise-page .ps-place a { color: inherit; text-decoration: underline; text-decoration-thickness: 2px; text-decoration-color: var(--ps-accent, #f2b650); text-underline-offset: 5px; border-radius: 4px; }
#rise-page .ps-place a:hover { text-decoration-thickness: 3px; }
#rise-page .ps-place a:focus-visible { outline: 2px solid var(--ps-accent, #f2b650); outline-offset: 4px; }
#rise-page .ps-addr { margin-top: 2px; color: rgba(231,227,234,.85); }
#rise-page .ps-link { display: inline-block; margin-top: 10px; font-weight: 650; color: #fff; text-decoration: underline; text-decoration-color: var(--ps-accent, #f2b650); text-underline-offset: 4px; }
#rise-page .ps-tchips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
#rise-page .ps-chip { display: inline-flex; align-items: center; gap: 8px; min-height: 40px; padding: 0 16px; border-radius: 999px; font-size: 14px; font-weight: 650; background: rgba(255,255,255,.1); color: #fff; }
@media (min-width: 900px) {
  #rise-page .ps-ticket { grid-template-columns: minmax(260px, 1fr) 2.2fr; }
  #rise-page .ps-stub { padding: 40px; border-bottom: 0; border-right: 2px dashed rgba(246,241,230,.22); display: flex; flex-direction: column; justify-content: center; }
  #rise-page .ps-ticket::before, #rise-page .ps-ticket::after { content: ""; position: absolute; left: calc(100% / 3.2 - 13px); width: 26px; height: 26px; border-radius: 50%; background: inherit; }
  #rise-page .ps-band .ps-ticket::before, #rise-page .ps-band .ps-ticket::after { background: var(--ps-band-bg, #f3eee3); }
  #rise-page .ps-ticket::before { top: -13px; } #rise-page .ps-ticket::after { bottom: -13px; }
  #rise-page .ps-ticket-body { grid-template-columns: 1fr 1fr; padding: 40px; column-gap: 40px; }
}
/* list */
#rise-page .ps-list { display: grid; gap: 16px 40px; margin: 0; }
@media (min-width: 768px) { #rise-page .ps-list { grid-template-columns: 1fr 1fr; } #rise-page .ps-list > .ps-item:last-child:nth-child(odd) { grid-column: 1 / -1; } }
#rise-page .ps-item { border-top: 1px solid rgba(255,255,255,.16); padding-top: 20px; }
#rise-page .ps-item dt { font-size: 1.125rem; font-weight: 800; color: #fff; }
#rise-page .ps-item dd { margin: 8px 0 0; color: rgba(231,227,234,.82); }
#rise-page .ps-light .ps-item { border-color: rgba(10,21,50,.14); } #rise-page .ps-light .ps-item dt { color: #0a1532; } #rise-page .ps-light .ps-item dd { color: #3a4155; }
/* photos: 8px radius in a fixed-ratio slot */
#rise-page .ps-photo { position: relative; margin: 0; overflow: hidden; border-radius: 8px; aspect-ratio: 3 / 2; background: #151a1f; }
#rise-page .ps-photo.ps-portrait { aspect-ratio: 3 / 4; }
#rise-page .ps-photo img { position: absolute; inset: 0; width: 100%; height: 100%; max-width: none; object-fit: cover; }
/* split */
#rise-page .ps-split { display: grid; gap: 40px; align-items: center; }
@media (min-width: 1024px) {
  #rise-page .ps-split { grid-template-columns: 1fr 1fr; gap: 64px; }
  #rise-page .ps-split-portrait { grid-template-columns: 5fr 7fr; }
  #rise-page .ps-split-portrait.ps-photo-right { grid-template-columns: 7fr 5fr; }
  #rise-page .ps-photo-right > .ps-photo { order: 2; }
}
/* gallery: lead + up to 4 (lead full width and a 2-up grid on phones; lead spans 2x2 on desktop) */
#rise-page .ps-gallery { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
#rise-page .ps-gallery > :first-child { grid-column: 1 / -1; }
@media (min-width: 900px) {
  #rise-page .ps-gallery { grid-template-columns: repeat(4, 1fr); gap: 16px; }
  #rise-page .ps-gallery > :first-child { grid-column: span 2; grid-row: span 2; aspect-ratio: auto; }
}
/* faq */
#rise-page .ps-faq { border-top: 1px solid rgba(255,255,255,.12); }
#rise-page .ps-q { border-bottom: 1px solid rgba(255,255,255,.12); padding: 16px 0; }
#rise-page .ps-q summary { display: flex; align-items: center; justify-content: space-between; gap: 16px; cursor: pointer; list-style: none; font-weight: 700; color: #fff; }
#rise-page .ps-q summary::-webkit-details-marker { display: none; }
#rise-page .ps-plus { font-size: 1.5rem; color: var(--ps-accent, #f44a6f); transition: transform .2s; }
#rise-page .ps-q[open] .ps-plus { transform: rotate(45deg); }
#rise-page .ps-q p { margin-top: 12px; max-width: 48rem; color: rgba(231,227,234,.82); }
/* invite: text a friend + equal-width downloads */
#rise-page .ps-invite { display: grid; gap: 32px; }
@media (min-width: 1024px) { #rise-page .ps-invite { grid-template-columns: 1fr 1fr; gap: 64px; align-items: start; } #rise-page .ps-invite .ps-head { margin-bottom: 0; } }
#rise-page .ps-friend { border-radius: 8px; background: rgba(255,255,255,.07); padding: 24px; }
#rise-page .ps-msg { position: relative; border-radius: 8px; background: #f6f1e6; color: #0a1532; padding: 18px 20px; font-size: 1.0625rem; line-height: 1.55; overflow-wrap: anywhere; }
#rise-page .ps-friend .ps-btns { margin-top: 20px; }
#rise-page .ps-share { display: grid; gap: 32px; margin-top: 56px; align-items: start; }
@media (min-width: 640px) { #rise-page .ps-share { grid-template-columns: repeat(2, minmax(0, 340px)); gap: 32px; } }
#rise-page .ps-share-fig { margin: 0; }
@media (min-width: 640px) { #rise-page .ps-share.ps-one { grid-template-columns: minmax(0, 640px); } }
#rise-page .ps-share-img { display: block; overflow: hidden; border-radius: 8px; }
#rise-page .ps-share-img img { display: block; width: 100%; height: auto; max-width: none; transition: transform .3s; }
#rise-page .ps-share-img:hover img { transform: scale(1.02); }
#rise-page .ps-dl { margin-top: 14px; }
/* ---- phase 3 components (hero.text, hero.photo, facts, steps, cards, band, sermons) ---- */
#rise-page .ps-hero-copy { max-width: 60rem; }
#rise-page .ps-hero .ps-h1 { color: var(--ps-text, #efe9de); }
#rise-page .ps-hero-lead { margin-top: 24px; max-width: 36rem; font-size: 1.125rem; line-height: 1.6; color: rgba(231,227,234,.85); }
@media (min-width: 640px) { #rise-page .ps-hero-lead { font-size: 1.25rem; } }
#rise-page .ps-hero-grid { display: grid; gap: 40px; }
@media (min-width: 1024px) { #rise-page .ps-hero-grid { grid-template-columns: 1.3fr 1fr; align-items: end; } }
#rise-page .ps-jumps { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 20px; }
#rise-page .ps-jump { display: inline-flex; align-items: center; min-height: 40px; padding: 0 16px; border-radius: 999px; font-size: 14px; font-weight: 650;
  color: #fff; background: rgba(255,255,255,.08); text-decoration: none; }
#rise-page .ps-jump:hover { background: rgba(255,255,255,.16); }
#rise-page .ps-strong { font-weight: 700; color: #fff; }
#rise-page .ps-light .ps-strong { color: #0e1114; }
#rise-page .ps-a { font-weight: 600; color: #fff; text-decoration: underline; text-decoration-color: var(--ps-accent, #f44a6f); text-underline-offset: 4px; }
#rise-page .ps-a:hover { text-decoration-thickness: 2px; }
#rise-page .ps-light .ps-a { color: #0e1114; }
#rise-page .ps-tone-crimson .ps-a, #rise-page .ps-fact a { text-decoration-color: rgba(255,255,255,.7); }
#rise-page .ps-note-line { margin-top: 20px; max-width: 48rem; color: rgba(231,227,234,.8); }
#rise-page .ps-bullets { margin: 20px 0 0; padding-left: 1.25rem; list-style: disc; display: grid; gap: 10px; max-width: 40rem; color: rgba(231,227,234,.85); }
#rise-page .ps-bullets li::marker { color: var(--ps-accent, #f44a6f); }
#rise-page .ps-quote { margin: 28px 0 0; padding-left: 20px; border-left: 3px solid var(--ps-accent, #f44a6f); max-width: 40rem; }
#rise-page .ps-quote p { font-size: 1.125rem; line-height: 1.6; font-style: italic; color: #fff; }
#rise-page .ps-cite { display: block; margin-top: 10px; font-style: normal; font-size: .875rem; color: rgba(231,227,234,.7); }
#rise-page .ps-cap { margin-top: 10px; font-size: .875rem; color: rgba(231,227,234,.7); }
#rise-page .ps-fig { margin: 0; }
#rise-page .ps-photo.ps-landscape { aspect-ratio: 3 / 2; }
/* tones on the rise theme: crimson and navy carry white text; the eyebrow and accent turn white on crimson */
#rise-page .ps-tone-crimson { --ps-accent: #fff; color: #fff; }
#rise-page .ps-tone-crimson .eyebrow { color: rgba(255,255,255,.85); }
#rise-page .ps-tone-crimson .ps-lead, #rise-page .ps-tone-crimson .ps-bullets { color: rgba(255,255,255,.92); }
#rise-page .ps-tone-crimson .btn-primary { background: #fff; color: #b0002c; }
#rise-page .ps-tone-crimson .btn-primary:hover { background: #f4eef0; }
/* facts */
#rise-page .ps-facts { display: grid; gap: 24px; }
@media (min-width: 640px) { #rise-page .ps-facts { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1024px) { #rise-page .ps-facts.ps-n3 { grid-template-columns: repeat(3, 1fr); } }
#rise-page .ps-fact { border-radius: 8px; padding: 24px; color: #fff; }
@media (min-width: 640px) { #rise-page .ps-fact { padding: 32px; } }
#rise-page .ps-fact-crimson { background: #e00b40; } #rise-page .ps-fact-navy { background: #243348; } #rise-page .ps-fact-ink { background: #0e1114; }
#rise-page .ps-tone-ink .ps-fact-ink { background: #151a1f; }
#rise-page .ps-fact-label { font-size: .875rem; font-weight: 700; color: rgba(255,255,255,.9); }
#rise-page .ps-fact-big { margin-top: 8px; font-size: 2.25rem; line-height: 1; color: #fff; }
@media (min-width: 640px) { #rise-page .ps-fact-big { font-size: 3rem; } }
#rise-page .ps-fact-place { margin-top: 8px; font-size: 1.5rem; line-height: 1.2; font-weight: 800; color: #fff; }
#rise-page .ps-fact-line { margin-top: 8px; color: rgba(255,255,255,.85); }
#rise-page .ps-fact-link { display: inline-block; margin-top: 12px; font-weight: 600; color: #fff; text-decoration: underline; text-underline-offset: 4px; }
#rise-page .ps-rows { margin: 20px 0 0; display: grid; gap: 0; }
#rise-page .ps-rows > div { display: flex; justify-content: space-between; gap: 16px; padding: 10px 0; border-top: 1px solid rgba(255,255,255,.2); }
#rise-page .ps-rows dt { color: rgba(255,255,255,.85); } #rise-page .ps-rows dd { margin: 0; font-weight: 800; color: #fff; }
/* steps */
#rise-page .ps-steps { list-style: none; margin: 0; padding: 0; display: grid; gap: 16px; }
@media (min-width: 640px) { #rise-page .ps-steps { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1024px) { #rise-page .ps-steps.ps-n4 { grid-template-columns: repeat(4, 1fr); } #rise-page .ps-steps.ps-n3 { grid-template-columns: repeat(3, 1fr); } }
#rise-page .ps-step { border-radius: 8px; background: rgba(255,255,255,.05); padding: 24px; }
#rise-page .ps-num { font-size: 3rem; line-height: 1; color: var(--ps-accent, #f44a6f); }
#rise-page .ps-step-t { margin-top: 16px; font-size: 1.25rem; font-weight: 800; line-height: 1.25; color: #fff; }
#rise-page .ps-step-x { margin-top: 8px; color: rgba(231,227,234,.82); }
#rise-page .ps-step-rows > .ps-step-row { display: grid; gap: 20px; padding: 48px 0; border-top: 1px solid rgba(255,255,255,.12); scroll-margin-top: 96px; }
#rise-page .ps-step-rows > .ps-step-row:first-child { border-top: 0; padding-top: 0; }
#rise-page .ps-step-rows > .ps-step-row:last-child { padding-bottom: 0; }
#rise-page .ps-step-row .ps-lead:first-child { margin-top: 0; }
@media (min-width: 1024px) { #rise-page .ps-step-rows > .ps-step-row { grid-template-columns: 5fr 7fr; gap: 64px; padding: 64px 0; } }
/* cards */
#rise-page .ps-cards { display: grid; gap: 16px; }
@media (min-width: 640px) { #rise-page .ps-cards.ps-c2 { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 640px) { #rise-page .ps-cards { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1024px) { #rise-page .ps-cards.ps-c3 { grid-template-columns: repeat(3, 1fr); } #rise-page .ps-cards.ps-c4 { grid-template-columns: repeat(4, 1fr); } }
#rise-page .ps-card { display: block; border-radius: 8px; background: rgba(255,255,255,.05); padding: 24px; color: inherit; text-decoration: none; scroll-margin-top: 96px; }
@media (min-width: 640px) { #rise-page .ps-card { padding: 28px; } }
#rise-page .ps-card > .ps-photo { margin: -4px -4px 20px; }
#rise-page a.ps-card-link:hover { background: rgba(255,255,255,.09); }
#rise-page a.ps-card-link .ps-card-t { text-decoration: underline; text-decoration-color: transparent; text-underline-offset: 4px; }
#rise-page a.ps-card-link:hover .ps-card-t { text-decoration-color: var(--ps-accent, #f44a6f); }
#rise-page .ps-card-eyebrow { font-size: .875rem; font-weight: 700; color: var(--ps-accent, #f44a6f); }
#rise-page .ps-card-t { margin-top: 6px; font-size: 1.25rem; font-weight: 800; line-height: 1.25; color: #fff; }
#rise-page .ps-card > .ps-card-t:first-child { margin-top: 0; }
#rise-page .ps-card-meta { margin-top: 4px; font-size: .875rem; font-weight: 600; color: rgba(231,227,234,.7); }
#rise-page .ps-card-x { margin-top: 10px; color: rgba(231,227,234,.82); }
#rise-page .ps-links { list-style: none; margin: 16px 0 0; padding: 0; display: grid; gap: 10px; }
#rise-page .ps-arrow::after { content: " \2192"; }
#rise-page .ps-link-line { display: block; margin-top: 2px; font-size: .875rem; color: rgba(231,227,234,.7); }
#rise-page .ps-more { margin-top: 16px; border-top: 1px solid rgba(255,255,255,.12); padding-top: 12px; }
#rise-page .ps-more summary { display: flex; justify-content: space-between; align-items: center; min-height: 40px; cursor: pointer; list-style: none; font-weight: 700; color: #fff; }
#rise-page .ps-more summary::-webkit-details-marker { display: none; }
#rise-page .ps-more[open] .ps-plus { transform: rotate(45deg); }
#rise-page .ps-more .ps-links { margin-top: 8px; }
#rise-page .ps-more .ps-a { font-weight: 500; }
#rise-page .ps-figs { display: grid; gap: 16px; margin-top: 40px; }
@media (min-width: 640px) { #rise-page .ps-figs.ps-n2 { grid-template-columns: repeat(2, 1fr); } #rise-page .ps-figs.ps-n3 { grid-template-columns: repeat(3, 1fr); } }
#rise-page .ps-figs figure { margin: 0; }
#rise-page .ps-head + .ps-figs { margin-top: 0; }
/* band */
#rise-page .ps-callout { max-width: 52rem; }
#rise-page .ps-band2 { display: grid; gap: 48px; }
@media (min-width: 1024px) { #rise-page .ps-band2 { grid-template-columns: 1fr 1fr; gap: 64px; } }
#rise-page .ps-actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 28px; }
#rise-page .ps-action { display: inline-flex; align-items: center; min-height: 44px; padding: 0 20px; border-radius: 999px; font-weight: 700;
  background: #fff; color: #b0002c; text-decoration: none; }
#rise-page .ps-action:hover { background: #f4eef0; }
#rise-page .ps-tone-ink .ps-action, #rise-page .ps-tone-ink2 .ps-action, #rise-page .ps-tone-navy .ps-action { background: #e00b40; color: #fff; }
/* sermons (Watch): latest message, list, past series */
#rise-page .ps-latest { margin-bottom: 64px; }
@media (min-width: 640px) { #rise-page .ps-latest { margin-bottom: 96px; } }
#rise-page .ps-watch .ps-past { margin-top: 64px; }
#rise-page .ps-watch .ps-h2 { color: #fff; }
/* faq extras */
#rise-page .ps-q .ps-a-p { margin-top: 12px; }
#rise-page .ps-ref { margin-top: 10px; font-size: .875rem; color: rgba(231,227,234,.65); }
/* closing (page-system): 3:2 photo at every width, full rectangle (review round 3). */
.rise-footer.ps-footer .rf-cta { align-items: center; }
.rise-footer.ps-footer .rf-photo { aspect-ratio: 3 / 2; min-height: 0; }
@media (min-width: 900px) { .rise-footer.ps-footer .rf-cta { grid-template-columns: 1fr 1fr; } }
.rise-footer.ps-footer .rf-photo img { object-position: 50% 50%; }
.rise-footer.ps-footer .rf-title { text-transform: uppercase; }
.rise-footer.ps-footer .ps-close-note { margin-top: 12px; }
.rise-footer.ps-footer .rf-btns { margin-top: 0; }
.rise-footer.ps-footer .rf-h { color: var(--ps-accent, #f44a6f); }
@media (min-width: 900px) { .rise-footer.ps-footer .rf-photo { margin: 40px 40px 40px 0; } }
"""
