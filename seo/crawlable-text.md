# Crawlable text: per-page recommendations

Written 2026-11-25. Evidence: live fetches (not kept), parsed by `seo/parse.py`.

## The problem in one paragraph

Every redesigned page ships its copy as a JavaScript string inside Page Header Code Injection
(`build_page.py` `injection()`, `home/build.py` line 369). The script inserts it on `DOMContentLoaded`.
The native 7.0 sections are still in the HTML but hidden with `#page-regions, #sections, #footer-sections { display: none !important; }`.
Result per crawler:

| Crawler | Runs JS? | What it reads today |
|---|---|---|
| Googlebot (Search, AI Overviews, AI Mode) | Yes (Chromium render queue) | New copy (rendered) plus the old hidden 7.0 copy |
| Bingbot (Bing, Copilot) | Yes, but Bing warns not to rely on it | Probably both; not guaranteed |
| OAI-SearchBot / ChatGPT-User (ChatGPT search) | No (Vercel measurement, Dec 2024) | Only the old hidden 7.0 copy and nav |
| PerplexityBot / Perplexity-User | No (same) | Only the old hidden 7.0 copy and nav |
| Claude-SearchBot / Claude-User | No (same) | Only the old hidden 7.0 copy and nav |

## Fix A (recommended): emit the markup as literal HTML, move it with JS

Change `injection()` in `pages/build_page.py` (and the twin in `home/build.py`) so the
page markup is written as real HTML after the `<style>` and before the `<script>`, and the script only moves it:

```python
def injection(css: str, markup: str, slug: str, extra_js: str = "") -> str:
    return (
        f"<!-- rise-page {slug}: built by pages/build_page.py -->"
        '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap" rel="stylesheet">'
        "<style>" + css + "</style>"
        + markup +   # literal <div id="rise-page">...</div>, readable without JS
        "<script>(function(){function go(){var p=document.getElementById('rise-page');"
        "var s=document.getElementById('page-regions')||document.getElementById('sections');"
        "if(p&&s){s.parentNode.insertBefore(p,s);}" + home.EVENTS_JS + extra_js + "}"
        "if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',go);}else{go();}})();</script>"
    )
```

