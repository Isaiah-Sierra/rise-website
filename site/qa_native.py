"""Screenshot QA for native-theme.css against saved live pages, in a hidden headless Chrome.

Usage: python qa_native.py before|after [name ...]
  before: native-qa/src/<name>.html + <base>            -> native-qa/<name>-<w>-before.png
  after:  same + native-theme.css in <style> at </head>  -> native-qa/<name>-<w>-after.png
Then writes native-qa/compare/<name>-<w>.jpg (before | after, downscaled) for review.
Screenshots go through cdp_shot.mjs (DevTools device-metrics override), because the CLI
--window-size has a ~550px minimum width and a CLI --screenshot at 390 is really a 548px layout.
Every Chrome process started here runs with a private --user-data-dir and is killed at the end.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
QA = HERE / "native-qa"
SRC = QA / "src"
BUILD = QA / "build"
CMP = QA / "compare"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
WIDTHS = [(1440, 4000), (390, 4000)]
BASE = '<base href="https://www.risechurchtx.com/">'
NO_WINDOW = 0x08000000
# Element close-ups (1000px viewport), for blocks that sit below the 4000px fold or need a real-height
# viewport: page -> [(tag, CSS selector)]. Output: <page>~<tag>-<w>-<mode>.png
FOCUS = {
    "waterbaptism": [("accordion", ".accordion-block")],
    "groups": [("accordion", ".accordion-block")],
    "planyourvisit": [("map", ".sqs-block-map"), ("accordion", ".accordion-block")],
    "contact": [("form", ".form-block")],
    "start-with-jesus": [("form", ".form-block")],
    "beliefs": [("footer", "#footer-sections")],
    "series": [("lightbox", ".gallery-masonry")],
    "404": [("footer", "#footer-sections")],
}


def build(name, mode):
    html = SRC.joinpath(f"{name}.html").read_text(encoding="utf-8")
    i = html.lower().find("<head")
    j = html.find(">", i) + 1
    html = html[:j] + BASE + html[j:]
    if mode == "after":
        css = HERE.joinpath("native-theme.css").read_text(encoding="utf-8")
        k = html.lower().rfind("</head>")
        html = html[:k] + "<style>\n" + css + "\n</style>" + html[k:]
    out = BUILD / f"{name}-{mode}.html"
    out.write_text(html, encoding="utf-8", newline="\n")
    return out


def kill_mine(profile_root):
    ps = (
        "Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{profile_root}*' }} | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $_.ProcessId }"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, creationflags=NO_WINDOW)
    return r.stdout.split()


def compare(name, w):
    from PIL import Image
    b, a = QA / f"{name}-{w}-before.png", QA / f"{name}-{w}-after.png"
    if not (b.exists() and a.exists()):
        return
    ib, ia = Image.open(b).convert("RGB"), Image.open(a).convert("RGB")
    tw = 560 if w > 1000 else 300
    ib = ib.resize((tw, int(ib.height * tw / ib.width)))
    ia = ia.resize((tw, int(ia.height * tw / ia.width)))
    c = Image.new("RGB", (tw * 2 + 12, max(ib.height, ia.height)), (255, 0, 255))
    c.paste(ib, (0, 0))
    c.paste(ia, (tw + 12, 0))
    c.save(CMP / f"{name}-{w}.jpg", quality=82)


def main():
    mode = sys.argv[1]
    names = sys.argv[2:] or sorted(p.stem for p in SRC.glob("*.html"))
    BUILD.mkdir(exist_ok=True)
    CMP.mkdir(exist_ok=True)
    root = pathlib.Path(tempfile.mkdtemp(prefix="rise-native-qa-"))
    try:
        jobs = []
        for name in names:
            page = build(name, mode)
            for w, h in WIDTHS:
                jobs.append({"url": page.resolve().as_uri(), "png": str(QA / f"{name}-{w}-{mode}.png"), "width": w, "height": h, "mobile": w < 600})
                for tag, sel in FOCUS.get(name, []):
                    jobs.append({"url": page.resolve().as_uri(), "png": str(QA / f"{name}~{tag}-{w}-{mode}.png"), "width": w, "height": 1000,
                                 "clipHeight": 1000, "mobile": w < 600, "selector": sel})
        jf = root / "jobs.json"
        jf.write_text(json.dumps(jobs), encoding="utf-8")
        (root / "prof").mkdir()
        r = subprocess.run(["node", str(HERE / "cdp_shot.mjs"), str(root / "prof"), str(jf)], capture_output=True, text=True,
                           timeout=60 * len(jobs) + 60, creationflags=NO_WINDOW)
        print(r.stdout, r.stderr[-2000:])
        with open(QA / "qa-log.txt", "a", encoding="utf-8", newline="\n") as f:
            f.write(f"== {mode}\n{r.stdout}")
        for name in names:
            for w, _ in WIDTHS:
                compare(name, w)
                for tag, _sel in FOCUS.get(name, []):
                    compare(f"{name}~{tag}", w)
    finally:
        killed = kill_mine(root.name)
        print("killed leftover chrome pids:", killed or "none")
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
