"""Page lint for risechurchtx.com: measures LIVE pages in its own headless Chrome and scores them against the page system.

Spec: docs/page-system-design.md (section "Lint"). Audit: ops/website-strategy/2026-11-25-page-system-audit.md.

Usage (from any directory; stdlib only):
  python -I lint_page.py --all                         every page in qa/pages.json
  python -I lint_page.py youth help                    pages by slug (from qa/pages.json)
  python -I lint_page.py https://www.risechurchtx.com/x  any URL (topic "unknown" unless --topic)
  options: --topic <t>  --out <dir> (default final-qa/lint)  --name <basename> (default YYYY-MM-DD-lint)
           --jobs N (parallel Chrome instances, default 3)  --widths 1440,390  --raw (also write raw metrics JSON)

Writes <out>/<name>.md (scorecard) and <out>/<name>.json. Exit 1 when any page FAILs, 2 on a run error, else 0.

Chrome: its own hidden headless instance per job (--headless=new, temp --user-data-dir, remote debugging on a random
port), never the site admin's browser or port 9222. Each instance and its child processes are killed (taskkill /T) when the job
ends, on error, and at exit; the temp profile is deleted.

Inputs:
  qa/pages.json       slug -> {url, topic}                  the 17 live pages and the topic each page is about
  assets/tags.json    asset name -> {topic, subject, kind, contains, has_text, text, min_text_px, default_closing}
                      the tag manifest: a graphic lists the photos inside it, so a repeat through a graphic is caught
  qa/lint_metrics.js  the in-page measurement (read-only)
"""
import atexit
import base64
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
PAGES_JSON = HERE / "pages.json"
TAGS_JSON = SQ / "assets" / "tags.json"
METRICS_JS = HERE / "lint_metrics.js"
DEFAULT_OUT = SQ / "final-qa" / "lint"
CHROME_CANDIDATES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                     r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]

# ---------------------------------------------------------------- tokens (the page system's numbers; spec section 3)
CROP_FAIL = 0.15            # FAIL: more than 15% of a photo hidden by object-fit or its container
CROP_TEXT_FAIL = 0.02       # FAIL: art with baked-in text (tags has_text) may not be cropped at all (2% rounding slack)
# The closing photo slot is 3:2 at every width (2026-11-25, spec section 5): the page-system closing
# (pages/components.py, .rf-cta[data-slot=page-system]) crops a 3:2 photo 0%, so it FAILs over 15% like any photo.
# Pages still on the legacy home.site_footer() keep its 16:9 phone slot (16% crop) until phase 3 migrates them: that
# legacy slot is a WARN up to CLOSING_CROP_WARN, so the baseline does not flip to FAIL before the migration.
CLOSING_CROP_WARN = 0.25
TEXT_MIN_PX = {1440: 12, 390: 10}   # smallest baked-in text, rendered, per width
SHARE_MIN_W = {1440: 280, 390: 300}  # share-graphic previews (tags role "share"): equal width, stacked full width on phones
PHOTO_RADIUS = {8}          # photos and media wrappers: 8px (rounded-lg). The closing photo is 0 by design.
CARD_RADIUS = {8}           # cards, panels
RADIUS_TOL = 0.6
# Section vertical spacing (2026-11-25-spacing-review.md): effective top/bottom padding of each top-level block.
# Desktop also allows 48/56: task pages (help, contact) and kids/youth run tight blocks the spacing review accepted.
SPACING = {1440: {0, 24, 48, 56, 64, 80, 96}, 390: {0, 24, 48, 56, 64}}
SPACING_TOL = 2
# Type ladder (sage, measured on the code pages). H2 under 24px is a label, not a section title, and is not checked.
TYPE = {
    1440: {"h1": {136, 89}, "h2": {72, 48}, "eyebrow": {13}},
    390: {"h1": {40}, "h2": {38.4, 30}, "eyebrow": {13}},
}
TYPE_TOL = 1.5
EYEBROW_TRACK = 0.16
DEFAULT_CLOSING_TITLE = "see you sunday"
RHYTHM_VIEWPORTS = 2.5
VIEWPORT_H = {1440: 900, 390: 844}
FACT_MAX = 2                # a date or place may appear at most twice in the first 1.5 viewports (chips OR cards, not both)
BUTTON_H = (40, 48)         # buttons are 44px pills (code pages); native "View event" pills are 65px

WARN, FAIL, PASS = "WARN", "FAIL", "PASS"
RANK = {PASS: 0, WARN: 1, FAIL: 2}

