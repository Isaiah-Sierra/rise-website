"""Site-wide header in the redesign's look (apps/rise-site/components/Header.tsx + Logo.tsx).

Position: fixed, not sticky. Squarespace's wrappers (overflow on ancestors) break position: sticky, so the header
scrolled away on the live site. A 4rem dark spacer (#rise-header-spacer) after it keeps content from hiding underneath,
on every page except the homepage, where the hero runs under the header (home/build.py pads the hero by 4rem instead).
Background: transparent at scroll 0 on the homepage only (as on rise-site-sage), else rgba(14,17,20,.85) + blur.
Also adds the "Upcoming events" title to the native /events list (that page has no title of its own).
DEPLOY ORDER: this header and the homepage injection change together (the spacer moved into the hero). Install both.

Output: site-header.html -> Settings > Developer Tools > Code Injection > Header (every page).
Self-contained: every rule is scoped to #rise-header / #rise-menu, so native Squarespace pages are
untouched apart from hiding Squarespace's own header.
"""
import json
from pathlib import Path

import importlib.util

# Round 5: the contact pop-up modal lives in site/contact_form.py (loaded by path; the builds run with python -I).
_cf = importlib.util.spec_from_file_location("contact_form", Path(__file__).resolve().parent / "contact_form.py")
contact_form = importlib.util.module_from_spec(_cf)
_cf.loader.exec_module(contact_form)

HERE = Path(__file__).parent
URLS = json.loads((HERE.parent / "assets" / "urls.json").read_text(encoding="utf-8-sig"))["out"]
ICON = URLS["rise-icon.png"]

NAV = [("/planyourvisit", "Visit"), ("/past-message-series", "Watch"), ("/groups", "Groups"),
       ("/events", "Events"), ("/next-steps", "Next steps"), ("/give", "Give")]
# Round 3 house style: RISE in caps as a name (review O6); times as 8a, 9:30a & 11:15a (O8).
MORE = [("/risekids", "RISE Kids"), ("/youth", "RISE Youth"), ("/witness", "WITNESS series"), ("/series", "Series & resources"),
        ("/about", "About RISE"), ("/missions", "Local & Global Outreach"), ("/help", "Get help"), ("/contact", "Contact")]
TIMES = "Sundays at 8a, 9:30a &amp; 11:15a"
LIVE_URL = "https://risechurch.online.church/"  # Church Online, from the old homepage widget (backup pages/welcome)
# Streaming window (internal, never shown to visitors): Sundays 9:30a-1p Central = minutes 570-780 in the JS below.
LATEST_URL = "/past-message-series"
ADDRESS = "Pedrotti's Ranch, 13715 FM 1560 N, Helotes, TX 78023"
MAPS = "https://www.google.com/maps?q=Rise+Church+13715+FM+1560+N+Helotes+TX+78023"
# Series strip (redesign: apps/rise-site/components/SeriesAnnouncement.tsx, the slim link above the header). Driven by
# home/current-series.json, the same file as the homepage band: title, url, start, end, short_dates, theme.accent.
# Shown on every page except the series page itself; label "New series:" (2026-11-28); hidden after "end".
SERIES = json.loads((HERE.parent / "home" / "current-series.json").read_text(encoding="utf-8-sig"))

