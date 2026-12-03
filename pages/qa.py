"""Screenshot each sage route and our preview.html with a hidden headless Chrome, at 1440 and 390 wide.

Usage: python qa.py [slug ...]     (default: every page in build_page.PAGES)
Writes <slug>/qa/{sage,ours}-{1440,390}.png, compare-{1440,390}.png (sage left, ours right) and metrics.json
(scrollWidth per shot; scrollWidth > width means sideways scroll).

Shots go through qa_cdp.mjs (Chrome DevTools Protocol device emulation): headless Chrome clamps --window-size to
about 548 px, so a plain --window-size=390 screenshot never lays the page out at 390.
Previews are served from an in-process HTTP server on 127.0.0.1 (ephemeral port, stopped on exit) because the
YouTube embed refuses to play without a referrer (Error 153), which a file:// page never sends.
Chrome runs with its own temp --user-data-dir; every Chrome process whose command line names it is killed at the end,
so the user's own Chrome windows are never touched.
"""
import functools
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_page  # noqa: E402

HERE = Path(__file__).resolve().parent
SIZES = {1440: 6000, 390: 9000}  # width: max screenshot height
ROOT = Path(tempfile.gettempdir()) / f"rise-qa-chrome-{uuid.uuid4().hex[:8]}"
NO_WINDOW = 0x08000000


def compare(slug: str, width: int):
    qa = HERE / slug / "qa"
    a, b = Image.open(qa / f"sage-{width}.png").convert("RGB"), Image.open(qa / f"ours-{width}.png").convert("RGB")
    out = Image.new("RGB", (a.width + b.width + 20, max(a.height, b.height)), (255, 0, 255))
    out.paste(a, (0, 0)); out.paste(b, (a.width + 20, 0))
    scale = min(1, 1400 / out.width, 8000 / out.height)
    out.resize((int(out.width * scale), int(out.height * scale))).save(qa / f"compare-{width}.png")


def kill_ours():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -like '*%s*' } | "
          "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $_.ProcessId }") % ROOT.name
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, creationflags=NO_WINDOW)
    return r.stdout.split()


def main(argv):
    rev = {v: k for k, v in build_page.PAGES.items()}
    slugs = [build_page.PAGES.get(a, a) for a in argv] or list(build_page.PAGES.values())

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(HERE.parent)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/pages"
    jobs = []
    for slug in slugs:
        (HERE / slug / "qa").mkdir(parents=True, exist_ok=True)
        for w, h in SIZES.items():
            jobs.append({"url": f"{build_page.VERCEL}/{rev[slug]}", "png": str(HERE / slug / "qa" / f"sage-{w}.png"), "width": w, "height": h})
            jobs.append({"url": f"{base}/{slug}/preview.html", "png": str(HERE / slug / "qa" / f"ours-{w}.png"), "width": w, "height": h})
    ROOT.mkdir(parents=True, exist_ok=True)
    jobfile = ROOT / "jobs.json"
    jobfile.write_text(json.dumps(jobs), encoding="utf-8")
    try:
        r = subprocess.run(["node", str(HERE / "qa_cdp.mjs"), str(jobfile), str(ROOT / "profile")],
                           capture_output=True, text=True, timeout=1800, creationflags=NO_WINDOW)
        if r.returncode:
            raise SystemExit(f"FAIL: qa_cdp.mjs: {r.stderr[-2000:]}")
        metrics = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{")]
        for slug in slugs:
            mine = {Path(m["png"]).stem: m for m in metrics if Path(m["png"]).parent.parent.name == slug}
            (HERE / slug / "qa" / "metrics.json").write_text(json.dumps(mine, indent=1), encoding="utf-8", newline="\n")
            for w in SIZES:
                compare(slug, w)
            o = mine["ours-390"]
            print(f"{slug:<20} ours@390 scrollWidth={o['scrollWidth']} height={o['height']}  sage@390 scrollWidth={mine['sage-390']['scrollWidth']}"
                  f"  ours@1440 height={mine['ours-1440']['height']} sage@1440 height={mine['sage-1440']['height']}")
    finally:
        srv.shutdown()
        killed = kill_ours()
        print(f"chrome processes left running under {ROOT}: killed {killed or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1:])
