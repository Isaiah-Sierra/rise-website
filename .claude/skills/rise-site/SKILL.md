---
name: rise-site
description: >-
  Start here for ANY change to the Rise Church website, risechurchtx.com
  (Squarespace 7.1). Takes a plain-language request ("add the Christmas Eve
  event", "update service times", "change the current series to X", "fix the
  youth page link", "the old /easter link is broken", "put this photo on the
  site") and routes it to the right rise-site-* skill, with the site map, the
  golden rules, and when to escalate to the site admin. Use whenever someone mentions
  the church website, Squarespace, a page on risechurchtx.com, or a web
  request from staff.
---

# Rise site (router)

**Owner: the creative director** (owns every website edit). She
has a Squarespace login and this repo (`rise-website`). She approves her own
routine work. the site admin is not in the routine loop; he steps in only for the escalations
listed below.

The site has two kinds of page, and every request depends on which kind it touches:

- **Code pages.** The page you see is rendered by a script in that page's
  *Page Header Code Injection*, built from frozen source in this repo
  (`pages/`, `home/`, `site/`). The Squarespace sections underneath are
  hidden; editing them in the Squarespace editor changes nothing visible.
- **Native pages.** Normal Squarespace pages and collections (Events, the podcast
  blog, forms, a few text pages). Edited in the Squarespace editor, restyled dark by
  the site-wide RISE-THEME block.

**The live Squarespace site is the source of truth.** The redesign at
rise-site-sage.vercel.app is a visual example only. Never edit or redeploy Vercel to
change the church site.

The site map with every page, its slug and its kind is in
`references/site-map.md`. Read it before routing.

## Step 1. Log it

Run **rise-site-request-intake** to turn the request into a short ticket. the creative director's
own ideas get a ticket too; it is the record of what changed and the "before" value.

## Step 2. Route

| The request is about | Skill |
|---|---|
| An event: add, change time, cancel, registration link, what shows under "Coming up" | rise-site-events |
| The homepage "Current series" band, series art, a new series starting | rise-site-series |
| Sunday messages, the Watch page, YouTube or podcast links | rise-site-sermons |
| Words, links, buttons or photos on a page | rise-site-page-text |
| Getting an image onto the site, or an image URL | rise-site-images |
| An old or short URL (`/easter`, `/christmas`) that should go somewhere | rise-site-redirects |
| A new page (seasonal, event, ministry landing) or rebuilding a page | rise-site-new-page |
| Checking a change, or "is the site OK" | rise-site-qa |
| Service times, address, phone, menu, header or footer | Escalate (site-wide code) |
| Give, Pushpay, FORWARD giving | Escalate (payment links) |
| Deleting or unpublishing a page, section or event | Escalate (removes content) |

Several skills often apply. A new series usually means **images**, then **series**,
then **qa**. A Christmas push usually means **events**, **redirects** (`/christmas`)
and **qa**.

## Step 3. Escalate to the site admin only for these

| Escalate | Why |
|---|---|
| Something is broken and one rollback did not fix it | he knows the build and publisher |
| Give, Pushpay or any payment link | money and trust |
| Site-wide code: anything between the RISE-HEADER, RISE-THEME or JSON-LD markers in Code Injection > Header | one bad tag breaks every page |
| A redirect change touching many URLs (more than about 5 lines, or editing existing series mappings in bulk) | 113 live mappings; a bad paste breaks old links everywhere |
| Anything that removes content: deleting a page, section, event, collection, file or mapping | deleted pages are gone after 30 days and seasonal ones were never backed up |

For an escalation: prepare the change, save the "before", write the ticket, send it
to the site admin, and wait. Everything else the creative director does and approves herself.

## Golden rules

Read `references/golden-rules.md` once per session. The short form:

1. **Never touch a Give link without click-testing it**, and never change one
   without the site admin.
2. **Never delete.** Unpublish or unlink only after the site admin says so.
3. **Never hand-edit inside the RISE-HEADER, RISE-THEME or JSON-LD markers.**
4. **Every change gets a desktop and a phone check** (rise-site-qa).
5. **Old URLs keep working.** A changed slug or retired page needs a 301 with a full
   `https://www.risechurchtx.com/...` destination.
6. **Copy the old value before you overwrite it** into the ticket, so it can be put back.
7. **Times are Central** (America/Chicago). Rise style: `8a, 9:30a & 11:15a`; ranges
   `5p-6:30p`. Never "a.m." or "p.m." (the page lint fails them).
8. **No em dashes** in anything published.
9. **the creative director logs in herself.** Claude never types a password or changes billing,
   domains or permissions.
10. **Never redeploy Vercel** to change the church site.

## Done looks like

The ticket shows what changed, the before value, the QA result from rise-site-qa
(PASS per check) and the live URL, and the requester has the link.