CSS = """
#header, .header-announcement-bar-wrapper { display: none !important; }
#rise-header, #rise-menu { --ink:#0e1114; --ink2:#151a1f; --mist:#e7e3ea; --crimson:#e00b40; --crimson-deep:#c20a37; --crimson-text:#f44a6f;
  font-family: Archivo, "Helvetica Neue", Arial, sans-serif; -webkit-font-smoothing: antialiased; box-sizing: border-box; }
#rise-header *, #rise-menu * { box-sizing: border-box; margin: 0; letter-spacing: normal; text-transform: none; }
#rise-header { position: fixed; top: 0; left: 0; right: 0; z-index: 9990; border-bottom: 1px solid rgba(255,255,255,.08); background: rgba(14,17,20,.85);
  -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); transition: background-color .3s, border-color .3s; }
#rise-header.is-home:not(.is-scrolled):not(.is-open) { border-bottom-color: transparent; background: transparent; -webkit-backdrop-filter: none; backdrop-filter: none; }
#rise-header-spacer { height: 4rem; background: #0e1114; }
#rise-strip { display: none; height: 2rem; align-items: center; justify-content: center; gap: .4rem; padding: 0 1rem; background: #0e1114;
  border-bottom: 1px solid rgba(255,255,255,.08); color: #efe9de; font-size: .875rem; line-height: 1; white-space: nowrap; overflow: hidden; }
#rise-strip b { color: var(--strip-accent, #f44a6f); font-weight: 700; }
#rise-strip:hover .rs-t, #rise-strip:focus-visible .rs-t { text-decoration: underline; text-underline-offset: 3px; }
#rise-strip .rs-d { color: rgba(231,227,234,.75); }
@media (max-width: 639px) { #rise-strip .rs-d { display: none; } }
html.rise-has-strip #rise-strip { display: flex; }
html.rise-has-strip #rise-header-spacer { height: 6rem; }
html.rise-has-strip #rise-home > section:first-child { padding-top: 6rem; }
#rise-header .rh-row { max-width: 80rem; margin: 0 auto; height: 4rem; padding: 0 1.25rem; display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
@media (min-width: 640px) { #rise-header .rh-row { padding: 0 2rem; } }
#rise-header a { text-decoration: none; }
#rise-header .rh-logo { display: flex; align-items: center; gap: .625rem; }
#rise-header .rh-logo img { width: 2.25rem; height: 2.25rem; display: block; }
#rise-header .rh-word { line-height: 1; }
#rise-header .rh-word b { display: block; font-size: 1.15rem; font-weight: 800; letter-spacing: .025em; color: var(--mist); white-space: nowrap; }
#rise-header .rh-word i { display: block; font-style: normal; font-size: .6rem; font-weight: 600; letter-spacing: .42em; color: var(--crimson-text); margin-top: .15rem; }
#rise-header nav { display: none; align-items: center; gap: .25rem; }
@media (min-width: 1024px) { #rise-header nav { display: flex; } }
#rise-header nav a { padding: .5rem .75rem; font-size: .95rem; font-weight: 600; color: rgba(231,227,234,.8); text-underline-offset: 10px; }
#rise-header nav a:hover { color: #fff; }
#rise-header nav a[aria-current=page] { color: #fff; text-decoration: underline; text-decoration-color: var(--crimson); text-decoration-thickness: 2px; }
#rise-header .rh-actions { display: flex; align-items: center; gap: .5rem; }
#rise-header .rh-cta { display: none; align-items: center; min-height: 2.5rem; padding: .5rem 1rem; border-radius: 999px; background: var(--crimson); color: #fff; font-size: .875rem; font-weight: 650; }
#rise-header .rh-cta:hover { background: var(--crimson-deep); }
@media (min-width: 640px) { #rise-header .rh-cta.show { display: inline-flex; } }
#rise-header .rh-menu-btn { display: flex; align-items: center; gap: .5rem; height: 2.75rem; padding: 0 1rem; border: 0; border-radius: 999px; background: rgba(255,255,255,.08); color: var(--mist); font: 600 .875rem Archivo, Arial, sans-serif; cursor: pointer; }
#rise-header .rh-menu-btn:hover { background: rgba(255,255,255,.15); }
#rise-header .rh-menu-btn svg { stroke: currentColor; }
#rise-menu { position: fixed; left: 0; right: 0; bottom: 0; z-index: 9989; overflow-y: auto; overscroll-behavior: contain; touch-action: pan-y; background: var(--ink); display: none; }
#rise-menu.is-open { display: block; }
#rise-menu .rm-grid { max-width: 80rem; margin: 0 auto; padding: 2rem 1.25rem; display: grid; gap: 2.5rem; }
@media (min-width: 640px) { #rise-menu .rm-grid { padding: 2rem; } }
@media (min-width: 768px) { #rise-menu .rm-grid { grid-template-columns: 1.3fr 1fr; } }
/* Open-menu links (review round 6): smaller and tighter, after a reference church's phone menu (bold caps about 32px at
   390, leading 1.0, items close together). Normal width (wdth 100): the fix is size and leading, not squeezing. Before
   round 3 these were 2.25rem / 3rem at wdth 125 with .75rem padding; round 3 had narrowed them to wdth 80. */
#rise-menu .rm-main a { display: block; padding: .5rem 0; border-bottom: 1px solid rgba(255,255,255,.08); color: var(--mist); text-decoration: none;
  font-weight: 800; font-variation-settings: "wdth" 100; text-transform: uppercase; font-size: 2rem; line-height: 1; letter-spacing: 0; }
@media (min-width: 640px) { #rise-menu .rm-main a { font-size: 2.625rem; } }
#rise-menu .rm-main a:hover { color: var(--crimson-text); }
#rise-menu .rm-more a { display: block; padding: .5rem 0; font-size: 1.125rem; font-weight: 600; color: rgba(231,227,234,.85); text-decoration: none; }
#rise-menu .rm-more a:hover { color: #fff; }
#rise-menu .rm-card { margin-top: 2rem; border-radius: 1rem; background: var(--ink2); padding: 1.25rem; font-size: .875rem; }
#rise-menu .rm-card b { color: #fff; } #rise-menu .rm-card p { color: rgba(231,227,234,.8); margin-top: .25rem; }
#rise-menu .rm-card a { display: inline-block; margin-top: .75rem; font-weight: 600; color: #fff; text-decoration: underline; text-decoration-color: var(--crimson); text-underline-offset: 4px; }
html.rise-menu-open, html.rise-menu-open body { overflow: hidden; }
/* Watch pill (round 4): "Watch latest" most of the week (from 640px up; the menu has Watch on phones). While a
   service streams it turns crimson, reads "Live now" (2026-11-29; Church Online schedule), links to Church Online and shows at every width. */
#rise-header .rh-live { display: none; align-items: center; gap: .5rem; min-height: 2.5rem; padding: .5rem .9rem; border-radius: 999px;
  background: rgba(255,255,255,.08); color: var(--mist); font-size: .875rem; font-weight: 650; white-space: nowrap; }
#rise-header .rh-live:hover { background: rgba(255,255,255,.15); color: #fff; }
#rise-header .rh-live i { width: .5rem; height: .5rem; border-radius: 999px; background: var(--crimson); }
@media (min-width: 640px) { #rise-header .rh-live { display: inline-flex; } }
#rise-header .rh-live.is-live { display: inline-flex; background: var(--crimson); color: #fff; }
#rise-header .rh-live.is-live i { background: #fff; animation: rh-pulse 1.4s ease-in-out infinite; }
@keyframes rh-pulse { 50% { opacity: .3; } }
@media (prefers-reduced-motion: reduce) { #rise-header .rh-live.is-live i { animation: none; } }
/* Phones while streaming: logo + Live now + Menu share one row; tighten so Menu never clips (390 and 360). */
@media (max-width: 420px) { #rise-header .rh-row { gap: .5rem; } #rise-header .rh-live.is-live { padding: .5rem .7rem; gap: .4rem; font-size: .8125rem; }
  #rise-header .rh-live.is-live ~ .rh-menu-btn { padding: 0 .8rem; } }
@media (max-width: 380px) { #rise-header:has(.rh-live.is-live) .rh-word { display: none; } }
#rise-events-title { margin: 0 0 2.5rem; font-family: Archivo, "Helvetica Neue", Arial, sans-serif; font-weight: 900; font-stretch: 125%;
  font-variation-settings: "wdth" 125; text-transform: uppercase; letter-spacing: normal; line-height: .95; color: #efe9de;
  font-size: clamp(2.5rem, 6vw, 4.5rem); }
"""