CHECKS = [  # id, title, worst severity
    ("L1", "Image crop", FAIL), ("L2", "Repeated photo", FAIL), ("L3", "Closing CTA", FAIL), ("L4", "Footer", FAIL),
    ("L5", "Baked text legible", FAIL), ("L6", "Section spacing", WARN), ("L7", "Type scale", WARN), ("L8", "Corner radius", WARN),
    ("L9", "Rhythm", WARN), ("L10", "Repetition", WARN), ("L11", "Fact repetition", WARN), ("L12", "Sideways scroll", FAIL),
    ("L13", "Copy rules", FAIL), ("L14", "Hero art repeats H1", FAIL), ("L15", "Button size", WARN),
]


# ---------------------------------------------------------------- Chrome + CDP (stdlib websocket)

_CHILDREN: list = []


def _kill(proc, profile):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            proc.wait(10)
        except Exception:
            pass
    if profile:
        for _ in range(10):
            try:
                shutil.rmtree(profile)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.5)


@atexit.register
def _kill_all():
    for proc, profile in list(_CHILDREN):
        _kill(proc, profile)
    _CHILDREN.clear()


class CDP:
    """Minimal Chrome DevTools Protocol client over a hand-rolled websocket (RFC 6455, client side)."""

    def __init__(self, ws_url: str):
        u = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=120)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP websocket handshake closed")
            buf += chunk
        head, self.buf = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError(f"CDP websocket handshake failed: {head[:120]!r}")
        self.n = 0
        self.events = []

    def _recv_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(1 << 20)
            if not chunk:
                raise RuntimeError("CDP websocket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send_frame(self, data: bytes):
        head = bytearray([0x81])
        n = len(data)
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head.append(0x80 | 126); head += struct.pack(">H", n)
        else:
            head.append(0x80 | 127); head += struct.pack(">Q", n)
        mask = os.urandom(4)
        head += mask
        self.sock.sendall(bytes(head) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _recv_msg(self) -> dict:
        parts = []
        while True:
            b0, b1 = self._recv_exact(2)
            op, n = b0 & 0x0F, b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._recv_exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._recv_exact(8))[0]
            if b1 & 0x80:
                mask = self._recv_exact(4)
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(self._recv_exact(n)))
            else:
                data = self._recv_exact(n)
            if op == 0x8:
                raise RuntimeError("CDP websocket closed by Chrome")
            if op == 0x9:  # ping -> ignore (Chrome does not require pong for CDP)
                continue
            parts.append(data)
            if b0 & 0x80:
                return json.loads(b"".join(parts).decode("utf-8"))

    def send(self, method: str, params: dict = None, timeout: float = 120) -> dict:
        self.n += 1
        mid = self.n
        self._send_frame(json.dumps({"id": mid, "method": method, "params": params or {}}).encode())
        end = time.time() + timeout
        while time.time() < end:
            m = self._recv_msg()
            if m.get("id") == mid:
                if "error" in m:
                    raise RuntimeError(f"CDP {method}: {m['error']}")
                return m.get("result", {})
            if "method" in m:
                self.events.append(m)
        raise TimeoutError(f"CDP {method} timed out")

    def wait_event(self, method: str, timeout: float):
        end = time.time() + timeout
        for i, e in enumerate(self.events):
            if e["method"] == method:
                del self.events[: i + 1]
                return e
        self.sock.settimeout(1.0)
        try:
            while time.time() < end:
                try:
                    m = self._recv_msg()
                except socket.timeout:
                    continue
                if m.get("method") == method:
                    return m
        finally:
            self.sock.settimeout(120)
        return None

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def chrome_path() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).is_file():
            return c
    raise SystemExit("FAIL: Chrome not found at " + " or ".join(CHROME_CANDIDATES) + ". Install Chrome or add its path to CHROME_CANDIDATES.")


def start_chrome():
    profile = tempfile.mkdtemp(prefix="rise-lint-")
    args = [chrome_path(), "--headless=new", f"--user-data-dir={profile}", "--remote-debugging-port=0", "--hide-scrollbars",
            "--no-first-run", "--no-default-browser-check", "--mute-audio", "--disable-extensions", "--disable-sync",
            "--autoplay-policy=user-gesture-required", "about:blank"]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    _CHILDREN.append((proc, profile))
    port_file = Path(profile) / "DevToolsActivePort"
    for _ in range(150):
        if port_file.is_file() and port_file.read_text().strip():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("Chrome did not write DevToolsActivePort in 15s")
    port = port_file.read_text().split("\n")[0].strip()
    targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10).read())
    page = next(t for t in targets if t["type"] == "page")
    return proc, profile, CDP(page["webSocketDebuggerUrl"])


