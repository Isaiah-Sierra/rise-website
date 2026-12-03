"""Build the /making-change Page Header Code Injection.

The page is one Squarespace Code Block (the Making Change microsite, #mcpage) with its own logo bar and footer.
This injection makes it sit inside the site without touching its colours, fonts or content:
  - hides the microsite's logo (the site header already carries the Rise logo);
  - keeps its section links (.mcnav) as a slim sticky sub-nav docked under the fixed site header (#rise-header),
    with scroll-margin so anchor jumps land below both bars, and marks the section in view;
  - hides the microsite's small footer and renders the site's redesign footer instead, inside a shadow root so the
    redesign CSS and the microsite CSS cannot touch each other.

Output: inject.html -> Pages > Making Change > Settings > Advanced > Page Header Code Injection.
Run:    python making-change/build.py
"""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent

_spec = importlib.util.spec_from_file_location("home_build", SQ / "home" / "build.py")
home = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(home)

START, END = "<!-- rise-making-change START (making-change/build.py) -->", "<!-- rise-making-change END -->"

CSS = """
/* Making Change microsite inside the site. Layout only: no colour, font family or content changes.
   html body raises specificity above the microsite's own #mcpage rules, which load later in the page. */
html body #mcpage .top a.brand { display: none !important; }
html body #mcpage .top { position: sticky; top: var(--mc-hh, 64px); z-index: 60; }
html body #mcpage .top .wrap { padding-top: 10px; padding-bottom: 10px; }
html body #mcpage nav.mcnav { gap: 6px 28px; }
html body #mcpage nav.mcnav a { line-height: 1.2; }
html body #mcpage nav.mcnav a[aria-current="true"] { color: var(--sage) !important; }
html body #mcpage [id] { scroll-margin-top: var(--mc-off, 116px) !important; }
html body #mcpage .foot { display: none !important; }
/* Page system phase 3: the hero art carries baked-in text, so it is never cropped (lint L1); it was 16% (1440) to 67% (390). */
html body #mcpage .hero img.herobg { object-fit: contain !important; }
@media (max-width: 600px) { html body #mcpage .hero img.herobg { object-position: 50% 0 !important; } }
/* Sticky needs every ancestor between #mcpage and the page to leave overflow visible. */
.page-section:has(#mcpage), .page-section:has(#mcpage) .content-wrapper, .page-section:has(#mcpage) .content,
.sqs-block:has(#mcpage), .sqs-block:has(#mcpage) .sqs-block-content, .sqs-code-container:has(#mcpage) { overflow: visible !important; }
/* Week picker in #mc-sermons (no colour changes: the unselected weeks dim, the selected one gets a rule). */
html body #mcpage #mc-sermons .pl-item[role=button] { cursor: pointer; transition: opacity .2s; padding-left: 14px; }
html body #mcpage #mc-sermons .pl-item[role=button]:not(.mc-on) { opacity: .62; }
html body #mcpage #mc-sermons .pl-item[role=button]:hover, html body #mcpage #mc-sermons .pl-item[role=button]:focus-visible { opacity: 1; }
html body #mcpage #mc-sermons .pl-item.mc-on { box-shadow: inset 3px 0 0 currentColor; }
html body #mcpage #mc-sermons .pl-item .mc-t { margin: 4px 0 0; font-size: 14px; line-height: 1.35; opacity: .85; }
@media (max-width: 600px) {
  html body #mcpage .top .wrap { padding-left: 0; padding-right: 0; }
  html body #mcpage nav.mcnav { flex-wrap: nowrap; overflow-x: auto; width: 100%; padding: 0 20px; gap: 22px; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
  html body #mcpage nav.mcnav::-webkit-scrollbar { display: none; }
  html body #mcpage nav.mcnav a { flex: none; white-space: nowrap; }
}
"""

