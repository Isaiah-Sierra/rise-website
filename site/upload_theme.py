"""Write a CDP command that puts native-theme.css into site-wide Code Injection > Header as its own block.

Usage: python upload_theme.py <out.js> <targetId>
The block is <!-- RISE-THEME START --><style>...</style><!-- RISE-THEME END -->, placed right AFTER the
RISE-HEADER block (that block loads Archivo). An existing RISE-THEME block is replaced; nothing else changes.
"""
import json, sys
from pathlib import Path
css = (Path(__file__).resolve().parent / "native-theme.css").read_text(encoding="utf-8")
if "</style" in css.lower():
    raise SystemExit("FAIL: native-theme.css contains a closing style tag")
block = "<!-- RISE-THEME START --><style>" + css + "</style><!-- RISE-THEME END -->"
js = r'''// target=%s
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const cm = [...document.querySelectorAll('.CodeMirror')].map(c => c.CodeMirror).filter(Boolean)[0];
  const cur = cm.getValue();
  if (!cur.includes('js.churchcenter.com')) return 'ABORT: header box not recognised';
  const HE = '<!-- RISE-HEADER END -->', TS = '<!-- RISE-THEME START -->', TE = '<!-- RISE-THEME END -->', BLOCK = %s;
  let base = cur; const a = base.indexOf(TS), b = base.indexOf(TE);
  if (a >= 0 && b > a) base = base.slice(0, a) + base.slice(b + TE.length);
  const h = base.indexOf(HE); if (h < 0) return 'ABORT: no RISE-HEADER block';
  const next = base.slice(0, h + HE.length) + '\n' + BLOCK + base.slice(h + HE.length);
  cm.setValue(next); await sleep(1000);
  const save = [...document.querySelectorAll('button')].find(x => /^save$/i.test(x.innerText.trim()));
  if (!save) return 'no Save';
  save.click(); await sleep(4500);
  const v = cm.getValue();
  return 'saved; before ' + cur.length + ' after ' + v.length + ' churchcenter=' + v.includes('js.churchcenter.com') + ' header=' + v.includes(HE) + ' themeAfterHeader=' + (v.indexOf(TS) > v.indexOf(HE));
})()''' % (sys.argv[2], json.dumps(block))
Path(sys.argv[1]).write_text(js, encoding="utf-8")
print(f"wrote {sys.argv[1]} (theme block {len(block):,} chars)")