def measure(cdp: CDP, url: str, width: int, js: str) -> dict:
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": width, "height": VIEWPORT_H.get(width, 900),
                                                    "deviceScaleFactor": 1, "mobile": width < 800})
    cdp.events.clear()
    cdp.send("Page.navigate", {"url": url})
    cdp.wait_event("Page.loadEventFired", 45)
    time.sleep(1.0)
    r = cdp.send("Runtime.evaluate", {"expression": js, "returnByValue": True, "awaitPromise": True}, timeout=180)
    if "exceptionDetails" in r:
        raise RuntimeError(f"metrics script failed on {url} @{width}: {r['exceptionDetails'].get('text')} "
                           f"{(r['exceptionDetails'].get('exception') or {}).get('description', '')[:300]}")
    return r["result"]["value"]


def run_job(job: dict, js: str, widths: list) -> dict:
    proc = profile = cdp = None
    try:
        proc, profile, cdp = start_chrome()
        cdp.send("Page.enable")
        out = {}
        for w in widths:
            out[w] = measure(cdp, job["url"], w, js)
        return {"slug": job["slug"], "metrics": out}
    except Exception as e:
        return {"slug": job["slug"], "error": f"{type(e).__name__}: {e}"}
    finally:
        if cdp:
            cdp.close()
        _kill(proc, profile)
        if (proc, profile) in _CHILDREN:
            _CHILDREN.remove((proc, profile))


# ---------------------------------------------------------------- asset names and tags

def asset_name(src: str) -> str:
    """Squarespace keeps the uploaded file name as the last path segment; YouTube thumbnails keep their video id."""
    u = urllib.parse.urlparse(src)
    path = urllib.parse.unquote(u.path)
    base = path.rsplit("/", 1)[-1].lower()
    if "ytimg.com" in u.netloc:
        return "yt:" + path.strip("/").split("/")[1] if path.count("/") >= 2 else src
    return base or src


def load_tags() -> dict:
    if not TAGS_JSON.is_file():
        raise SystemExit(f"FAIL: tag manifest {TAGS_JSON} is missing; restore it from git.")
    d = json.loads(TAGS_JSON.read_text(encoding="utf-8"))
    return {k.lower(): v for k, v in d["assets"].items()}


def sources_of(name: str, tags: dict) -> list:
    """A photo is its own source; a graphic counts as every photo it contains (tags 'contains'), plus itself."""
    t = tags.get(name, {})
    return [name] + [c.lower() for c in t.get("contains", [])]


# ---------------------------------------------------------------- rules

def near(v, allowed, tol):
    return any(abs(v - a) <= tol for a in allowed)


def finding(sev, width, msg):
    return {"sev": sev, "w": width, "msg": msg}