Why it is safe for Google: a `<div>` in `<head>` ends the head for Google, which ignores head elements after it
(Google, "Use valid page metadata", https://developers.google.com/search/docs/crawling-indexing/valid-page-metadata, retrieved 2026-11-25).
On this site the page injection is the LAST thing in `<head>`: in `/about`, canonical is at byte 688, meta description at 1302,
Squarespace JSON-LD at 53744, site-wide header injection at 58976, page injection at 94461, `</head>` at 177305. Nothing
Google needs comes after it. The new Church JSON-LD goes in the site-wide header, which also comes before it.

QA gate before upload (each page):
1. `python -I seo/check_seo.py` shows `raw <h1>` and `raw service times` passing.
2. The existing `pages/qa.py` / `qa_cdp.mjs` screenshots at 1440 and 390 match the current approved renders (no flash of
   unstyled content at the top of the body, header still fixed, menu works).
3. View source (not DevTools) on the live page shows the `<h1>` as plain HTML.

If QA fails (Squarespace rewrites or strips body elements from the header injection), fall back to Fix B.

## Fix B (fallback): native text blocks

Put the facts block below for each page into a native Squarespace Text block in the page's first section, then stop hiding
that one section (scope the hide rule to `#sections > section:not(:first-child)`) and style it through `native-theme.css`.
Slower to build, but editable by comms with no developer.

## Then remove the stale hidden copy

After Fix A passes, the old 7.0 sections are still in the HTML, hidden. Non-JS crawlers will read both versions.
Empty those native sections (leave one blank section per page). Do this page by page after the content is confirmed in the
backup (the site admin keeps a local copy).

## Do NOT rely on `<noscript>`

Googlebot renders with JS, so it ignores `<noscript>`. Non-JS crawlers vary in whether they read it. Fix A gives every
crawler the same text people see, with no duplicate copy to keep in sync. [OPINION]

## Facts each page must expose in raw HTML

Every fact below is already in the live injected copy or `apps/rise-site/lib/site.ts`. Fix A carries them automatically;
this list is what to check for, and what to paste into Fix B.

| Page | Must be readable without JS | Question it should answer |
|---|---|---|
| `/` | H1 "Rise Church"; "A church family in Helotes, Texas, meeting Sundays at 8:00, 9:30 & 11:15 a.m."; Pedrotti's Ranch, Helotes | What time is church in Helotes? |
| `/planyourvisit` | 8:00, 9:30 & 11:15 a.m.; 13715 FM 1560 N, Helotes, TX 78023; "Just over an hour"; parking team, arrive 10 to 15 minutes early; Rise Kids 6 weeks to 5th grade; Rise Youth Sunday nights; 210-310-3057 | What should I expect at Rise Church? Where do I park? |
| `/past-message-series` | H1 "Watch"; latest message title and date; series list; YouTube, Apple Podcasts, Spotify links | Where can I watch Rise Church sermons? |
| `/groups` | Groups meet weekly in homes, coffee shops and offices; Freedom, Foundations, Financial Peace, Re/engage | Does Rise Church have small groups? |
| `/next-steps` | Follow Jesus, baptism, New Family Dinner, Next Steps class | How do I get baptized at Rise Church? |
| `/give` | Give online; what a tithe is; FORWARD | How do I give to Rise Church? |
| `/risekids` | Every service; 6 weeks to 5th grade; Early Childhood, Preschool, Elementary; secure check-in with matching tags; special-needs answer | Is there kids church at Rise? Is it safe? |
| `/youth` | Sunday nights; 6th to 12th grade; check-in 4:30 p.m.; service 5:00 to 6:30 p.m.; pick-up 6:30 to 7:00 p.m.; Lone Oak Building; red tent | When is youth group in Helotes? |
| `/about` | Mission statement; values; beliefs; Senior Pastor Aaron Grijalva | Who is the pastor of Rise Church? What do they believe? |
| `/missions` | Serve Day (695 people, 43 projects); monthly outreach; Belize Feb 8 to 13, 2027 | How can I serve in Helotes? |
| `/help` | 911; 988 call or text; talk to a pastor; prayer; marriage help | Where can I get prayer or help? |
| `/contact` | 210-310-3057; hello@risechurchtx.com; Monday to Thursday, 9 a.m. to 4 p.m.; Sunday address | How do I contact Rise Church? |
| `/events` | Native page, already crawlable (2,317 raw words) | What's happening at Rise this month? |
| `/making-change` | Native code-block page, already crawlable (raw H1 "Take your next step") | What is Making Change? |

## Add one visible Q&A block on /planyourvisit

Answer engines lift short question-and-answer pairs. Squarespace's own AI guidance recommends FAQs, short paragraphs and
clear headings (https://support.squarespace.com/hc/en-us/articles/38299115788813, retrieved 2026-11-25). Google shows FAQ
rich results only for government and health sites since 2023, so do not add FAQPage markup expecting a rich result.
Copy, built only from facts already on the site:

- **What time are services at Rise Church?** Sundays at 8:00, 9:30 and 11:15 a.m.
- **Where is Rise Church?** Pedrotti's Ranch, 13715 FM 1560 N, Helotes, TX 78023. We are a portable church, so our serve team sets up there every Sunday.
- **How long is a service?** Just over an hour: worship and a practical, biblical message, usually from our Senior Pastor, Aaron Grijalva.
- **What should I wear?** Come as you are.
- **Where do I park?** Our parking team will wave you in and point you to a spot. Arrive 10 to 15 minutes early to grab coffee and check in your kids.
- **What about my kids?** Rise Kids runs during every service for 6 weeks old through 5th grade, with secure check-in and matching pick-up tags.
- **Is there a youth group?** Rise Youth meets Sunday nights for 6th to 12th grade. Check-in 4:30 p.m., service 5 to 6:30 p.m.
- **Questions before Sunday?** Call 210-310-3057 or email hello@risechurchtx.com.

Build it in `apps/rise-site` (the source of truth for injected pages), rebuild with `build_page.py`, and it ships with Fix A.
