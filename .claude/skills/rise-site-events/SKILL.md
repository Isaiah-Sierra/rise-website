---
name: rise-site-events
description: >-
  Add, edit, reschedule, cancel or hide an event on risechurchtx.com in the
  native Squarespace 7.1 Events collection: title, date and time (Central),
  location, description, image, category (RISEYTH for youth, Special Events),
  and the Church Center registration button. Explains what the homepage
  "Coming up" strip picks up automatically. Use for "add the Christmas Eve
  event", "change the youth night time", "put the registration link on the
  event", "take the canceled event down", "why isn't my event on the homepage".
---

# Rise site: events

Events are native. They are edited in the Squarespace editor, no repo needed.
The homepage "Coming up" strip reads `https://www.risechurchtx.com/events?format=json`
in the visitor's browser and shows the **next 3 upcoming events, any category**,
with date and time in Central. So a correct event appears on the homepage by itself.

## Inputs to get from the requester

| Field | Example | Required |
|---|---|---|
| Title | Christmas Eve at Rise | yes |
| Start and end, Central | 2026-12-24 15:00 to 16:00 | yes |
| Multiple times? | 3:00, 4:15, 5:30 p.m. | ask (see below) |
| Location | Pedrotti's Ranch, 13715 FM 1560 N, Helotes, TX 78023 | yes |
| Description, 2 to 4 short sentences | | yes |
| Image, 16:9, at least 1500 px wide | | yes, or reuse the last one |
| Category | RISEYTH (youth), Special Events, or none | ask |
| Registration link | `https://risechurchtx2018.churchcenter.com/registrations/events/<id>` | if any |
| Ticket | from rise-site-request-intake | yes |

Multiple service times: the creative director decides. Default is **one event** with the earliest
start, all times listed in the description, so the homepage strip shows it once.

## Add an event (Claude in Chrome, the creative director logged in)

1. Open https://risechurchtx.squarespace.com/config/pages, click **Events** in the
   Pages panel. The events list opens.
2. Find last year's version first (search the list, for example "Christmas"). If one
   exists, use its **...** menu > **Duplicate**, then edit the copy. This keeps the
   layout. Otherwise click **+** (Add event).
3. **Content tab:** title; start date and time; end date and time; location
   (address fields, map pin). Body: description text, then a Button block
   "Register" with the Church Center link if there is one.
4. **Options tab:** thumbnail image (upload, then set focal point), categories
   (add RISEYTH or Special Events from the existing list; do not invent new ones
   without asking), excerpt (one sentence; this is what the homepage strip shows).
5. **URL slug:** short and dated, for example `christmas-eve-2026`. Never reuse a
   past year's slug.
6. Set status to **Draft** and **Save**. Do not publish yet.
7. Open the draft preview, run the QA below, screenshot it into the ticket. When
   the creative director is happy, set status to **Published** and **Save**.

## Edit or cancel

- Edit: open the event, change only the requested fields, Save. Copy the old values
  into the ticket first.
- Cancel: prefer prefixing the title "Canceled:" and updating the description until
  the date passes, so people who saw it are told. Remove from view by setting the
  event to **Draft**. Never delete (deleting is an escalation to the site admin).

## Guardrails

- Never delete an event or the Events collection (golden rule 2).
- Check the time zone: the editor shows times in the site time zone. TODO: confirm
  Settings > Language & Region time zone is America/Chicago before the first add.
- No em dashes in title, excerpt or description.
- A registration link must be opened and must load a live Church Center page (not
  404). `/teamnight` once pointed at a dead registration.

## Verify (done means all PASS)

| Check | How |
|---|---|
| Event page loads | open `https://www.risechurchtx.com/events/<slug>`, 200, title, date, time correct |
| Time is Central | page time matches the request |
| Image shows, not cropped badly | desktop and 390 px |
| Register button works | click it, Church Center page loads |
| Listed | appears on `/events` |
| Homepage | if it is among the next 3 upcoming, it shows under "Coming up" on `/` with the right date |
| QA | rise-site-qa on `/events/<slug>` and `/` |

URLs, field names and known events: `references/events-reference.md`.
