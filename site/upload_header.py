"""Write a CDP command that appends/replaces the RISE-HEADER block in site-wide Code Injection > Header."""
import json, sys
add = open(sys.argv[1], encoding="utf-8").read()
js = r'''// target=4D888F95407BEB16710EDEEB5E0A780A
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const cm = [...document.querySelectorAll('.CodeMirror')].map(c => c.CodeMirror).filter(Boolean)[0];
  const cur = cm.getValue();
  if (!cur.includes('js.churchcenter.com')) return 'ABORT: header box not recognised';
  const START = '<!-- RISE-HEADER START -->', END = '<!-- RISE-HEADER END -->';
  const block = START + ADD + END;
  const a = cur.indexOf(START), b = cur.indexOf(END);
  const next = (a >= 0 && b > a) ? cur.slice(0, a) + block + cur.slice(b + END.length) : cur + '\n' + block;
  cm.setValue(next); await sleep(1000);
  const save = [...document.querySelectorAll('button')].find(x => /^save$/i.test(x.innerText.trim()));
  if (!save) return 'no Save';
  save.click(); await sleep(4000);
  return 'saved; before ' + cur.length + ' after ' + cm.getValue().length + ' kept churchcenter=' + cm.getValue().includes('js.churchcenter.com');
})()'''.replace("ADD", json.dumps(add))
open(sys.argv[2], "w", encoding="utf-8").write(js)
