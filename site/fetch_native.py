"""Fetch live risechurchtx.com native pages for native-theme.css QA. About 1 request per second.

Usage: python fetch_native.py name=/path [name=/path ...]
Writes native-qa/src/<name>.html (raw live HTML, no CSS changes).
"""
import pathlib
import sys
import time
import urllib.error
import urllib.request

OUT = pathlib.Path(__file__).parent / "native-qa" / "src"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
BASE = "https://www.risechurchtx.com"


def get(path):
    for attempt in range(3):
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": UA, "Accept": "text/html", "Accept-Language": "en-US"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, e.read().decode("utf-8", "replace")
            time.sleep(4 * (attempt + 1))
        finally:
            time.sleep(1.1)
    return 0, ""


def save(name, path):
    code, html = get(path)
    (OUT / f"{name}.html").write_text(html, encoding="utf-8", newline="\n")
    print(code, name, path, len(html))
    return html


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for arg in sys.argv[1:]:
        name, path = arg.split("=", 1)
        save(name, path)
