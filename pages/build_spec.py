"""Build a page from its spec: pages/<folder>/page.yaml -> inject.html (Page Header Code Injection) + preview.html.

Spec: docs/page-system-design.md (sections 4 to 8). Components: pages/components.py.

Usage (from any directory):
  python -I pages/build_spec.py <folder-or-slug>          static lint, then inject.html + preview.html
  python -I pages/build_spec.py <folder-or-slug> --draft  preview only (images not uploaded yet load from the folder)

Pipeline (the same one every code page uses): validate page.yaml against the component schemas -> static lint (slot
ratios from the tag manifest, repeats through 'contains' and 'set', closing topic, primary-CTA count, tone
alternation, copy rules) -> render -> build_page.clean() -> home.house() -> build_page.injection() -> build_page.check().
Any FAIL stops the build and names the field to change. The live lint (qa/lint_page.py) runs after publishing.
"""
import json
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path.insert(0, str(HERE))
import build_page  # noqa: E402  (shared CSS pipeline, clean(), injection(), check())
import components as C  # noqa: E402

home = build_page.home
TAGS_JSON = SQ / "assets" / "tags.json"
SITE = "https://www.risechurchtx.com"


def fail(msg: str):
    raise SystemExit("FAIL: " + msg)


def find_page(arg: str) -> Path:
    d = HERE / arg
    if (d / "page.yaml").is_file():
        return d / "page.yaml"
    for p in HERE.glob("*/page.yaml"):
        if (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("slug") == arg:
            return p
    fail(f"no page.yaml for {arg!r} (looked in pages/{arg}/ and every pages/*/page.yaml slug)")


def load_tags() -> dict:
    return {k.lower(): v for k, v in json.loads(TAGS_JSON.read_text(encoding="utf-8"))["assets"].items()}


def join_times(ts: list) -> str:
    ts = [str(t) for t in ts]
    return ts[0] if len(ts) == 1 else ", ".join(ts[:-1]) + " & " + ts[-1]


def build(arg: str, draft: bool) -> dict:
    spec_path = find_page(arg)
    folder = spec_path.parent
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    allowed = {"slug", "title", "topic", "theme", "noindex", "photos", "times", "values", "sections", "closing"}
    if set(spec) - allowed:
        fail(f"page.yaml: unknown key(s) {sorted(set(spec) - allowed)}; allowed {sorted(allowed)}")
    for k in ("slug", "title", "topic", "sections", "closing"):
        if not spec.get(k):
            fail(f"page.yaml: {k} is required")
    slug, topic = spec["slug"], spec["topic"]
    pages_json = json.loads((SQ / "qa" / "pages.json").read_text(encoding="utf-8"))["pages"]
    if slug not in pages_json and "/" + slug not in home.LINKS.values():
        fail(f"slug {slug}: not a live slug (home.LINKS) and not listed in qa/pages.json")
    if pages_json.get(slug, {}).get("topic", topic) != topic:
        fail(f"topic {topic} differs from qa/pages.json ({pages_json[slug]['topic']}); the live lint would check another topic")

    tags = load_tags()
    urls = json.loads((SQ / "assets" / "urls.json").read_text(encoding="utf-8-sig"))["out"]
    if spec.get("photos"):
        urls = {**urls, **json.loads((folder / spec["photos"]).read_text(encoding="utf-8"))}
    lower_urls = {k.lower(): v for k, v in urls.items()}

    def local(name: str):
        for sub in ("photos", "graphics", "."):
            p = folder / sub / name
            if p.is_file():
                return p
        p = SQ / "assets" / name
        return p if p.is_file() else None

    mode = {"preview": True}

    def resolve(name: str) -> str:
        if name.lower() in lower_urls and not (mode["preview"] and draft):
            return lower_urls[name.lower()]
        if mode["preview"]:
            p = local(name)
            if p:
                return p.relative_to(folder).as_posix() if folder in p.parents else "../../assets/" + p.name
        fail(f"{name} has no Squarespace URL (assets/urls.json or {spec.get('photos')}). Upload it one file at a time and record "
             "the URL, or build with --draft for a local preview.")

    def dims(name: str, t: dict):
        if t.get("w") and t.get("h"):
            return t["w"], t["h"]
        p = local(name)
        if not p:
            fail(f"{name}: tags.json has no w/h and no local file to measure; add w and h to its tag")
        from PIL import Image
        with Image.open(p) as im:
            return im.size

    times = spec.get("times")
    values = dict(spec.get("values") or {})
    values["url"] = f"{SITE}/{slug}"
    if times:
        values["times"] = join_times(times if isinstance(times, list) else [times])

    def render() -> tuple:
        ctx = C.Ctx(spec, spec.get("theme", "rise"), resolve, tags, dims, values)
        base = ctx.theme["base"]
        out, tones = [], []
        for k, sec in enumerate(spec["sections"]):
            if not isinstance(sec, dict) or len(sec) != 1:
                fail(f"sections[{k}]: each section is one component name mapped to its inputs")
            (name, inputs), = sec.items()
            where = f"sections[{k}] {name}"
            if name not in C.COMPONENTS:
                fail(f"{where}: unknown component; choose from {sorted(C.COMPONENTS)}")
            if name in C.HEROES and k != 0:
                fail(f"{where}: a hero must be the first section")
            tone = (inputs or {}).get("tone", base)
            if tone not in ctx.theme["tones"]:
                fail(f"{where}.tone: {tone!r} is not a tone of theme {ctx.theme_name} ({sorted(ctx.theme['tones'])})")
            if tones and tones[-1] == tone:
                fail(f"{where}.tone: {tone} again; adjacent sections alternate tones (reference-church rhythm). Pick another tone.")
            tones.append(tone)
            try:
                out.append(C.COMPONENTS[name](ctx, inputs or {}, where, tone))
            except C.SpecError as e:
                fail(str(e))
        if len(spec["sections"]) >= 5 and all(t == base for t in tones):
            fail("a page of 5+ sections needs at least one band (a section in a non-base tone)")
        try:
            foot = C.closing(ctx, spec["closing"], topic, home.social_row())
        except C.SpecError as e:
            fail(str(e))
        body = "".join(out)
        markup = (f'<div id="rise-page" data-page="{slug}" data-theme="{ctx.theme_name}" class="ps-page text-mist">{body}{foot}</div>')
        return ctx, markup

    # ---- static lint on the rendered spec
    ctx, raw = render()
    seen = {}
    for k, (n, slot, where) in enumerate(ctx.uses):
        t = tags.get(n, {})
        unit = t.get("set") or f"{n}#{k}"
        for s in [n] + [c.lower() for c in t.get("contains", [])]:
            seen.setdefault(s, {}).setdefault(unit, []).append(where)
    rep = [f"{s} shown {len(u)}x ({'; '.join(w[0] for w in u.values())})" for s, u in seen.items() if len(u) > 1]
    if rep:
        fail("repeated photo or artwork (counting what each graphic contains): " + " | ".join(rep))
    prim = {}
    for href, label in re.findall(r'class="btn btn-primary" href="([^"]*)"[^>]*>(?:<svg.*?</svg>)?([^<]*)', raw):
        prim[(label.strip().lower(), href)] = prim.get((label.strip().lower(), href), 0) + 1
    over = [f"{l} -> {h} x{n}" for (l, h), n in prim.items() if n > 2]
    if over:
        fail("primary button used more than twice (closing included): " + ", ".join(over))
    ids = set(re.findall(r'\sid="([^"]+)"', raw))
    dead = sorted({h for h in re.findall(r'href="#([^"]+)"', raw)} - ids)
    if dead:
        fail("in-page link(s) to an id the page does not have: " + ", ".join("#" + d for d in dead) + " (give the section an id)")

    css = build_page.stylesheet("", False)
    extra_css = C.COMPONENT_CSS + "".join(ctx.css) + C.theme_css(ctx.theme_name)
    pcss = build_page.page_css(css, slug) + extra_css
    known = build_page.css_classes(css + home.FOOTER_CSS + extra_css)
    fonts = ctx.theme.get("fonts")
    head = ""
    if spec.get("noindex"):
        head += '<meta name="robots" content="noindex, nofollow">'
    if fonts:
        head += f'<link href="https://fonts.googleapis.com/css2?{fonts["link"]}&display=swap" rel="stylesheet">'
    js = "".join(dict.fromkeys(ctx.js))
    marker = f"<!-- rise-page {slug}: built by pages/build_page.py -->"

    def finish(preview: bool) -> tuple:
        mode["preview"] = preview
        c2, m = render()
        m = home.house(build_page.clean(m, slug))
        inj = build_page.injection(pcss, m, slug, js)
        inj = inj.replace(marker, f"<!-- rise-page {slug}: built by pages/build_spec.py from "
                                  f"pages/{folder.name}/page.yaml -->" + head, 1)
        if spec.get("noindex") and 'name="robots" content="noindex' not in inj:
            fail("noindex requested but the robots meta is missing")
        for bad, why in [("—", "em dash"), ("a.m.", "a.m. (house style 8a)"), ("p.m.", "p.m. (house style 8p)"),
                         ("googleusercontent", "hotlinked Google image"), ("{{rise-asset:", "pending image token")]:
            if bad in m:
                fail(f"{why} in the page")
        unknown = []
        if not preview:
            unknown = build_page.check(slug, "spec", m, inj, known, m)
            if slug == "give":
                build_page.give_links(m)  # the two Pushpay links, byte for byte, or the build stops
        return inj, unknown, c2

    prev, _, _ = finish(True)
    header = (SQ / "site" / "site-header.html").read_text(encoding="utf-8")
    preview_html = ("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                    f"<title>preview {slug}</title>{header}</head><body style='margin:0'><main><div id='page-regions'>native sections (hidden)</div></main>"
                    + prev.replace('loading="lazy"', 'loading="eager"') + "</body></html>")
    (folder / "preview.html").write_text(preview_html, encoding="utf-8", newline="\n")
    info = {"slug": slug, "preview": len(preview_html), "notes": ctx.notes, "uses": [u[0] for u in ctx.uses]}
    if not draft:
        inj, unknown, _ = finish(False)
        (folder / "inject.html").write_text(inj, encoding="utf-8", newline="\n")
        info.update(inject=len(inj), unknown=unknown)
    return info


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    info = build(args[0], "--draft" in argv)
    print(f"{info['slug']}: preview.html {info['preview']:,} B" + (f", inject.html {info['inject']:,} B" if "inject" in info else " (draft: no inject.html)"))
    print("images:", ", ".join(dict.fromkeys(info["uses"])))
    for n in info["notes"]:
        print(n)
    if info.get("unknown"):
        print("classes-not-in-css", info["unknown"])
    print("static lint: PASS (ratios, repeats, closing topic, primary CTAs, tones, copy)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