def page_rules(slug: str, topic: str, ms: dict, tags: dict, cfg: dict) -> dict:
    res = {cid: [] for cid, _, _ in CHECKS}
    allow_repeat = {a.lower() for a in cfg.get("allow_repeat", [])}
    for w, m in ms.items():
        w = int(w)
        imgs = [i for i in m["images"] if not i["chrome"]]
        for i in imgs:
            i["crop"] = effective_crop(i)
        # L1 crop
        for i in imgs:
            n = asset_name(i["src"])
            t = tags.get(n, {})
            pct = round(i["crop"] * 100)
            where = f'{n} ({i["w"]}x{i["h"]} box, native {i["nw"]}x{i["nh"]}, {i["fit"]}{", closing" if i["closing"] else ""})'
            if not i["nw"]:
                res["L1"].append(finding(WARN, w, f"{n}: image did not load, crop not measured"))
            elif t.get("has_text") and i["crop"] > CROP_TEXT_FAIL:
                res["L1"].append(finding(FAIL, w, f"{pct}% cropped, art with baked-in text: {where}"))
            elif i["crop"] > CROP_FAIL and i["closing"] and i.get("closingSlot", "legacy") != "page-system" and i["crop"] <= CLOSING_CROP_WARN:
                res["L1"].append(finding(WARN, w, f"{pct}% cropped in the legacy 16:9 phone closing slot (site_footer; the page-system closing is 3:2): {where}"))
            elif i["crop"] > CROP_FAIL:
                res["L1"].append(finding(FAIL, w, f"{pct}% cropped: {where}"))
            if i["distort"] > 0.03:
                res["L1"].append(finding(FAIL, w, f"{round(i['distort'] * 100)}% stretched (object-fit: fill): {where}"))
        # L2 repeats: every rendered image expanded through the graphics it contains.
        # A share set (tags "set": the same invite as square + story) is one use, however many formats are shown.
        uses = {}
        for k, i in enumerate(imgs):
            n = asset_name(i["src"])
            if n.startswith("yt:"):
                continue
            unit = tags.get(n, {}).get("set") or f"{n}#{k}"
            for s in sources_of(n, tags):
                uses.setdefault(s, {}).setdefault(unit, []).append(n if s == n else f"{n} (contains it)")
        # Video embeds show a poster frame: a tagged video counts as the art it contains (tags key "yt:<id>").
        for v in m.get("videos", []):
            n = "yt:" + v["id"].lower()
            for s in sources_of(n, tags):
                uses.setdefault(s, {}).setdefault(n, []).append(f"video {v['id']}" if s == n else f"video {v['id']} (poster contains it)")
        for s, units in uses.items():
            where = [" + ".join(dict.fromkeys(v)) + (" (one share set)" if len(set(v)) > 1 else "") for v in units.values()]
            if len(units) > 1:
                sev = WARN if s in allow_repeat else FAIL
                res["L2"].append(finding(sev, w, f"{s} shown {len(where)}x: " + "; ".join(where)
                                         + (" (allowed repeat in qa/pages.json)" if sev == WARN else "")))
        # L3 closing CTA (required on every page; topic-matched)
        c = m.get("closing")
        if not c:
            res["L3"].append(finding(FAIL, w, "no closing CTA (.rise-footer .rf-cta): the page ends without the required closing component"))
        else:
            n = asset_name(c["photo"]) if c["photo"] else ""
            ptags = tags.get(n, {})
            generic_photo = bool(ptags.get("default_closing"))
            generic_title = c["title"].strip().lower().rstrip(".") == DEFAULT_CLOSING_TITLE
            label = f'"{c["title"].strip()}" + {n or "no photo"}'
            if topic != "sunday" and (generic_photo or generic_title):
                parts = [p for p, on in (("photo is the site default", generic_photo), ('title is the site default "See you Sunday"', generic_title)) if on]
                res["L3"].append(finding(FAIL, w, f"topic {topic}: {' and '.join(parts)} ({label})"))
            elif not n:
                res["L3"].append(finding(FAIL, w, f"closing CTA has no photo ({label})"))
            elif not ptags:
                res["L3"].append(finding(WARN, w, f"closing photo {n} is not in assets/tags.json; topic cannot be checked ({label})"))
            elif topic not in ptags.get("topic", []) and not (topic == "sunday" and generic_photo):
                res["L3"].append(finding(FAIL, w, f"closing photo {n} is tagged {ptags.get('topic')} but the page topic is {topic} ({label})"))
            else:
                res["L3"].append(finding(PASS, w, f"{label} fits topic {topic}"))
        # L4 footer
        f = m["footers"]
        ours = f["rise"] + f["shadow"]
        if f["native"] and ours:
            res["L4"].append(finding(FAIL, w, f'two footers: the redesign footer and the native Squarespace footer ({f["native"]["el"]}, {f["native"]["h"]}px: "{f["native"]["text"][:50]}")'))
        elif f["native"]:
            res["L4"].append(finding(FAIL, w, f'old native Squarespace footer ({f["native"]["el"]}, {f["native"]["h"]}px: "{f["native"]["text"][:50]}"), not the site footer'))
        elif not ours:
            res["L4"].append(finding(FAIL, w, "no footer found"))
        # L5 baked text legible
        for i in imgs:
            n = asset_name(i["src"])
            t = tags.get(n, {})
            if t.get("role") == "share":  # a download preview: it must read as the format it is, not as a sliver
                need = SHARE_MIN_W.get(w, 280)
                if i["w"] < need:
                    res["L5"].append(finding(FAIL, w, f"{n}: share preview {i['w']}px wide (min {need}px); show the set at equal width, stacked on phones"))
            elif t.get("min_text_px") and i["nw"]:
                shown_px = t["min_text_px"] * i["w"] / i["nw"]
                if shown_px < TEXT_MIN_PX.get(w, 10):
                    res["L5"].append(finding(FAIL, w, f"{n}: smallest baked-in text renders {shown_px:.1f}px (min {TEXT_MIN_PX.get(w, 10)}px) at {i['w']}px wide"))
        # L6 spacing
        for b in m["blocks"]:
            bad = [f"{k} {b[k]}" for k in ("pt", "pb") if not near(b[k], SPACING[w] if w in SPACING else SPACING[1440], SPACING_TOL)]
            if bad:
                res["L6"].append(finding(WARN, w, f'block {b["i"]} "{b["heading"] or b["el"]}": {", ".join(bad)}px (tokens {sorted(SPACING.get(w, SPACING[1440]))})'))
        # L7 type
        ladder = TYPE.get(w)
        if ladder:
            for t in m["type"]:
                if t["tag"] == "h2" and t["size"] < 24:
                    continue
                if t["tag"] in ladder and not near(t["size"], ladder[t["tag"]], TYPE_TOL):
                    res["L7"].append(finding(WARN, w, f'{t["tag"]} {t["size"]}px "{t["text"][:40]}" (ladder {sorted(ladder[t["tag"]])})'))
                if t["tag"] == "eyebrow" and abs(t["track"] - EYEBROW_TRACK) > 0.02:
                    res["L7"].append(finding(WARN, w, f'eyebrow tracking {t["track"]}em "{t["text"][:40]}" (0.16em)'))
        # L7 heading rule (code pages, desktop): a split-row H2 (48px) has an eyebrow; a full-width H2 (72px) has none.
        if w == 1440 and m["system"] == "code":
            seq = m["type"]
            for k, t in enumerate(seq):
                if t["tag"] != "h2" or t["size"] < 24:
                    continue
                prev = seq[k - 1] if k else None
                has_eyebrow = bool(prev and prev["tag"] == "eyebrow" and prev["block"] == t["block"] and 0 <= t["y"] - prev["y"] < 150)
                if near(t["size"], {48}, TYPE_TOL) and not has_eyebrow:
                    res["L7"].append(finding(WARN, w, f'48px split-row H2 "{t["text"][:40]}" has no eyebrow (rule: split row = eyebrow + 48px H2)'))
                if near(t["size"], {72}, TYPE_TOL) and has_eyebrow:
                    res["L7"].append(finding(WARN, w, f'72px section H2 "{t["text"][:40]}" has an eyebrow (rule: full-width section = 72px H2, no eyebrow)'))
        # L8 radius: photos 8px (closing photo 0), cards 8px, pills free.
        seen = {}
        for i in imgs:
            r = i["radius"]
            if r["pill"] or i["closing"] or i.get("bleed"):  # full-bleed backgrounds have no corners
                continue
            if not near(r["r"], PHOTO_RADIUS, RADIUS_TOL):
                key = (round(r["r"], 1), "photo")
                seen.setdefault(key, []).append(asset_name(i["src"]))
        for r in m["radii"]:
            if r["pill"] or r["media"]:
                continue
            if not near(r["r"], CARD_RADIUS, RADIUS_TOL):
                seen.setdefault((round(r["r"], 1), "card"), []).append(r["el"])
        for (rad, kind), els in seen.items():
            res["L8"].append(finding(WARN, w, f"{kind} radius {rad:g}px on {len(els)} element(s) (token 8px): " + ", ".join(sorted(set(els))[:4])))
        # L9 rhythm (desktop only)
        if w == 1440 and m["height"] > RHYTHM_VIEWPORTS * m["vh"] and not any(b["band"] for b in m["blocks"]):
            res["L9"].append(finding(WARN, w, f'{m["height"]}px ({m["height"] / m["vh"]:.1f} viewports) with no band section to break the background'))
        # L10 CTA repetition (primary buttons, page body + closing CTA)
        cnt = {}
        for b in m["buttons"] + m["footerButtons"]:
            if b["primary"]:
                cnt.setdefault((b["label"].lower(), b["href"]), 0)
                cnt[(b["label"].lower(), b["href"])] += 1
        for (lab, href), k in cnt.items():
            if k > 2:
                res["L10"].append(finding(WARN, w, f'primary "{lab}" -> {href} appears {k}x'))
        # L10 repeated headings (the same H1/H2 text twice on a page)
        hc = {}
        for t in m["type"]:
            if t["tag"] in ("h1", "h2") and t["size"] >= 24 and t["text"]:
                hc[t["text"].lower()] = hc.get(t["text"].lower(), 0) + 1
        for txt, k in hc.items():
            if k > 1:
                res["L10"].append(finding(WARN, w, f'heading "{txt[:40]}" appears {k}x'))
        # ...and a heading that only restates another ("New Family Dinner" then "Attend New Family Dinner").
        hs = list(hc)
        for a in hs:
            for b in hs:
                wa, wb = words(a), words(b)
                if a != b and len(wa) >= 2 and wa < wb:
                    res["L10"].append(finding(WARN, w, f'heading "{b[:40]}" restates heading "{a[:40]}"'))
        # L11 fact repetition above the fold: dates and the venue, in live text plus baked-in text on art up there.
        fold = m.get("fold", "")
        art = " | ".join(tags.get(asset_name(i["src"]), {}).get("text", "") for i in imgs if i["y"] < m["vh"] * 1.5)
        for fact, k in facts(fold + " | " + art).items():
            if k > FACT_MAX:
                res["L11"].append(finding(WARN, w, f'"{fact}" appears {k}x in the first 1.5 viewports (live text and hero art); show each fact once'))
        # L15 button size
        odd = {}
        for b in m.get("btnSizes", []):
            if not (BUTTON_H[0] <= b["h"] <= BUTTON_H[1]):
                odd.setdefault(b["h"], []).append(b["label"] or b["el"])
        for h, labels in sorted(odd.items()):
            res["L15"].append(finding(WARN, w, f"{len(labels)} button(s) {h}px tall (token 44px): " + ", ".join(sorted(set(labels))[:4])))
        # L12 sideways scroll
        if m["scrollWidth"] > m["width"] + 1:
            res["L12"].append(finding(FAIL, w, f'scrollWidth {m["scrollWidth"]} > {m["width"]}: ' + ", ".join(m["wide"][:3])))
        # L14 hero art repeats the live H1
        h1 = next((t for t in m["type"] if t["tag"] == "h1"), None)
        h1_words = words(h1["text"]) if h1 and h1["y"] < m["vh"] * 1.5 else set()
        for i in imgs:
            n = asset_name(i["src"])
            t = tags.get(n, {})
            # Side by side = the art and the H1 share vertical space (art stacked above or below the H1 is the approved layout).
            beside = h1 and i["y"] < h1["y"] + h1.get("h", 0) and h1["y"] < i["y"] + i["h"]
            if t.get("has_text") and t.get("text") and h1_words and beside:
                overlap = h1_words & words(t["text"])
                if len(overlap) >= max(1, round(len(h1_words) * 0.5)):
                    res["L14"].append(finding(FAIL, w, f'H1 "{m["h1"]}" beside hero art {n} that already says "{t["text"][:60]}" (shared: {", ".join(sorted(overlap))})'))
    # L13 copy (width-independent: from the 1440 text)
    m = ms.get(1440) or ms.get("1440") or next(iter(ms.values()))
    res["L13"] = copy_rules(m["text"]["body"])
    # one finding per message across widths
    for cid in res:
        merged = {}
        for fnd in res[cid]:
            k = (fnd["sev"], fnd["msg"])
            merged.setdefault(k, []).append(fnd["w"])
        res[cid] = [{"sev": s, "w": sorted(set(x for x in ws if x)), "msg": msg} for (s, msg), ws in merged.items()]
        res[cid].sort(key=lambda f: -RANK[f["sev"]])
    return res