def markup() -> str:
    nav = "".join(f'<a href="{h}">{l}</a>' for h, l in NAV)
    main = "".join(f'<a href="{h}">{l}</a>' for h, l in NAV)
    more = "".join(f'<a href="{h}">{l}</a>' for h, l in MORE)
    burger = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 8h16M4 16h16" stroke-width="2" stroke-linecap="round"/></svg>'
    return (
        '<header id="rise-header">'
        f'<a id="rise-strip" href="{SERIES["url"]}" style="--strip-accent:{SERIES.get("theme", {}).get("accent", "#f44a6f")}">'
        f'<span class="rs-t"><b>New series:</b> {SERIES["title"]}</span>'
        f'<span class="rs-d">&middot; {SERIES.get("short_dates", "")}</span><span aria-hidden="true">&rarr;</span></a>'
        '<div class="rh-row">'
        f'<a class="rh-logo" href="/" aria-label="RISE Church home"><img src="{ICON}" alt="" width="36" height="36"><span class="rh-word"><b>RISE</b><i>CHURCH</i></span></a>'
        f'<nav aria-label="Main">{nav}</nav>'
        f'<div class="rh-actions"><a class="rh-live" id="rise-hdr-live" href="{LATEST_URL}"><i aria-hidden="true"></i><span>Watch latest</span></a>'
        '<a class="rh-cta" href="/planyourvisit">Plan your visit</a>'
        f'<button type="button" class="rh-menu-btn" aria-expanded="false" aria-controls="rise-menu"><span>Menu</span>{burger}</button></div>'
        '</div></header>'
        '<div id="rise-menu"><div class="rm-grid">'
        f'<nav class="rm-main" aria-label="Menu">{main}</nav>'
        f'<div><div class="rm-more">{more}</div><div class="rm-card"><b>{TIMES}</b><p>{ADDRESS}</p><a href="{MAPS}" target="_blank" rel="noopener">Get directions</a></div></div>'
        '</div></div>'
    )


