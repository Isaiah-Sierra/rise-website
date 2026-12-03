"""Render source.html to the three Christmas 2026 graphics with a hidden headless Chrome (own temp profile, killed after).

Usage: python -I render.py
Writes christmas-2026-key-1920x1080.jpg, christmas-2026-square-1080x1080.jpg, christmas-2026-story-1080x1920.jpg here.
Chrome draws the page at its exact pixel size (CDP device emulation, deviceScaleFactor 1); PNG shots are converted to
JPEG q90 so each file stays well under 2 MB.
"""
import functools
import http.server
import json
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
SQ = HERE.parents[2]          # repo root
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
SIZES = {"key": (1920, 1080), "square": (1080, 1080), "story": (1080, 1920)}
NO_WINDOW = 0x08000000

JS = r"""
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";
const [jobsFile, profile, chromePath] = process.argv.slice(2);
const jobs = JSON.parse(readFileSync(jobsFile, "utf8"));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chrome = spawn(chromePath, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--hide-scrollbars",
  "--no-first-run", "--mute-audio", "--disable-extensions", "about:blank"], { stdio: "ignore", windowsHide: true });
try {
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 100 && !existsSync(portFile); i++) await sleep(100);
  const port = readFileSync(portFile, "utf8").split("\n")[0].trim();
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  let id = 0; const pending = new Map();
  ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
  const send = (method, params = {}) => new Promise((resolve) => { const i = ++id; pending.set(i, resolve); ws.send(JSON.stringify({ id: i, method, params })); });
  for (const j of jobs) {
    await send("Emulation.setDeviceMetricsOverride", { width: j.w, height: j.h, deviceScaleFactor: 1, mobile: false });
    await send("Page.navigate", { url: j.url });
    await sleep(1500);
    await send("Runtime.evaluate", { expression: "(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r})));return 1})()", awaitPromise: true });
    await sleep(800);
    const fonts = (await send("Runtime.evaluate", { expression: "[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family).filter((v,i,a)=>a.indexOf(v)===i).join(',')", returnByValue: true })).result?.result?.value;
    const shot = await send("Page.captureScreenshot", { format: "png", clip: { x: 0, y: 0, width: j.w, height: j.h, scale: 1 } });
    writeFileSync(j.png, Buffer.from(shot.result.data, "base64"));
    console.log(JSON.stringify({ png: j.png, fonts }));
  }
  ws.close();
} finally { chrome.kill(); }
"""


def main():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(SQ)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/pages/christmas-2026/graphics/source.html"
    root = Path(tempfile.gettempdir()) / f"rise-xmas-art-{uuid.uuid4().hex[:8]}"
    root.mkdir()
    jobs = [{"url": f"{base}?size={k}", "w": w, "h": h, "png": str(root / f"{k}.png")} for k, (w, h) in SIZES.items()]
    (root / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    (root / "render.mjs").write_text(JS, encoding="utf-8")
    try:
        r = subprocess.run(["node", str(root / "render.mjs"), str(root / "jobs.json"), str(root / "profile"), CHROME],
                           capture_output=True, text=True, timeout=300, creationflags=NO_WINDOW)
        print(r.stdout.strip(), r.stderr[-800:])
        for k, (w, h) in SIZES.items():
            out = HERE / f"christmas-2026-{k}-{w}x{h}.jpg"
            im = Image.open(root / f"{k}.png").convert("RGB")
            if im.size != (w, h):
                raise SystemExit(f"FAIL: {k} rendered {im.size}, expected {(w, h)}")
            im.save(out, quality=90, optimize=True, progressive=True)
            print(out.name, im.size, out.stat().st_size, "bytes")
    finally:
        ps = ("Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -like '*%s*' } | "
              "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $_.ProcessId }") % root.name
        k = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, creationflags=NO_WINDOW)
        print("leftover chrome killed:", k.stdout.split())
        srv.shutdown()


if __name__ == "__main__":
    main()