def effective_crop(i: dict) -> float:
    """Measured crop, except YouTube's 4:3 thumbnails: their picture is 16:9 between black bars, so cropping to 16:9
    removes only the bars. Re-measure those against a 16:9 picture."""
    if asset_name(i["src"]).startswith("yt:") and i["nw"] and abs(i["nw"] / i["nh"] - 4 / 3) < 0.02 and i["h"]:
        rb, rn = i["w"] / i["h"], 16 / 9
        fit = 1 - min(rb / rn, rn / rb)
        return round(1 - (1 - fit) * (1 - i.get("clip", 0)), 3)
    return i["crop"]


_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"


def facts(text: str) -> dict:
    """Dates ("Dec 24", "December 24") and the venue, counted case-insensitively."""
    t = text.lower().replace("’", "'")
    out = {}
    for mt in re.finditer(_MON + r"\s+(\d{1,2})\b", t):
        k = f"{mt.group(1)} {int(mt.group(2))}"
        out[k] = out.get(k, 0) + 1
    for place in ("pedrotti's ranch", "13715 fm 1560"):
        n = t.count(place)
        if n:
            out[place] = n
    return out


STOP = {"the", "and", "at", "of", "a", "an", "to", "in", "for", "on", "with", "our", "your"}


def words(s: str) -> set:
    return {w for w in re.findall(r"[a-z0-9']+", s.lower()) if w not in STOP and len(w) > 1}