JS = r"""
(function(){
  function init(){
    if (document.getElementById('rise-header')) return;
    var path = location.pathname.replace(/\/$/, '') || '/';
    // Homepage: no spacer, so the hero photo runs under the transparent header (home/build.py pads the hero by 4rem).
    document.body.insertAdjacentHTML('afterbegin', MARKUP + (path === '/' ? '' : '<div id="rise-header-spacer" aria-hidden="true"></div>'));
    var h = document.getElementById('rise-header'), m = document.getElementById('rise-menu'), b = h.querySelector('.rh-menu-btn');
    if (path === '/') h.classList.add('is-home');
    // Series strip: Central date vs start/end from home/current-series.json; never on the series page itself.
    (function(){ var st = document.getElementById('rise-strip'); if (!st) return;
      var today = new Intl.DateTimeFormat('en-CA',{timeZone:'America/Chicago'}).format(new Date()), S = STRIP;
      var page = (S.url || '').replace(/\/$/, '');
      if (!S.url || path === page || (S.end && today > S.end)) return;
      document.documentElement.classList.add('rise-has-strip'); })();
    // Native /events list has no page title; give it one (styled in CSS below).
    if (path === '/events') { var up = document.querySelector('.eventlist--upcoming');
      if (up && !document.getElementById('rise-events-title')) up.insertAdjacentHTML('beforebegin', '<h1 id="rise-events-title">Upcoming events</h1>'); }
    h.querySelectorAll('nav a').forEach(function(a){ var p = a.getAttribute('href'); if (path === p || path.indexOf(p + '/') === 0) a.setAttribute('aria-current', 'page'); });
    if (path !== '/' && path !== '/planyourvisit') h.querySelector('.rh-cta').classList.add('show');
    var openIcon = b.innerHTML, closeIcon = '<span>Close</span><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke-width="2" stroke-linecap="round"/></svg>';
    // 2026-11-29: on his phone, moving around in the open menu landed him on Making Change. iOS Safari ignores
    // overflow:hidden on the body, so the page behind the menu kept scrolling and its links (Making Change is the first
    // card on /series and the Watch page) took the tap. Pin the page while the menu is open; put it back on close.
    var lockY = 0, bs = document.body.style;
    function lock(on){ if (on) { lockY = window.scrollY; bs.position = 'fixed'; bs.top = -lockY + 'px'; bs.left = '0'; bs.right = '0'; bs.width = '100%'; }
      else if (bs.position === 'fixed') { bs.position = ''; bs.top = ''; bs.left = ''; bs.right = ''; bs.width = ''; window.scrollTo(0, lockY); } }
    function set(open){ var was = m.classList.contains('is-open'); if (open && !was) m.style.top = h.getBoundingClientRect().bottom + 'px';
      m.classList.toggle('is-open', open); h.classList.toggle('is-open', open); document.documentElement.classList.toggle('rise-menu-open', open);
      b.setAttribute('aria-expanded', open ? 'true' : 'false'); b.innerHTML = open ? closeIcon : openIcon; if (open !== was) lock(open); }
    b.addEventListener('click', function(){ set(!m.classList.contains('is-open')); });
    m.addEventListener('click', function(e){ if (e.target.closest('a')) set(false); });
    document.addEventListener('keydown', function(e){ if (e.key === 'Escape') set(false); });
    var onScroll = function(){ h.classList.toggle('is-scrolled', window.scrollY > 8); }; onScroll(); window.addEventListener('scroll', onScroll, { passive: true });
    // Watch pill: Streaming now during the service window (the old homepage widget's, see build_header.py), else the latest message.
    var lv = document.getElementById('rise-hdr-live');
    function live(){ var p = {}; new Intl.DateTimeFormat('en-US',{timeZone:'America/Chicago',weekday:'short',hour:'numeric',minute:'numeric',hourCycle:'h23'}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value;});
      var m = Number(p.hour)*60 + Number(p.minute), t = Date.now(), on = co ? (t >= co.a && t < co.b) : (p.weekday === 'Sun' && m >= 570 && m < 780);
      lv.classList.toggle('is-live', on); lv.href = on ? LIVE_URL : LATEST_URL; lv.querySelector('span').textContent = on ? 'Live now' : 'Watch latest';
      if (on) { lv.target = '_blank'; lv.rel = 'noopener'; } else lv.removeAttribute('target');
      if (co && t >= co.b) pull(); }
    // Live window from Church Online's own schedule (2026-11-29), cached 5 min per tab; the Sunday 9:30a-1p window above is the fallback.
    var co = null, busy = false;
    function pull(){ if (busy) return; busy = true;
      try { var c = JSON.parse(sessionStorage.getItem('rise-co') || 'null'); if (c && Date.now() - c.at < 300000 && !(Date.now() >= c.b)) { co = c; busy = false; return; } } catch (e) {}
      try { fetch(LIVE_URL.replace(/\/?$/, '/graphql'), {method: 'POST', headers: {'content-type': 'application/json'},
          body: JSON.stringify({query: '{ currentService(onEmpty: LOAD_NEXT) { startTime endTime } }'})})
        .then(function(r){ return r.json(); }).then(function(j){ var s = j && j.data && j.data.currentService;
          if (s && s.startTime && s.endTime) { co = {a: Date.parse(s.startTime), b: Date.parse(s.endTime), at: Date.now()};
            try { sessionStorage.setItem('rise-co', JSON.stringify(co)); } catch (e) {} live(); } })
        .catch(function(){}).then(function(){ busy = false; }); } catch (e) { busy = false; } }
    pull(); live(); setInterval(live, 60000);
    // Native event times in house style (round 3, O8): "8:00 AM" -> "8a", "6:30 PM" -> "6:30p".
    function times(){ document.querySelectorAll('time[class*="event-time"]').forEach(function(t){
      var x = t.textContent.trim(), m = x.match(/^(\d{1,2})(?::(\d\d))?\s*([AaPp])\.?[Mm]\.?$/);
      if (m) t.textContent = m[1] + (m[2] && m[2] !== '00' ? ':' + m[2] : '') + m[3].toLowerCase(); }); }
    if (document.querySelector('time[class*="event-time"]')) { times(); [400, 1200, 3000].forEach(function(ms){ setTimeout(times, ms); }); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
"""


