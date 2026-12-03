# Events reference

## URLs

| What | URL |
|---|---|
| Events list (public) | https://www.risechurchtx.com/events |
| Events JSON the homepage reads | https://www.risechurchtx.com/events?format=json (`upcoming[]`, first 3 used; fields `title`, `startDate`, `excerpt`, `fullUrl`) |
| Category filter | https://www.risechurchtx.com/events?category=RISEYTH |
| Editor | https://risechurchtx.squarespace.com/config/pages, then Events |
| Church Center registrations | https://risechurchtx2018.churchcenter.com/registrations |

## Categories seen live (2026-11-25)

| Category | Use |
|---|---|
| `RISEYTH` | Rise Youth events (example: "RISEYTH Glow Party", 2026-10-25) |
| `Special Events` | Church-wide special events |

TODO: export the full category list from the Events collection settings.

## How the homepage strip renders an event

From `home/build.py` (`EVENTS_JS`):
- `MON` + day number from `startDate`.
- "Weekday, Month Day, h:mm a.m./p.m." in `America/Chicago`.
- Excerpt with tags stripped, clamped to 2 lines.
- Links to the event's `fullUrl`.
- No upcoming events: "New events are posted soon. See the full calendar."

## Templates worth duplicating

| Event | Live URL | Notes |
|---|---|---|
| Christmas Eve 2025 | https://www.risechurchtx.com/events/christmaseve | Wed Dec 24, 3:00, 4:15, 5:30 p.m., Pedrotti's Ranch. "Christmas Eve at RISE", candlelight, photo ops. 2026 times: TODO, get from staff. |
| Serve Day 2026 | https://www.risechurchtx.com/events/serveday2026 | |
| Summer camp 2026 | https://www.risechurchtx.com/events/2026/camp | |
| Easter 2026 | https://www.risechurchtx.com/events/easteratrise | |

## Known gap (audit 2026-11-25)

No Christmas 2026 event exists. Upcoming events end at Giving Hope (Dec 5) and Monthly
Outreach (Dec 5). A `/christmas` redirect to the 2026 event is also wanted (see
rise-site-redirects).

## UI selectors (TODO: confirm in Claude in Chrome on first run)

- Pages panel item: text "Events".
- Add button: TODO.
- Item editor tabs: "Content", "Options" (7.1 event editor). TODO confirm labels.
- Status control: TODO (Published / Draft / Scheduled).