COPY = [
    ("em dash in visitor copy", re.compile("\u2014")),
    ('"a.m."/"p.m." (house style: 8a, 9:30a, 5p-6:30p)', re.compile(r"\b[ap]\.m\.|\b\d{1,2}(?::\d\d)?\s?(?:am|pm|AM|PM)\b")),
    ('"Rise" as the name not in caps (RISE Church, RISE Kids)', re.compile(r"\bRise\b(?!\s+[Uu]p\b)|\brise\s+(?:church|kids|youth|team)\b")),
    ("test or build text left in the page", re.compile(r"Test site|rise-site-sage|\{\{rise-asset:|lorem ipsum", re.I)),
]


def copy_rules(text: str) -> list:
    out = []
    for label, rx in COPY:
        hits = []
        for mt in rx.finditer(text):
            a, b = max(0, mt.start() - 28), min(len(text), mt.end() + 28)
            hits.append(re.sub(r"\s+", " ", text[a:b]).strip())
        if hits:
            uniq = list(dict.fromkeys(hits))
            out.append({"sev": FAIL, "w": [], "msg": f"{label}: {len(hits)}x, e.g. " + " | ".join(f'"{h}"' for h in uniq[:3])})
    return out


def status_of(findings: list, worst: str) -> str:
    sev = max((RANK[f["sev"]] for f in findings), default=0)
    sev = min(sev, RANK[worst])
    return [PASS, WARN, FAIL][sev]