JS = r"""
(function(){
  function init(){
    var page = document.getElementById('mcpage'); if (!page) return;
    var top = page.querySelector('.top'), nav = page.querySelector('nav.mcnav');
    // Copy fixes (2026-11-25): the series is over and groups keep using it. Each swap needs the exact old text, so a
    // later edit of the code block itself simply wins. Stopgap until the code block text is edited (see COPY below).
    COPY.forEach(function(c){ var el = page.querySelector(c[0]); if (el && el.innerHTML.trim() === c[1]) el.innerHTML = c[2]; });
    // Stale boxes (series over): remove a card whose heading matches exactly.
    DROP.forEach(function(c){ [].slice.call(page.querySelectorAll(c[0])).forEach(function(el){ var h = el.querySelector('h3'); if (h && h.textContent.trim() === c[1]) el.parentNode.removeChild(el); }); });
    // Sermons: the block embedded the whole playlist, so only one message showed. Each week now plays its own video.
    var sec = document.getElementById('mc-sermons'), W = WEEKS;
    var ifr = sec && sec.querySelector('.vid iframe'), items = sec ? [].slice.call(sec.querySelectorAll('.pl-item')) : [];
    if (ifr && items.length === W.length) {
      var play = function(i, auto){
        ifr.src = 'https://www.youtube-nocookie.com/embed/' + W[i].id + '?rel=0' + (auto ? '&autoplay=1' : '');
        ifr.title = 'Making Change, week ' + (i + 1) + ': ' + W[i].title;
        items.forEach(function(it, j){ it.setAttribute('aria-pressed', j === i ? 'true' : 'false'); it.classList.toggle('mc-on', j === i); });
      };
      items.forEach(function(it, i){
        it.setAttribute('role', 'button'); it.tabIndex = 0;
        var lb = it.querySelector('.lbl'); if (lb) lb.textContent = 'Week ' + (i + 1) + ' · ' + W[i].sunday;
        var t = document.createElement('p'); t.className = 'mc-t'; t.textContent = W[i].title; it.appendChild(t);
        it.addEventListener('click', function(){ play(i, true); });
        it.addEventListener('keydown', function(e){ if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); play(i, true); } });
      });
      play(0, false);
      var tip = sec.querySelector('.pl-tip'); if (tip) tip.textContent = 'Pick a week to watch that message.';
    }
    function offsets(){
      var hh = 64, rh = document.getElementById('rise-header');
      if (rh) hh = Math.round(rh.getBoundingClientRect().height) || 64;
      page.style.setProperty('--mc-hh', hh + 'px');
      page.style.setProperty('--mc-off', (hh + (top ? top.offsetHeight : 0) + 12) + 'px');
    }
    offsets(); window.addEventListener('resize', offsets); setTimeout(offsets, 1500);
    if (nav && 'IntersectionObserver' in window) {
      var links = [].slice.call(nav.querySelectorAll('a[href^="#"]'));
      var io = new IntersectionObserver(function(es){
        es.forEach(function(e){ if (!e.isIntersecting) return;
          links.forEach(function(a){ var on = a.getAttribute('href') === '#' + e.target.id; if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
            if (on && nav.scrollWidth > nav.clientWidth) nav.scrollTo({ left: a.offsetLeft - 20, behavior: 'smooth' }); });
        });
      }, { rootMargin: '-40% 0px -55% 0px' });
      links.forEach(function(a){ var t = document.getElementById(a.getAttribute('href').slice(1)); if (t) io.observe(t); });
    }
    if (!document.getElementById('rise-mc-footer')) {
      var host = document.createElement('div'); host.id = 'rise-mc-footer';
      var root = host.attachShadow({ mode: 'open' });
      root.innerHTML = '<style>' + FOOTER_CSS + '</style>' + FOOTER_HTML;
      var main = document.getElementById('page') || document.querySelector('main');
      var fs = document.getElementById('footer-sections');
      if (fs && fs.parentNode) fs.parentNode.insertBefore(host, fs);
      else if (main) main.insertAdjacentElement('afterend', host); else document.body.appendChild(host);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
"""


# Text swaps on the native code block: (selector, exact current innerHTML, replacement). Series ended 2026-11-22;
# groups keep using the resources (2026-11-25). Wording matches home/current-series.json.
# Cards removed outright: (card selector, exact h3 text). The book was sold in the lobby during the series only.
DROP = [("#mc-next .box", "Grab the book")]

COPY = [
    ("#mc-downloads .head .sub", "Open in PDF or Excel. Print them or fill them in on screen.", "Open in PDF or Excel. Print them."),
    ('.hero .row a[href="#mc-sermons"]', "Watch the series", "Watch all 3 messages"),
    ("#mc-sermons .head .lbl", "Watch the series", "Watch all 3 messages"),
    ("#mc-families .head .sub",
     "Your kids are learning this in class every week. The Family Page brings it to your table: the story in one minute, a line to say together, dinner questions, a prayer, and activities for kids and teens.",
     "Your kids learned this in class during the series. The Family Page brings it to your table: the story in one minute, a line to say together, dinner questions, a prayer, and activities for kids and teens."),
]
SUNDAYS = ["November 8", "November 15", "November 22"]  # the series' three Sundays (home/SERIES.md, live /making-change)