# ---------------------------------------------------------------- native pages: site footer + closing (page system phase 3)
# Native Squarespace pages (events, forward, new, event details and every other native page) showed the old native
# footer (lint L4) and no closing (L3). The header script now hides #footer-sections there and inserts the site
# footer with a topic-matched closing, rendered by the same components.closing() the spec pages use.
# Pages that render their own (#rise-page, #rise-home, Making Change's microsite, /contact-form) are left alone.
SUNDAY_LINE = "Sundays at 8a, 9:30a & 11:15a at Pedrotti's Ranch, Helotes. We can't wait to see you!"
VISIT_BTNS = [{"primary": "Plan your visit", "href": "/planyourvisit"}, {"ghost": "Get directions", "href": "maps"}]
NATIVE_CLOSINGS = {  # path -> (topic, closing); "*" is every other native page (a Sunday page)
    "/events": ("events", {"title": "See you there", "line": SUNDAY_LINE, "buttons": VISIT_BTNS, "photo": "rise-serve-day-rally.jpg",
                           "visit_label": "Sundays"}),
    "/forward": ("forward", {"title": "Thank you for giving",
                             "line": "Our mission and vision is directly funded by the generosity of people like you. We can't wait to see you!",
                             "buttons": [{"primary": "Give to FORWARD", "href": "https://pushpay.com/c/eeb5dc50f63743498ce7352361caac47/N32MT7AXP0FKn6KndVoZ9A"},
                                         {"ghost": "More ways to give", "href": "/give"}],
                             "photo": "rise-room-rise-stage.jpg", "visit_label": "Sundays"}),
    "/new": ("new", {"title": "New to RISE?", "line": SUNDAY_LINE, "buttons": VISIT_BTNS, "photo": "rise-new-here-desk.jpg",  # /new itself shows the dinner photo (L2)
                    
                     "visit_label": "Sundays"}),
    "*": ("sunday", {"title": "See you Sunday", "line": SUNDAY_LINE, "buttons": VISIT_BTNS, "photo": "rise-lobby-hug.jpg"}),
}
NATIVE_SKIP = ["/making-change", "/contact-form"]