def crop_table(ms: dict, tags: dict) -> list:
    rows = []
    for w, m in ms.items():
        for i in m["images"]:
            if i["chrome"] or not i["nw"]:
                continue
            rows.append({"w": int(w), "name": asset_name(i["src"]), "crop": round(effective_crop(i) * 100), "box": f'{i["w"]}x{i["h"]}',
                         "native": f'{i["nw"]}x{i["nh"]}', "fit": i["fit"], "closing": i["closing"]})
    return rows


# ---------------------------------------------------------------- report

def scorecard_md(results: list, run: dict) -> str:
    n_fail = sum(1 for r in results if r["status"] == FAIL)
    n_warn = sum(1 for r in results if r["status"] == WARN)
    n_pass = sum(1 for r in results if r["status"] == PASS)
    n_err = sum(1 for r in results if r["status"] == "ERROR")
    ids = [c[0] for c in CHECKS]
    L = [f"# Page lint scorecard ({run['date']})", "",
         f"Run: `{run['command']}`  ",
         f"Widths: {', '.join(str(w) for w in run['widths'])}. Own headless Chrome per job, killed after. Live URLs, read-only.  ",
         "Checks and thresholds: `qa/lint_page.py` (spec: `docs/page-system-design.md`).",
         "", f"**{len(results)} pages: {n_fail} FAIL, {n_warn} WARN, {n_pass} PASS" + (f", {n_err} ERROR" if n_err else "") + ".**", "",
         "| Page | Topic | Status | " + " | ".join(ids) + " |", "|" + "---|" * (3 + len(ids))]
    sym = {PASS: "ok", WARN: "warn", FAIL: "**FAIL**", "ERROR": "err"}
    for r in results:
        cells = [sym[r["checks"][i]["status"]] if r.get("checks") else "-" for i in ids]
        L.append(f'| [{r["slug"]}]({r["url"]}) | {r["topic"]} | {sym[r["status"]]} | ' + " | ".join(cells) + " |")
    L += ["", "Key: " + "; ".join(f"{cid} {title}" for cid, title, _ in CHECKS) + ".", ""]
    # top failures across pages
    tally = {}
    for r in results:
        for cid, c in (r.get("checks") or {}).items():
            if c["status"] == FAIL:
                tally.setdefault(cid, []).append(r["slug"])
    if tally:
        L += ["## Failures by check", "", "| Check | Pages failing | Which |", "|---|---|---|"]
        for cid, title, _ in CHECKS:
            if cid in tally:
                L.append(f"| {cid} {title} | {len(tally[cid])} | {', '.join(tally[cid])} |")
        L.append("")
    # closing CTA table
    L += ["## Closing CTA per page", "", "| Page | Topic | Title | Photo | L3 |", "|---|---|---|---|---|"]
    for r in results:
        c = r.get("closing")
        L.append(f'| {r["slug"]} | {r["topic"]} | {(c or {}).get("title", "(none)").strip() or "(none)"} | '
                 f'{asset_name(c["photo"]) if c and c.get("photo") else "(none)"} | {sym[r["checks"]["L3"]["status"]] if r.get("checks") else "-"} |')
    L.append("")
    # crops over threshold
    L += [f"## Crops over {round(CROP_FAIL * 100)}%", "", "| Page | Width | Image | Crop | Box | Native | Fit |", "|---|---|---|---|---|---|---|"]
    for r in results:
        for row in sorted(r.get("crops", []), key=lambda x: (-x["crop"], x["w"])):
            if row["crop"] > CROP_FAIL * 100:
                L.append(f'| {r["slug"]} | {row["w"]} | {row["name"]}{" (closing)" if row["closing"] else ""} | {row["crop"]}% | {row["box"]} | {row["native"]} | {row["fit"]} |')
    L.append("")
    # per page details
    L += ["## Findings per page", ""]
    for r in results:
        L.append(f'### {r["slug"]}: {r["status"]}')
        L.append("")
        if r["status"] == "ERROR":
            L += [f'Run error: {r["error"]}', ""]
            continue
        for cid, title, _ in CHECKS:
            c = r["checks"][cid]
            fs = [f for f in c["findings"] if f["sev"] != PASS]
            if not fs:
                continue
            L.append(f"- **{cid} {title}: {c['status']}**")
            for f in fs[:12]:
                L.append(f"  - {f['sev']} {('@' + '/'.join(str(x) for x in f['w']) + ' ') if f['w'] else ''}{f['msg']}")
            if len(fs) > 12:
                L.append(f"  - ... {len(fs) - 12} more in the JSON")
        L.append("")
    return "\n".join(L) + "\n"


