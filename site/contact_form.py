"""Contact pop-up form (round 5, 2026-11-25). Replaces mailto links, which open Outlook on phones.

Mechanism (no backend, no paid service):
  * /contact-form is a Not Linked, enabled Squarespace page holding three native Form blocks, one per inbox the old
    mailto links used. Each form's Email Notification goes to that inbox; every submission is also stored in
    Squarespace (Website > Contact Form > the form block > Manage Submissions).
  * The site header script (build_header.py, RISE-HEADER block) intercepts clicks on mailto links to those inboxes and
    opens /contact-form?to=<inbox>&reason=<Reason> in a site-styled modal (iframe). Without JavaScript the mailto
    link still works.
  * This page's own header injection (pages/contact-form/inject.html) shows only the form for ?to=, pre-selects the
    reason from ?reason=, restyles the page as a white card when it is inside the modal, and sends Escape to the parent.

Run: python -I site/contact_form.py   -> writes pages/contact-form/inject.html
build_header.py imports MODAL_CSS / MODAL_JS / config from here.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
FORM_PATH = "/contact-form"

# The reason picker, in the order the form's dropdown shows it (2026-11-25).
REASONS = ["Prayer request", "Baptism", "New Family Dinner", "RISE Kids", "RISE Youth", "Groups", "Giving", "Serving",
           "Plan a visit", "General question"]

# Inbox the old mailto used -> the form block that notifies that inbox (block ids from the live /contact-form page).
INBOXES = {
    "hello@risechurchtx.com": {"to": "hello", "block": "block-9d02aaa32187aa8a3ff2", "form": "Website Contact (hello)"},
    "youth@risechurchtx.com": {"to": "youth", "block": "block-40fc1197da210c1f7cd1", "form": "Website Contact (youth)"},
    "steps@risechurchtx.com": {"to": "steps", "block": "block-623dc79dd419e846f5ad", "form": "Website Contact (steps)"},
}

# mailto subject -> reason (subjects the live links carry, from the 2026-11-25 crawl).
SUBJECT_REASON = {"water baptism": "Baptism", "new family dinner": "New Family Dinner", "rise youth": "RISE Youth",
                  "webpage contact": "RISE Youth", "forward campaign": "Giving",
                  "questions about first-time visit": "Plan a visit"}
# Fallbacks: an inbox's own reason, then the page the link sits on. Footer links are always "General question".
INBOX_REASON = {"youth": "RISE Youth"}
PATH_REASON = {"/waterbaptism": "Baptism", "/new": "New Family Dinner", "/youth": "RISE Youth", "/risekids": "RISE Kids",
               "/groups": "Groups", "/give": "Giving", "/forward": "Giving", "/planyourvisit": "Plan a visit"}
DEFAULT_REASON = "General question"

for r in list(SUBJECT_REASON.values()) + list(INBOX_REASON.values()) + list(PATH_REASON.values()) + [DEFAULT_REASON]:
    assert r in REASONS, r

# ---------------------------------------------------------------- the modal (site-wide, inside RISE-HEADER)
# Same look as the Church Center modal the "Lead a group" form opens in: a dark scrim (rgba(0,0,0,.6)) over the page,
# a white card with a bold title and a close X, the form on white. Phones get a full-height sheet.
MODAL_CSS = """
#rise-cf { position: fixed; inset: 0; z-index: 2147483000; display: none; align-items: flex-start; justify-content: center;
  padding: 48px 16px; background: rgba(0,0,0,.6); overflow-y: auto; overscroll-behavior: contain; box-sizing: border-box; }
#rise-cf.is-open { display: flex; }
#rise-cf * { box-sizing: border-box; }
#rise-cf .cf-card { position: relative; width: 100%; max-width: 560px; background: #fff; color: #212529; border-radius: 8px;
  box-shadow: 0 12px 40px rgba(0,0,0,.35); display: flex; flex-direction: column; overflow: hidden;
  font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }
#rise-cf .cf-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; padding: 24px 24px 4px; }
#rise-cf .cf-title { margin: 0; font-size: 26px; line-height: 1.15; font-weight: 750; letter-spacing: -.01em; color: #212529; text-transform: none; }
#rise-cf .cf-sub { margin: 6px 0 0; font-size: 15px; line-height: 1.45; color: #495057; }
#rise-cf .cf-x { flex: none; width: 44px; height: 44px; margin: -8px -10px 0 0; border: 0; border-radius: 999px; background: transparent;
  color: #212529; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; }