NATIVE_FOOTER_CSS = """
/* Site footer on native pages (build_header.py NATIVE_CLOSINGS). The footer rules come from home.FOOTER_CSS and the
   page-system closing rules from pages/components.py; this adds what the sage stylesheet gives code pages. */
:where(#rise-native-footer) :is(p,a,span,li,ul,nav) { letter-spacing: normal; text-transform: none; margin: 0; }
#rise-native-footer { background: #0e1114; position: relative; z-index: 1; }
#rise-native-footer *, #rise-native-footer *::before, #rise-native-footer *::after { box-sizing: border-box; }
#rise-native-footer .display { font-family: Archivo, "Helvetica Neue", Arial, sans-serif; font-weight: 900; font-variation-settings: "wdth" 125;
  text-transform: uppercase; letter-spacing: -.01em; }
#rise-native-footer .ps-btns { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px; }
#rise-native-footer .btn { display: inline-flex; align-items: center; gap: 8px; min-height: 44px; padding: 0 20px; border-radius: 999px;
  font: 650 15px/1.2 Archivo, "Helvetica Neue", Arial, sans-serif; text-decoration: none; transition: background-color .2s; }
#rise-native-footer .btn-primary { background: #e00b40; color: #fff; } #rise-native-footer .btn-primary:hover { background: #c20a37; }
#rise-native-footer .btn-ghost { background: rgba(255,255,255,.08); color: #e7e3ea; } #rise-native-footer .btn-ghost:hover { background: rgba(255,255,255,.15); }
#rise-native-footer .sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }
#rise-native-footer .rf-photo img { display: block; }
"""


