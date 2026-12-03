# Redirects reference

| What | Where |
|---|---|
| Editor | https://risechurchtx.squarespace.com/config/settings/developer-tools/url-mappings |
| Editor engine | CodeMirror: `document.querySelector('.CodeMirror').CodeMirror` (`getValue()` reads the box) |
| Saved copies (repo) | `site/url-mappings-2026-11-25-before.txt` and `-after.txt` (113 lines) |
| Pre-7.1 copies | On the site admin's machine only (the 2026-11-24 backup); ask him if you need one |

The live box was edited after older saved files once (audit 2026-11-25, finding 3).
Always read the live box before changing it; never paste an old file over it.

## Sample of the live list (2026-11-25 after)

```
/easter -> https://www.risechurchtx.com/events 301
/camp -> https://www.risechurchtx.com/youth 301
/serveday -> https://www.risechurchtx.com/missions 301
/media -> https://www.risechurchtx.com/past-message-series 301
/past-messages -> https://www.risechurchtx.com/past-message-series 301
/watch-1 -> https://www.youtube.com/playlist?list=PLjEbXFBA4PNtT15yYS7dzuJmOe_uhf166 301
/90s -> https://www.risechurchtx.com/past-message-series 301
```

## Suggested next mappings (from the audit; each needs a ticket)

| Path | Destination | Type |
|---|---|---|
| `/christmas` | the Christmas Eve 2026 event page (once it exists) | 302 |
| `/easter` | `https://www.risechurchtx.com/events/easteratrise` until Easter 2027 | 302 |
| `/illumination` | `https://www.risechurchtx.com/events/illumination` | 302 |
| `/serveday` | `https://www.risechurchtx.com/events/serveday2026` | 302 |
| `/camp` | `https://www.risechurchtx.com/events/2026/camp` | 302 |
| `/at-the-movies` | `https://www.risechurchtx.com/events/2026/7/26/at-the-movies-family-sunday` | 302 |

Check the live box first: some may already be done.

## Command to test hops (Git Bash)

```
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://www.risechurchtx.com/<path>
```

One line with a 301/302 and an `https://www.risechurchtx.com/...` (or external)
redirect_url, then the destination itself answering 200, is PASS.
