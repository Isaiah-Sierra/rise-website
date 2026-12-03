"""Write a CDP command that puts pages/<slug>/inject.html into that page's Page Header Code Injection.

Usage: python upload_page.py <slug> "<Page title>" <out.js> <targetId>
Run by a CDP publisher session (not included in this repo yet). The tab must be on /config/pages.
Safety: several titles appear twice in the Pages panel (a nav link item and the page). The command opens each
"Page settings <title>" button in turn and only proceeds on the one whose URL slug field equals <slug>.
It overwrites only an injection that is empty or already contains rise-page / rise-home / rise-contact-form.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
slug, title, out, target = sys.argv[1:5]
inj = (HERE / slug / "inject.html").read_text(encoding="utf-8")
if "{{rise-asset:" in inj:
    raise SystemExit(f"FAIL: {slug}/inject.html still has pending image tokens; run build_page.py --strict first")
js = r'''// target=%s
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const SLUG = %s, TITLE = %s, INJ = %s;
  const close = async () => { document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', keyCode: 27, bubbles: true}));
    const c = [...document.querySelectorAll('button')].find(b => /^(cancel|close)$/i.test((b.innerText || b.getAttribute('aria-label') || '').trim())); if (c) c.click(); await sleep(1500); };
  const btns = [...document.querySelectorAll('button')].filter(b => b.getAttribute('aria-label') === 'Page settings ' + TITLE);
  if (!btns.length) return 'no settings button for ' + TITLE;
  const seen = [];
  for (const b of btns) {
    b.click(); await sleep(3000);
    const vals = [...document.querySelectorAll('input')].map(i => i.value).filter(Boolean);
    seen.push(vals.slice(0, 6).join('|'));
    if (!vals.some(v => v.replace(/^\//, '') === SLUG)) { await close(); continue; }
    const tab = [...document.querySelectorAll('[role=tab], button, a')].find(x => /^Advanced$/i.test((x.innerText || '').trim()));
    if (!tab) { seen.push('(link item, no Advanced tab)'); await close(); continue; }
    tab.click(); await sleep(2500);
    const cm = [...document.querySelectorAll('.CodeMirror')].map(c => c.CodeMirror).find(Boolean);
    if (!cm) return 'no CodeMirror';
    const cur = cm.getValue();
    if (cur.trim() && !cur.includes('rise-page') && !cur.includes('rise-home') && !cur.includes('rise-contact-form')) return 'ABORT: unknown existing injection (' + cur.length + ' chars): ' + cur.slice(0, 200);
    cm.setValue(INJ); await sleep(1000);
    const save = [...document.querySelectorAll('button')].find(x => /^save$/i.test(x.innerText.trim()));
    if (!save) return 'no Save';
    save.click(); await sleep(4500);
    return 'saved ' + SLUG + ': before ' + cur.length + ' after ' + cm.getValue().length + ' expected ' + INJ.length;
  }
  return 'slug ' + SLUG + ' not matched; inputs seen: ' + JSON.stringify(seen);
})()''' % (target, json.dumps(slug), json.dumps(title), json.dumps(inj))
Path(out).write_text(js, encoding="utf-8")
print(f"wrote {out} ({len(inj):,} byte injection for /{slug})")