def weeks() -> list:
    """The three Making Change messages, week 1 first, from the frozen sermon list."""
    s = json.loads((SQ / "pages" / "past-message-series" / "sermons.json").read_text(encoding="utf-8"))["sermons"]
    mc = sorted((x for x in s if x.get("series") == "Making Change"), key=lambda x: x["date"])
    if len(mc) != 3:
        raise SystemExit(f"FAIL: expected 3 Making Change messages in sermons.json, found {len(mc)}")
    return [{"id": x["youtubeId"], "title": x["title"], "sunday": d} for x, d in zip(mc, SUNDAYS)]


def main():
    src = (SQ / "home" / "source-vercel.html").read_text(encoding="utf-8")
    footer = src[src.index("<footer"):src.index("</footer>") + len("</footer>")]
    # Page system phase 3 (2026-11-26): the page-system closing (pages/components.py), topic making-change, instead of
    # home.site_footer()'s Sunday default; rise-group-table.jpg because groups keep using the series resources.
    import sys
    sys.path.insert(0, str(SQ / "pages"))
    import components as C
    tags = {k.lower(): v for k, v in json.loads((SQ / "assets" / "tags.json").read_text(encoding="utf-8"))["assets"].items()}
    urls = json.loads((SQ / "assets" / "urls.json").read_text(encoding="utf-8-sig"))["out"]
    ctx = C.Ctx({}, "rise", lambda n: urls[n], tags, lambda n, t: (t["w"], t["h"]), {})
    closing = C.closing(ctx, {
        "title": "A different way to live",
        "line": "Catch up on all three messages and grab the free resources. We can't wait to see you!",
        "buttons": [{"primary": "Get the group resources", "href": "#mc-downloads"}, {"ghost": "Plan your visit", "href": "/planyourvisit"}],
        "photo": "rise-group-table.jpg", "visit_label": "Sundays"}, "making-change", home.social_row())
    markup = home.house(home.clean('<div class="bg-ink text-mist">' + closing + "</div>"))  # round 3 house style
    css_path = SQ / "pages" / "_src" / "site.css"
    css = (css_path if css_path.exists() else SQ / "home" / "source-vercel.css").read_text(encoding="utf-8")
    css = re.sub(r"@font-face\{[^}]*\}", "", css).replace("var(--font-archivo)", "Archivo")
    css = re.sub(r"url\((/(?:brand|sunday|people|partners|content)/[^)]+)\)", lambda m: f"url({home.asset(m.group(1))})", css)
    # all:initial stops Squarespace's inherited body type (letter-spacing, transforms) at the shadow boundary. It sits in
    # the first-declared (lowest) cascade layer so the redesign's own layered :host rules (font, line-height) still win.
    ps_rules = "\n".join(l for l in C.COMPONENT_CSS.splitlines() if ".rise-footer.ps-footer" in l)
    shadow_css = ("@layer rise-reset{:host{all:initial;display:block;background:#0e1114}}" + css + home.DISPLAY_CSS + home.FOOTER_CSS + ps_rules
                  + ".ps-btns{display:flex;flex-wrap:wrap;gap:12px;margin-top:24px}")
    inject = (START + "<style>" + CSS + "</style><script>"
              + JS.replace("FOOTER_CSS", json.dumps(shadow_css)).replace("FOOTER_HTML", json.dumps(markup))
                  .replace("COPY.forEach", json.dumps(COPY) + ".forEach").replace("DROP.forEach", json.dumps(DROP) + ".forEach").replace("W = WEEKS", "W = " + json.dumps(weeks()))
              + "</script>" + END)
    for bad, why in (("\u2014", "em dash"), ("/_next/", "leftover Next.js asset")):
        if bad in inject:
            raise SystemExit(f"FAIL: {why} in inject.html")
    links = sorted(set(re.findall(r'href="(/[^"]*)"', markup)))
    allowed = set(home.LINKS.values()) | set(home.ANCHOR_LINKS.values()) | home.LIVE_EVENTS
    stray = [l for l in links if l.split("#")[0] not in allowed]
    if stray:
        raise SystemExit(f"FAIL: footer links not live slugs: {stray}")
    (HERE / "inject.html").write_text(inject, encoding="utf-8", newline="\n")
    print(f"inject.html {len(inject):,} bytes; footer markup {len(markup):,}; footer css {len(shadow_css):,}")
    print("footer internal links:", links)


if __name__ == "__main__":
    main()
