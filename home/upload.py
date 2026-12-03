"""Write a CDP command that replaces the Welcome page's header injection with inject.html (run by cdp-session.mjs)."""
import json, sys
inj = open(sys.argv[1], encoding="utf-8").read()
out = sys.argv[2]
target = sys.argv[3] if len(sys.argv) > 3 else "DEAF9D824C54CCB7EE5BCA360F98D209"
js = '''// target=%s
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let cm = [...document.querySelectorAll('.CodeMirror')].map(c => c.CodeMirror).find(Boolean);
  if (!cm) {
    if (!/\/config\/pages/.test(location.href)) { location.href = 'https://risechurchtx.squarespace.com/config/pages'; await sleep(10000); }
    const b = document.querySelector('button[aria-label="Page settings Welcome"]'); if (!b) return 'no settings button';
    b.click(); await sleep(3000);
    const tab = [...document.querySelectorAll('[role=tab], button, a')].find(x => /^Advanced$/i.test((x.innerText || '').trim())); if (tab) { tab.click(); await sleep(2500); }
    cm = [...document.querySelectorAll('.CodeMirror')].map(c => c.CodeMirror).find(Boolean);
  }
  if (!cm) return 'no CodeMirror';
  const cur = cm.getValue();
  if (cur.trim() && !cur.includes('rise-home')) return 'ABORT: unknown existing injection';
  cm.setValue(%s);
  await sleep(1000);
  const save = [...document.querySelectorAll('button')].find(b => /^save$/i.test(b.innerText.trim()));
  if (!save) return 'no Save';
  save.click(); await sleep(4000);
  return 'saved ' + cm.getValue().length;
})()''' % (target, json.dumps(inj))
open(out, "w", encoding="utf-8").write(js)