def native_footers() -> tuple:
    """(path -> footer HTML, CSS). Built once here; the header script picks one by path."""
    import importlib.util as iu
    import re
    import sys
    sys.path.insert(0, str(HERE.parent / "pages"))
    import build_page  # loads home/build.py as build_page.home
    import components as C
    tags = {k.lower(): v for k, v in json.loads((HERE.parent / "assets" / "tags.json").read_text(encoding="utf-8"))["assets"].items()}
    home = build_page.home
    out = {}
    for path, (topic, d) in NATIVE_CLOSINGS.items():
        ctx = C.Ctx({}, "rise", lambda n: URLS[n], tags, lambda n, t: (t["w"], t["h"]), {})
        html = C.closing(ctx, d, topic, home.social_row())
        out[path] = home.house(build_page.clean(html, "native-footer"))
    rules = re.findall(r"^(?:@media[^\n]*\.rise-footer\.ps-footer[^\n]*|\.rise-footer\.ps-footer[^\n]*)$", C.COMPONENT_CSS, flags=re.M)
    css = home.FOOTER_CSS + "\n".join(rules) + NATIVE_FOOTER_CSS
    return out, css


NATIVE_JS = r"""
(function(){
  function foot(){
    var path = location.pathname.replace(/\/$/, '') || '/';
    if (document.getElementById('rise-page') || document.getElementById('rise-home') || document.getElementById('rise-native-footer')) return;
    if (NATIVE_SKIP.indexOf(path) >= 0 || document.querySelector('.rise-footer')) return;
    var fs = document.getElementById('footer-sections'); if (!fs) return;
    var key = path.indexOf('/events') === 0 ? '/events' : (FOOTERS[path] ? path : '*');
    fs.insertAdjacentHTML('beforebegin', '<div id="rise-native-footer">' + FOOTERS[key] + '</div>');
    fs.style.setProperty('display', 'none', 'important');
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', foot); else foot();
})();
"""


def px(css: str) -> str:
    """rem -> px, so the header is identical on pages where Squarespace changes the root font size."""
    import re
    return re.sub(r"(\d*\.?\d+)rem", lambda m: f"{float(m.group(1)) * 16:g}px", css)


def main():
    js = JS.replace("STRIP", json.dumps({k: SERIES.get(k, "") for k in ("url", "start", "end")})).replace("MARKUP", json.dumps(markup())).replace("LIVE_URL", json.dumps(LIVE_URL)).replace("LATEST_URL", json.dumps(LATEST_URL))
    footers, fcss = native_footers()
    njs = NATIVE_JS.replace("FOOTERS", json.dumps(footers)).replace("NATIVE_SKIP", json.dumps(NATIVE_SKIP))
    if "—" in njs or "</script" in njs.replace("<\\/script", ""):
        raise SystemExit("FAIL: native footer markup has an em dash or a closing script tag")
    out = (
        "<!-- rise-site-header: built by site/build_header.py -->"
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap" rel="stylesheet">'
        f"<style>{px(CSS)}{contact_form.MODAL_CSS}{px(fcss)}</style><script>{js}{njs}{contact_form.modal_js()}</script>"
    )
    (HERE / "site-header.html").write_text(out, encoding="utf-8", newline="\n")
    print(f"site-header.html {len(out):,} bytes")


if __name__ == "__main__":
    main()