def main(argv):
    args, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--topic", "--out", "--name", "--jobs", "--widths"):
            opts[a[2:]] = argv[i + 1]; i += 2; continue
        if a.startswith("--"):
            opts[a[2:]] = True
        else:
            args.append(a)
        i += 1
    pages = json.loads(PAGES_JSON.read_text(encoding="utf-8"))["pages"]
    tags = load_tags()
    jobs = []
    if opts.get("all"):
        jobs = [{"slug": s, **v} for s, v in pages.items()]
    for a in args:
        if a.startswith("http"):
            slug = urllib.parse.urlparse(a).path.strip("/") or "home"
            jobs.append({"slug": slug, "url": a, "topic": opts.get("topic", pages.get(slug, {}).get("topic", "unknown")), **{k: v for k, v in pages.get(slug, {}).items() if k not in ("url", "topic")}})
        elif a in pages:
            jobs.append({"slug": a, **pages[a]})
        else:
            raise SystemExit(f"unknown page {a!r}; use a URL or one of: {', '.join(pages)}")
    if not jobs:
        print(__doc__)
        return 2
    widths = [int(x) for x in str(opts.get("widths", "1440,390")).split(",")]
    js = METRICS_JS.read_text(encoding="utf-8")
    out_dir = Path(opts.get("out", DEFAULT_OUT))
    today = dt.date.today().isoformat()
    name = opts.get("name", f"{today}-lint")
    n_jobs = max(1, int(opts.get("jobs", 3)))
    t0 = time.time()
    raw = {}
    with cf.ThreadPoolExecutor(max_workers=n_jobs) as ex:
        futs = {ex.submit(run_job, j, js, widths): j for j in jobs}
        for fut in cf.as_completed(futs):
            r = fut.result()
            raw[r["slug"]] = r
            print(f"  measured {r['slug']:<26} {'ERROR ' + r['error'] if 'error' in r else 'ok'}", flush=True)
    results = []
    for j in jobs:
        r = raw[j["slug"]]
        if "error" in r:
            results.append({"slug": j["slug"], "url": j["url"], "topic": j["topic"], "status": "ERROR", "error": r["error"]})
            continue
        ms = {int(k): v for k, v in r["metrics"].items()}
        rules = page_rules(j["slug"], j["topic"], ms, tags, j)
        checks = {cid: {"status": status_of(rules[cid], worst), "findings": rules[cid]} for cid, _, worst in CHECKS}
        status = [PASS, WARN, FAIL][max(RANK[c["status"]] for c in checks.values())]
        m0 = ms[widths[0]]
        results.append({"slug": j["slug"], "url": j["url"], "topic": j["topic"], "status": status, "system": m0["system"],
                        "height": {w: ms[w]["height"] for w in ms}, "closing": m0.get("closing"), "checks": checks, "crops": crop_table(ms, tags)})
    run = {"date": today, "widths": widths, "seconds": round(time.time() - t0),
           "command": "python -I qa/lint_page.py " + " ".join(argv)}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.md").write_text(scorecard_md(results, run), encoding="utf-8", newline="\n")
    (out_dir / f"{name}.json").write_text(json.dumps({"run": run, "pages": results}, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    if opts.get("raw"):
        (out_dir / f"{name}.raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    fails = [r["slug"] for r in results if r["status"] == FAIL]
    errs = [r["slug"] for r in results if r["status"] == "ERROR"]
    print(f"{len(results)} pages: {len(fails)} FAIL, {sum(1 for r in results if r['status'] == WARN)} WARN, "
          f"{sum(1 for r in results if r['status'] == PASS)} PASS, {len(errs)} ERROR in {run['seconds']}s")
    print(f"scorecard: {out_dir / (name + '.md')}")
    if errs:
        return 2
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    finally:
        _kill_all()
    sys.exit(code)
