"""Post-install check for the SEO/AEO pack. Read-only: fetches 14 pages + /llms.txt at ~1 req/sec.
Run:  python -I seo/check_seo.py
Checks per page: SEO title and meta description match page-seo.tsv, Church JSON-LD present,
Squarespace LocalBusiness no longer named after the venue, an <h1> exists in raw HTML outside
<script> (what non-JS AI crawlers see), and the service times appear in that raw text."""
import csv, html, os, re, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://www.risechurchtx.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""

def meta_desc(s):
    m = re.search(r'<meta name="description" content="([^"]*)"', s)
    return html.unescape(m.group(1)).strip() if m else ""

rows = list(csv.DictReader(open(os.path.join(HERE, "page-seo.tsv"), encoding="utf-8"), delimiter="\t"))
fails = 0
for r in rows:
    st, s = get(r["path"])
    title = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S).group(1)).strip() if "<title>" in s else ""
    raw = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    body = raw[raw.find("<body"):] if "<body" in raw else raw
    checks = {
        "status 200": st == 200,
        "title": title == r["seo_title"],
        "description": meta_desc(s) == r["seo_description"],
        "Church JSON-LD": '"@id": "https://www.risechurchtx.com/#church"' in s,
        "LocalBusiness name fixed": '"name":"Pedrotti Northwind Ranch"' not in s,
        "raw <h1>": bool(re.search(r"<h1[\s>]", raw)),
        "raw service times": r["path"] == "/making-change" or all(t in body for t in ("8:00", "9:30", "11:15")),  # native code-block page has no footer
    }
    bad = [k for k, v in checks.items() if not v]
    fails += bool(bad)
    print(("PASS " if not bad else "MISS ") + r["path"].ljust(22) + ("" if not bad else "missing: " + ", ".join(bad)))
    if bad and "title" in bad: print("      live title: " + title)
    time.sleep(1.1)
st, s = get("/llms.txt")
print(("PASS " if st == 200 and s.startswith("# Rise Church") else "MISS ") + "/llms.txt".ljust(22) + f"status {st}")
print(f"{len(rows) - fails}/{len(rows)} pages pass")
sys.exit(1 if fails else 0)