#rise-cf .cf-x:hover { background: #f1f3f5; }
#rise-cf .cf-x:focus-visible { outline: 2px solid #12adab; outline-offset: 2px; }
#rise-cf iframe { display: block; width: 100%; height: 640px; border: 0; background: #fff; }
#rise-cf .cf-trap { position: absolute; width: 1px; height: 1px; overflow: hidden; }
html.rise-cf-open, html.rise-cf-open body { overflow: hidden; }
@media (max-width: 600px) { #rise-cf { padding: 0; align-items: stretch; }
  #rise-cf .cf-card { max-width: none; min-height: 100%; border-radius: 0; }
  #rise-cf .cf-head { padding: 18px 16px 4px; } #rise-cf .cf-title { font-size: 22px; }
  #rise-cf iframe { flex: 1 1 auto; height: auto; min-height: 520px; } }
"""

MODAL_JS = r"""
  // Contact pop-up (round 5; site/contact_form.py). mailto links to the church inboxes open /contact-form in a modal.
  (function(){
    var CF = __CF__;
    var root = null, frame = null, opener = null;
    function reasonFor(a, inbox, subject){
      if (a.getAttribute('data-rise-reason')) return a.getAttribute('data-rise-reason');
      if (a.closest('.rise-footer, #footer-sections')) return CF.def;
      var s = (subject || '').toLowerCase().trim(); if (CF.subject[s]) return CF.subject[s];
      if (CF.inboxReason[inbox]) return CF.inboxReason[inbox];
      var p = location.pathname.replace(/\/$/, '') || '/'; return CF.path[p] || CF.def;
    }
    function build(){
      document.body.insertAdjacentHTML('beforeend', '<div id="rise-cf" role="dialog" aria-modal="true" aria-labelledby="rise-cf-title" aria-describedby="rise-cf-sub">'
        + '<span class="cf-trap" tabindex="0" data-trap="start"></span><div class="cf-card">'
        + '<div class="cf-head"><div><h2 class="cf-title" id="rise-cf-title">Send us a message</h2><p class="cf-sub" id="rise-cf-sub">The RISE Church team will see it.</p></div>'
        + '<button type="button" class="cf-x" aria-label="Close"><svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div>'
        + '<iframe title="Contact form" src="about:blank"></iframe></div><span class="cf-trap" tabindex="0" data-trap="end"></span></div>');
      root = document.getElementById('rise-cf'); frame = root.querySelector('iframe');
      var x = root.querySelector('.cf-x');
      x.addEventListener('click', close);
      root.addEventListener('mousedown', function(e){ if (e.target === root) close(); });
      // Focus trap: the two sentinels send focus back to the close button / into the form.
      root.querySelector('[data-trap="start"]').addEventListener('focus', function(){ try { frame.contentWindow.focus(); } catch (e) { x.focus(); } });
      root.querySelector('[data-trap="end"]').addEventListener('focus', function(){ x.focus(); });
    }
    function open(inbox, reason){
      if (!root) build();
      opener = document.activeElement;
      frame.src = CF.path0 + '?to=' + encodeURIComponent(CF.to[inbox]) + '&reason=' + encodeURIComponent(reason);
      root.classList.add('is-open'); document.documentElement.classList.add('rise-cf-open');
      root.querySelector('.cf-x').focus();
    }
    function close(){
      if (!root || !root.classList.contains('is-open')) return;
      root.classList.remove('is-open'); document.documentElement.classList.remove('rise-cf-open');
      frame.src = 'about:blank';
      if (opener && opener.focus) opener.focus();
    }
    document.addEventListener('keydown', function(e){ if (e.key === 'Escape') close(); });
    window.addEventListener('message', function(e){ if (e.origin === location.origin && e.data === 'rise-cf-close') close(); });
    document.addEventListener('click', function(e){
      if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      var a = e.target.closest && e.target.closest('a[href^="mailto:" i]'); if (!a) return;
      var raw = a.getAttribute('href').slice(7), q = raw.indexOf('?');
      var inbox = decodeURIComponent(q < 0 ? raw : raw.slice(0, q)).trim().toLowerCase();
      if (!CF.to[inbox]) return;
      var subject = ''; if (q >= 0) { var m = raw.slice(q + 1).match(/(?:^|&(?:amp;)?)subject=([^&]*)/i); if (m) subject = decodeURIComponent(m[1].replace(/\+/g, ' ')); }
      e.preventDefault(); open(inbox, reasonFor(a, inbox, subject));
    }, true);
  })();
"""


def modal_config() -> str:
    return json.dumps({
        "path0": FORM_PATH,
        "to": {k: v["to"] for k, v in INBOXES.items()},
        "subject": SUBJECT_REASON,
        "inboxReason": {e: INBOX_REASON[v["to"]] for e, v in INBOXES.items() if v["to"] in INBOX_REASON},
        "path": PATH_REASON,
        "def": DEFAULT_REASON,
    })


def modal_js() -> str:
    return MODAL_JS.replace("__CF__", modal_config())


# ---------------------------------------------------------------- /contact-form page header injection
PAGE_CSS = """
/* rise-contact-form: page header injection for /contact-form (site/contact_form.py). */
html.rise-embed, html.rise-embed body { background: #fff !important; color-scheme: light; }
html.rise-embed body::after { display: none !important; }
html.rise-embed #rise-header, html.rise-embed #rise-header-spacer, html.rise-embed #rise-menu,
html.rise-embed #footer-sections, html.rise-embed header#header { display: none !important; }
html.rise-embed #siteWrapper, html.rise-embed #page, html.rise-embed #sections, html.rise-embed .page-section,
html.rise-embed .section-background { background: #fff !important; }
html.rise-embed .page-section { min-height: 0 !important; padding: 0 !important; }
html.rise-embed .page-section > .content-wrapper { padding: 8px 24px 24px !important; max-width: none !important; }
html.rise-embed .fluid-engine { display: block !important; }
html.rise-embed .fluid-engine > .fe-block { width: 100% !important; margin: 0 !important; }
.fluid-engine > .fe-block.rise-cf-off { display: none !important; }
@media (max-width: 600px) { html.rise-embed .page-section > .content-wrapper { padding: 4px 16px 20px !important; } }
html.rise-embed #siteWrapper .sqs-block-form { color: #212529 !important; font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }
html.rise-embed #siteWrapper .sqs-block-form :is(legend, label, .title, p, span) { color: #212529 !important; }
html.rise-embed #siteWrapper .sqs-block-form :is(legend, .title) { font-weight: 650 !important; font-size: 16px !important; }
html.rise-embed #siteWrapper .sqs-block-form :is(.description, .caption, .caption-text, .required) { color: #6c757d !important; }
html.rise-embed #siteWrapper .sqs-block-form input:not([type="checkbox"]):not([type="radio"]):not([type="submit"]),
html.rise-embed #siteWrapper .sqs-block-form textarea,
html.rise-embed #siteWrapper .sqs-block-form select {
  background: #fff !important; color: #212529 !important; border: 1px solid #ced4da !important; border-radius: 6px !important;
  font-size: 16px !important; min-height: 46px; padding: 10px 12px !important; }
html.rise-embed #siteWrapper .sqs-block-form textarea { min-height: 120px; }
html.rise-embed #siteWrapper .sqs-block-form :is(input, textarea, select):focus { border-color: #12adab !important; outline: 2px solid #12adab !important; outline-offset: 1px; }
html.rise-embed #siteWrapper .sqs-block-form .form-input-effects-border { border-color: #ced4da !important; }
html.rise-embed #siteWrapper .sqs-block-form [role="alert"], html.rise-embed #siteWrapper .sqs-block-form .field-error { color: #c20a37 !important; }
html.rise-embed #siteWrapper .sqs-block-form .form-submit-button { background: #e00b40 !important; color: #fff !important; }
html.rise-embed #siteWrapper .sqs-block-form .form-submit-button * { color: #fff !important; }
html.rise-embed #siteWrapper .sqs-block-form .form-submit-button:hover { background: #c20a37 !important; }
html.rise-embed #siteWrapper .sqs-block-form .form-submission-text,
html.rise-embed #siteWrapper .sqs-block-form .form-submission-text * { color: #212529 !important; font-size: 18px; line-height: 1.5; }
"""

PAGE_JS = r"""
(function(){
  var CFG = __CFG__;
  var embed = window.self !== window.top || /[?&]embed=1/.test(location.search);
  if (embed) document.documentElement.classList.add('rise-embed');
  var q = new URLSearchParams(location.search);
  var to = CFG.blocks[q.get('to')] ? q.get('to') : 'hello', reason = q.get('reason') || '';
  function setSelect(sel, value){
    var opt = [].find.call(sel.options, function(o){ return o.value === value || o.text === value; }); if (!opt) return false;
    var setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set; setter.call(sel, opt.value);
    sel.dispatchEvent(new Event('input', {bubbles: true})); sel.dispatchEvent(new Event('change', {bubbles: true})); return true;
  }
  function apply(){
    var keep = document.getElementById(CFG.blocks[to]); if (!keep) return false;
    Object.keys(CFG.blocks).forEach(function(k){ var b = document.getElementById(CFG.blocks[k]); if (!b) return;
      var fe = b.closest('.fe-block') || b; fe.classList.toggle('rise-cf-off', k !== to); });
    var sel = keep.querySelector('select'); if (!sel) return false;
    if (reason && sel.value !== reason) setSelect(sel, reason);
    return true;
  }
  function go(){ var n = 0, t = setInterval(function(){ if (apply() || ++n > 80) clearInterval(t); }, 100); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
  if (embed) document.addEventListener('keydown', function(e){ if (e.key === 'Escape') try { parent.postMessage('rise-cf-close', location.origin); } catch (x) {} });
})();
"""


def page_injection() -> str:
    cfg = json.dumps({"blocks": {v["to"]: v["block"] for v in INBOXES.values()}})
    return ("<!-- rise-contact-form: built by site/contact_form.py -->"
            "<script>" + PAGE_JS.replace("__CFG__", cfg) + "</script><style>" + PAGE_CSS + "</style>")


def main():
    out = SQ / "pages" / "contact-form" / "inject.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page_injection(), encoding="utf-8", newline="\n")
    print(f"{out.relative_to(SQ)} {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
