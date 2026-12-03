# risechurchtx.com page system: page spec + component builder

Approved 2026-11-25: approach A from `ops/website-strategy/2026-11-25-page-system-audit.md`, a YAML page spec and a
Python component builder, with the checker shipped first.

**Phase 1 (this document plus the linter):** design, the tag manifest and `qa/lint_page.py`, run on all 17 live pages.
It is read-only for the live site and for every builder.
**Phase 2:** `pages/components.py`, the spec loader, `site_footer()` with a per-page closing, and the Christmas page
rebuilt as the first spec. Phase 2 begins once the other agents' edits to `home/build.py` and the site header have landed.

| Phase 1 file | What it is |
|---|---|
| `docs/page-system-design.md` | this spec |
| `qa/lint_page.py` | the checker (stdlib Python; drives its own headless Chrome over CDP) |
| `qa/lint_metrics.js` | the in-page measurement it runs |
| `qa/pages.json` | the 17 live pages and each page's topic |
| `assets/tags.json` | the asset tag manifest (section 6) |
| `final-qa/lint/2026-11-25-baseline.{md,json}` | the baseline scorecard |

## 1. Problem

The site has four page systems (audit, Verdict). Sage-copied code pages are consistent. Native pages, the Making Change
microsite and the hand-written Christmas builder are not. The audit traced most of what "looks off" to two causes:

1. There is no component contract. Christmas invented 40 lines of CSS, three photo radii and a 9-photo grid that
   puts portrait photos into landscape tiles.
2. The closing CTA is hard-coded. Every code page ends on `rise-lobby-hug.jpg`, and 12 of 13 end on "See you
   Sunday", including youth (Sunday nights) and help (a crisis page).

Goal: when the team makes the next page with Claude, it comes out consistent by construction. The builder
refuses inputs the system does not allow, and the lint proves the live result.

## 2. Principles

- **A page is data.** Each page is one `page.yaml`. Components hold all markup, CSS, spacing, radius and type, so a page
  author never writes CSS.
- **Components validate their inputs.** A slot declares the image ratios it accepts. The build checks each photo's
  ratio, topic and `contains` from the tag manifest and refuses a bad input, before anyone looks at a screenshot.
- **One pipeline.** Components render the sage classes already in `pages/_src/site.css`. Output goes through the
  existing `build_page.clean()`, `home.house()`, `build_page.injection()` and `check()`. Same `inject.html`, same
  publisher, same Page Header Code Injection.
- **The lint is the gate, and it runs live.** The same rules run on the built preview (phase 2) and on the live URL
  (phase 1, now). A FAIL blocks; a WARN goes in the ticket.
- **An escape hatch, still linted.** The `html` component takes raw markup for the case nothing covers. It still has
  to pass the lint, and review flags it.

## 3. Tokens (one place: `pages/components.py`, mirrored in `qa/lint_page.py`)

Measured on the live code pages at 1440 and 390 on 2026-11-25. The sage ladder is already consistent there.

| Token | Value | Notes |
|---|---|---|
| Content width | `max-w-7xl px-5 sm:px-8` (80rem, edge x=112 at 1440, x=20 at 390) | spacing review rule 5 |
| Photo radius | **8px** (`rounded-lg`; `--radius-3xl` is also 8px in the shipped CSS) | closing photo 0 (full rectangle, review round 3); full-bleed backgrounds 0 |
| Card radius | 8px | crimson, navy, ink cards |
| Pill | 999px | buttons, chips |
| Button | 44px pill, `btn-primary` + `btn-ghost` (bands: `btn-light`, `btn-dark`), at most 2 per group | native 65px pills are off-token |
| Hero spacing | `pt-16 pb-14 sm:pt-24 sm:pb-20` = 64/56 phone, 96/80 desktop | spacing review |
| Block spacing | `pb-14 sm:pb-20` = 0/56 phone, 0/80 desktop (same background as the block above: no top padding) | the build forbids `pb-20` without `pb-14` |
| Band spacing | `py-16 sm:py-24` = 64 phone, 96 desktop | one band minimum when the page is over 2.5 viewports at 1440 |
| Strip spacing | `py-6`, `py-12 sm:py-16` | info and CTA strips |
| Tight block | 48 or 56 desktop (`pb-12`, `pb-14` with no `sm:` step) | task pages (help, contact) and schedule cards only |
| H1 | text hero **136px** desktop / 40px phone (`text-[clamp(2.5rem,9.5vw,8.5rem)]`); photo/keyart hero **89px** / 40px (`lg:text-[clamp(3rem,6.2vw,6.5rem)]`) | display, wdth 80 |
| H2 full-width section | **72px** desktop / 38.4px phone (`text-[clamp(2.4rem,6vw,4.5rem)]`), **no eyebrow** | |
| H2 split row | **48px** desktop / 30px phone (`text-3xl sm:text-5xl`), **always with an eyebrow** | the unstated sage rule the audit found (C9), now stated |
| Card label | `text-sm font-bold` (14px); use `<p>`, not `<h2>`, in new components | |
| Eyebrow | 13px, 0.16em tracking, crimson text, uppercase | split rows and heroes only |
| Body | `text-lg text-mist/85` (18px) lead; `text-mist/80` 16px body | |
| Image slots | **landscape 3:2**, **portrait 3:4**, **wide 16:9** (key art, video only) | almost every site photo is 3:2 (`assets/`, `christmas-2026/photos/`), so 3:2 slots crop 0%; 2:3 portraits lose 11% in 3:4 |
| Crop limit | 15% of any photo (FAIL above); 0% on art with baked-in text | lint L1 |

Ratio rule: a slot accepts a photo whose native ratio is within 15% crop of the slot ratio. For 3:2 that is about
1.28 to 1.76; for 3:4, 0.64 to 0.88. For 16:9 it means key art only, never cropped. The build reads `w`/`h` from the
manifest and refuses a mismatch.

## 4. Component library (13 components)

Every component renders sage classes, takes only the inputs listed and validates them. "Photo" always means a
manifest name: the build resolves the URL from `assets/urls.json` (or a page's `photo-urls.json`) and the tags from
`assets/tags.json`. Spacing follows the tokens above: a hero takes hero spacing, a band takes band spacing, everything
else takes block spacing.

### 4.1 `hero.text`
- **Purpose:** the page has no strong photo of its subject (kids, youth, give, help, contact, watch).
- **Required:** `h1`, `lead`, `buttons` (1 to 2; the first is primary).
- **Optional:** `eyebrow`, `chips` (up to 3: `{icon: cal|pin|heart|clock, text, href?}`; this is the home `.hx-dir` chip, one implementation), `note` (one small line under the buttons).
- **Images:** none. **Radius:** n/a. **Spacing:** hero. **Type:** eyebrow 13 / H1 136 / lead 18.

### 4.2 `hero.photo`
- **Purpose:** a landscape photo of the page's subject exists (visit, groups, next-steps, about, missions).
- **Required:** `h1`, `lead`, `buttons` (1 to 2), `photo`.
- **Optional:** `eyebrow`, `chips` (up to 3).
- **Images:** 3:2, shown 3:2 at every width (this replaces the 4:5-capped-to-5:4 slot, which crops a 3:2 photo 17% to 50%). The photo topic must include the page topic.
- **Radius:** 8. **Spacing:** hero. **Type:** eyebrow 13 / H1 89 / lead 18.

### 4.3 `hero.keyart`
- **Purpose:** an event or series with approved key art.
- **Required:** `art` (16:9, `has_text` tagged), `h1`, `chips` (1 to 3).
- **Optional:** `eyebrow`, `lead`, `buttons` (up to 2), `art_phone` (a 4:5 or 1:1 web variant with larger text, used under 640px through `<picture>`).
- **Images:** 16:9 at native ratio, full content width, never cropped (`object-fit` none, height auto). The art sits **above** the H1 and chips, never beside them (audit C1). The H1 must not restate the art's title: the build compares `h1` with the tag `text` and refuses when half or more of the H1's words are in it **and** the layout is side by side. The smallest baked text must render at 12px or more at 1440 and 10px or more at 390. If the art fails that on phones, an `art_phone` is required.
- **Radius:** 8. **Spacing:** hero. **Type:** H1 89 / lead 18.
- A fact shown in the chips does not also appear in a `facts` block on the same page.

### 4.4 `facts`
- **Purpose:** 2 to 3 hard facts (when, where, cost) or one schedule card.
- **Required:** `items` (2 to 3): `{label, value, line?, rows?: [[label, value], ...], link?: {text, href}}`.
- **Optional:** none.
- **Images:** none. **Radius:** 8 (cards). **Spacing:** block (`pb-14`; tight is allowed here).
- **Card colours:** crimson, navy, ink, in that order. **Type:** label 14 bold / value `display` 36 to 48 / line 16.
- **Rule:** at most twice in the first 1.5 viewports per fact (lint L11). Chips or cards, not both.

### 4.5 `list`
- **Purpose:** "What to expect" style points.
- **Required:** `h2`, `items` (2 to 8: `{title, text}`).
- **Optional:** `lead`.
- **Images:** none. **Radius:** n/a. **Spacing:** block. **Type:** H2 72, no eyebrow / item title 18 extrabold / text 16. Two columns at `md` and up; an odd last item spans both.

### 4.6 `split` (variant `split.portrait`)
- **Purpose:** one idea and one photo.
- **Required:** `eyebrow`, `h2`, `body`, `photo`.
- **Optional:** `buttons` (up to 2), `side: left|right` (default: alternates down the page), `bullets`.
- **Images:** `split` takes 3:2 landscape. `split.portrait` takes 3:4 (2:3 and 4:5 photos fit within 15%) and narrows the photo column to 5 of 12 so it does not set the section height (spacing review rule 3).
- **Radius:** 8. **Spacing:** block. **Type:** eyebrow 13 / H2 48 / body 18.

### 4.7 `steps`
- **Purpose:** a numbered path (next-steps, "what a night looks like").
- **Required:** `h2`, `items` (2 to 6: `{title, text, link?}`).
- **Optional:** `lead`, `photo` per item (3:2).
- **Radius:** 8 on photos. **Spacing:** block, rows at `py-14 sm:py-16`. **Type:** H2 72, no eyebrow / number display 48 crimson / title 20.

### 4.8 `gallery`
- **Purpose:** an event recap.
- **Required:** `h2`, `photos` (3 to 5; the first is the lead).
- **Optional:** `lead`.
- **Images:** all 3:2. The lead spans 2 columns and 2 rows on desktop and runs full width on phones; tiles are 3:2. On phones it is lead + 4 in a 2-up grid. No photo may appear elsewhere on the page or inside a graphic on the page (lint L2, through `contains`).
- **Radius:** 8. **Spacing:** block. **Type:** H2 72, no eyebrow.

### 4.9 `share`
- **Purpose:** downloadable invite graphics.
- **Required:** `h2`, `body`, `graphics` (1 to 3: `{file, label}`, where the label names the format: "Download square (1080x1080)").
- **Optional:** none.
- **Images:** each at native ratio, **equal width** (never equal height): about 320px each in a row on desktop, stacked full width on phones. Every graphic is tagged `role: share` and `set: <name>`. One logo position per set (rise-brand rule 3; checked by eye, see section 9).
- **Radius:** 8. **Spacing:** block, or inside a `band`. **Type:** H2 72 (48 inside a band), no eyebrow.

### 4.10 `faq`
- **Purpose:** questions.
- **Required:** `h2`, `items` (1 to 7: `{q, a}`).
- **Optional:** `lead`.
- **Markup:** `<details>` with a crimson `+`, as today.
- **Radius:** n/a. **Spacing:** block. **Type:** H2 72, no eyebrow / question 16 bold.

### 4.11 `band`
- **Purpose:** the one rhythm break, a callout.
- **Required:** `tone` (crimson, navy or bone), `h2`, and `body` or `child` (one nested `share`, `list` or `steps`).
- **Optional:** `eyebrow`, `buttons` (up to 2, `btn-light` / `btn-dark`), `photo` (3:2).
- **Radius:** 8 on photos. **Spacing:** band. **Type:** H2 48 with eyebrow, or 72 without.
- **Rule:** at least one band when the page is over 2.5 viewports at 1440 (lint L9).

### 4.12 `closing` (required on every page)
See section 5.

### 4.13 `html`
- **Purpose:** the escape hatch.
- **Required:** `markup`, `why` (one line, shown in the build output and the ticket).
- **Rules:** the page lint applies unchanged. The build prints `html section: <why>` so review sees it. Two or more `html`
  sections on one page means a component is missing: open a ticket to add it.

## 5. The closing CTA (required, per page)

Every page ends with the redesign footer's closing CTA, then the three-column footer. The closing is page data, not a
site default.

| Field | Required | Rule |
|---|---|---|
| `title` | yes | Display, `clamp(2.5rem,6vw,4.25rem)`. "See you Sunday" is allowed only on `topic: sunday` pages. |
| `line` | yes | One or two sentences. Times in house style (8a, 9:30a, 5p-6:30p). |
| `buttons` | yes, 1 to 2 | The primary label + href may appear at most twice on the page, closing included (lint L10). |
| `photo` | yes | Landscape. Its tags `topic` must include the page topic. It must not appear elsewhere on the page or inside a graphic on the page. `rise-lobby-hug.jpg` (`default_closing`) only on `topic: sunday`. |

The photo is 0 radius (full rectangle, review round 3). **The slot is 3:2 at every width** (2026-11-25,
decision 1 below), so a 3:2 photo crops 0%. The page-system closing marks itself `.rf-cta[data-slot=page-system]` and
the lint FAILs it over 15% like any photo. Pages still on the legacy `home.site_footer()` keep its 16:9 phone slot (16%
crop) until phase 3 migrates them; the lint reports that legacy slot as a WARN up to 25%.

`home.site_footer()` changes in phase 2 from parsing the sage footer to `site_footer(title, line, buttons, photo)`, with
every argument required. The sage pages pass their closing from their `page.yaml`. Until each page is migrated, a
`CLOSINGS` table in `build_page.py` supplies it. Proposed closings (copy to be sourced and approved per page, per the
README's sourcing rule):

| Page | Topic | Title (draft) | Photo (from tags) |
|---|---|---|---|
| home, planyourvisit, past-message-series | sunday | See you Sunday | `rise-lobby-hug.jpg` (home: pick a different values-card photo, lint L2) |
| risekids | kids | (sourced) | `rise-kids-worship.jpg` |
| youth | youth | See you Sunday night | `rise-youth.jpg` |
| groups | groups | (sourced) | `rise-group-table.jpg` (moves from the hero; hero needs another groups photo) |
| next-steps | next-steps | (sourced) | `rise-baptism.jpg` or `rise-new-family-dinner.jpg` |
| give | give | (sourced) | needs a give-topic photo (none tagged today) |
| about | about | (sourced) | `rise-grijalva-family.jpg` or `rise-next-steps-class.jpg` (not otherwise on the page) |
| missions | missions | (sourced) | `rise-serve-day-rally.jpg` |
| help | help | You don't have to do this alone | needs a help-topic photo; until then no photo is allowed only with an explicit `photo: none` and a WARN |
| contact | contact | (sourced) | `rise-new-here-desk.jpg` (tag `contact` after approval) |
| christmas-2026-preview | christmas-2026 | See you Christmas Eve | `rise-xmas25-124-family-photo-op.jpg` |

## 6. The YAML page spec

One file per page, `pages/<slug>/page.yaml`. It is the only thing a new page needs.
`python -I pages/build_spec.py <slug>` (phase 2) loads it, validates it against the component schemas, renders it and
runs the static lint.

### 6.1 Format

| Key | Required | Meaning |
|---|---|---|
| `slug` | yes | The live Squarespace slug. The build checks it is in `home.LINKS` values or is a new page listed in `qa/pages.json`. |
| `title` | yes | Page title (the publisher sets the SEO title in Squarespace). |
| `topic` | yes | One topic id. The closing photo and gallery photos must carry it in `assets/tags.json`. |
| `noindex` | no | true adds `<meta name="robots" content="noindex, nofollow">` (unlisted previews). |
| `photos` | no | A per-page URL file (for example `photo-urls.json`) merged over `assets/urls.json`. |
| `sections` | yes | An ordered list. Each item is one component name mapped to its inputs (section 4). |
| `closing` | yes | `title`, `line`, `buttons`, `photo` (section 5). |

Shared values: `href: maps` expands to the church's Google Maps URL, `href: /planyourvisit` must be a live slug, and an
external link sets `new_tab: true` (the build adds the screen-reader "(opens in a new tab)"). Buttons are
`{primary: <label>, href}` or `{ghost: <label>, href}`. Copy is plain text; the build escapes it and applies
`home.house()` (RISE caps, 8a times) and the em-dash gate.

### 6.2 Example: Christmas (`pages/christmas-2026/page.yaml`)

This is the phase 2 rebuild with audit fixes C1 to C13. It passes its own lint by construction:
- No photo repeats. 071 is inside the key art and 074 is inside the invite set, so neither appears as a photo.
- Every gallery photo is 3:2.
- Each fact appears twice above the fold (chips + art).
- "Plan your visit" is the primary button twice (hero + closing).
- There is one band, and the closing photo is topic-matched.

```yaml
slug: christmas-2026-preview
title: Christmas at RISE
topic: christmas-2026
noindex: true
photos: photo-urls.json
sections:
  - hero.keyart:
      art: christmas-2026-key-1920x1080.jpg
      art_phone: christmas-2026-key-phone-1080x1350.jpg   # phase 2: render from graphics/source.html with the info line at 56px+
      h1: Christmas Eve at RISE                          # the art sits above; the H1 does not sit beside its twin
      chips:
        - {icon: cal, text: "Thursday, Dec 24"}
        - {icon: pin, text: "Pedrotti's Ranch, Helotes", href: maps}
        - {icon: heart, text: "Free, all ages"}
      lead: >-
        Join us for a Christmas Eve service. Each service includes inspiring music, a message from Pastor Aaron,
        Christmas photo ops and a special candlelight moment for the entire family.
      buttons:
        - {primary: Plan your visit, href: /planyourvisit}
        - {ghost: Get directions, href: maps}
  - list:
      h2: What to expect
      items:
        - {title: Inspiring music, text: Christmas carols and worship led by the RISE band.}
        - {title: A message from Pastor Aaron, text: The Christmas story and what it means for you and your family.}
        - {title: Christmas photo ops, text: Grab a photo with your family before or after the service.}
        - {title: Candlelight moment, text: We light candles together and sing carols like Silent Night.}
        - {title: Made for the whole family, text: "Every Christmas Eve service is family friendly for all ages, and completely free."}
  - split.portrait:
      eyebrow: The candlelight moment
      h2: Silent night, holy night
      body: >-
        During this moment in the service, our ushers help you light the candle you received on your way in, while we
        sing Christmas carols like Silent Night. As a family, it is a moment to remember the nativity story, the birth
        of Jesus, and God's love for us.
      photo: rise-xmas25-070-candlelight-pass.jpg        # 2:3 in the 3:4 slot = 11% crop
      side: left
  - gallery:
      h2: Last Christmas Eve
      lead: Photos from Christmas Eve 2025 at RISE.
      photos:                                            # all 3:2, none used elsewhere or inside a graphic
        - rise-xmas25-142-worship-congregation.jpg
        - rise-xmas25-063-message-fireside.jpg
        - rise-xmas25-207-worship-silhouettes.jpg
        - rise-xmas25-090-cocoa-table.jpg
        - rise-xmas25-089-couple-tree.jpg
  - band:
      tone: navy
      child:
        share:
          h2: Invite someone
          body: >-
            Christmas Eve is the easiest night of the year to bring a friend. Download these images to invite your
            friends and family.
          graphics:
            - {file: christmas-2026-square-1080x1080.jpg, label: "Download square (1080x1080)"}
            - {file: christmas-2026-story-1080x1920.jpg, label: "Download story (1080x1920)"}
  - faq:
      h2: Questions
      items:
        - {q: When and where is it?, a: "Christmas Eve, Thursday, December 24, at Pedrotti's Ranch, 13715 FM 1560 N in Helotes. Service times are announced soon."}
        - {q: Do I need to register?, a: You do not need to register to attend our Christmas services. Each service is completely free.}
        - {q: Are all the services the same?, a: "Yes. All of our Christmas candlelight services feature the same music, worship and message."}
        - {q: Is childcare provided?, a: "No. For our Christmas Eve services we create a family-friendly service for all ages."}
        - {q: What happens in the candlelight moment?, a: Our ushers help you light the candle you received on your way in while we sing Christmas carols like Silent Night.}
closing:                                                 # "New to RISE?" merged in here (C12)
  title: See you Christmas Eve
  line: >-
    Thursday, Dec 24 at Pedrotti's Ranch, Helotes. Service times are announced soon. New to RISE? Plan Your Visit
    covers parking, RISE Kids and what a service is like.
  buttons:
    - {primary: Plan your visit, href: /planyourvisit}
    - {ghost: Meet Pastor Aaron, href: /about}
  photo: rise-xmas25-124-family-photo-op.jpg
```

Not covered by the spec, but tracked: C8 (one logo corner across key, square and story) is fixed in
`graphics/source.html`. C14 (footer column says "Sundays") is a footer label change in phase 2.

### 6.3 Example: /youth (`pages/youth/page.yaml`)

This replaces `youth_main()`'s string surgery on the sage page and `youth/additions.html`. The copy is today's live
copy. The closing changes from the Sunday-morning default to youth's own (audit rank 6). The page is 3,433px at 1440,
so "For parents" becomes the navy band.

```yaml
slug: youth
title: RISE Youth
topic: youth
sections:
  - hero.text:
      h1: RISE Youth
      lead: >-
        Reaching students, building lives. A welcoming space for 6th to 12th graders to discover the real Jesus, with a
        Sunday night service, small groups and hangouts.
      buttons:
        - {primary: Plan your first Sunday night, href: "https://risechurchtx2018.churchcenter.com/people/forms/746789", new_tab: true}
        - {ghost: Follow @riseyouthtx, href: "https://www.instagram.com/riseyouthtx/", new_tab: true, icon: instagram}
  - facts:
      items:
        - label: Sunday nights
          value: Service 5p
          rows: [[Check-in, 4:30p], [Service, 5p], [Service ends, 6:30p], [Parent pick-up, 6:30p-7p]]
        - label: Location
          value: Pedrotti's Ranch, Lone Oak Building
          line: 13715 FM 1560 N, Helotes, TX 78023. Students in 6th to 12th grade.
          link: {text: Get directions, href: maps}
  - steps:
      h2: What a night looks like
      items:
        - {title: Meet the team, text: Find the New Student Team at the red tent by the front entrance. A volunteer gets your student settled in.}
        - {title: Make friends, text: That same leader introduces them to students their age and hangs out with them during service.}
        - {title: "Games, a message, small groups", text: "Every service has games, a message about the real Jesus, and small groups."}
        - {title: Hang out after, text: Students stick around to connect after service. Parent pick-up is 6:30p-7p.}
  - band:
      tone: navy
      eyebrow: For parents
      h2: We're in this with you
      body: Our goal is to partner with you in helping your student become more like Jesus.
      bullets:
        - "First time? Fill out the new student connection card and we'll be looking for you."
        - "Questions: email youth@risechurchtx.com."
        - "This week: follow @riseyouthtx on Instagram."
      buttons:
        - {light: New student connection card, href: "https://risechurchtx2018.churchcenter.com/people/forms/746789", new_tab: true}
  - faq:
      h2: First night questions
      items:
        - {q: Where is it?, a: "Pedrotti's Ranch, in the Lone Oak Building."}
        - {q: Where do I park?, a: Our parking team will guide you to a spot directly in front of the entrance.}
        - {q: Can I just drop off my student?, a: "Yes. You're also welcome to come up and meet the team before your student heads into service."}
        - {q: Where do we find the team the first time?, a: The New Student Team is at the red tent by the front entrance. Have your student walk through the walkway and a team member will get them connected.}
        - {q: What grades is RISE Youth for?, a: 6th through 12th grade.}
        - {q: What happens the first night?, a: Drop off at the New Student table. A volunteer introduces your student to students their age and hangs out with them during service.}
        - {q: When do I pick up?, a: "Service ends at 6:30p. Pick-up is 6:30p-7p; students hang out and connect until you arrive."}
closing:
  title: See you Sunday night
  line: Check-in 4:30p, service 5p at Pedrotti's Ranch, Lone Oak Building. Students in 6th to 12th grade.
  buttons:
    - {primary: Plan your first Sunday night, href: "https://risechurchtx2018.churchcenter.com/people/forms/746789", new_tab: true}
    - {ghost: Get directions, href: maps}
  photo: rise-youth.jpg
```

The parents band's connection-card button goes to the same Church Center form as the hero (746789). That is checked
against today's `youth/inject.html`, where it is a text link.

## 7. Asset tagging scheme (`assets/tags.json`)

`assets/urls.json` stays `name: url`, because `home/build.py` and `build_page.py` read it as strings. Tags live beside
it, keyed by the uploaded file name (the last segment of its Squarespace URL, lowercased).

| Field | Type | Meaning | Used by |
|---|---|---|---|
| `kind` | photo, graphic, logo, video | what it is | build, lint |
| `topic` | list | the page topics it may close or lead (`sunday`, `kids`, `youth`, `christmas-2026` ...) | L3, build closing check |
| `subject` | list | what is in the frame (people, place, moment: `candles`, `crowd`, `pastor`) | photo picking in `rise-site-new-page` |
| `w`, `h` | int | native size (phase 2; recorded at upload) | build ratio check (the lint reads natural size live) |
| `contains` | list | for a graphic or video: every photo or artwork inside it. Ids are file names or `photo:<id>` / `art:<id>` for sources that exist only inside graphics | L2: a graphic counts as a use of each |
| `set` | string | graphics that are one artwork in several formats (square + story); a set counts as one use | L2 |
| `role` | `share` | download previews; checked for preview width instead of baked-text size | L5 |
| `has_text` | bool | baked-in words: never cropped (0% crop allowed) | L1, L14 |
| `text` | string | those words | L14 (H1 beside its twin), L11 (facts) |
| `min_text_px` | int | smallest baked-in font size at native width | L5 (rendered size at 1440/390) |
| `default_closing` | bool | the site-wide closing photo, only on `topic: sunday` | L3 |

Video keys are `yt:<id>` (lowercased). A tagged video counts as the art its poster shows: `/forward` shows the Forward
key art in the banner and again as the video poster. Photos used inside a graphic are listed in `contains`, which
is how the lint sees that `christmas-2026-key` contains photo 071 (the candlelight split photo) and the invite set
contains 074 (the gallery lead). A filename check cannot see either.

**At upload** (the `rise-site-images` skill, phase 2 change): every new file gets its `tags.json` entry in the same
commit as its `urls.json` line: `kind`, `topic`, `subject`, `w`, `h`, plus `contains`/`has_text`/`text`/`min_text_px`
for graphics. The rendering script for a graphic (`graphics/render.py`) already knows its source photo and font
sizes, so it writes those fields itself.

## 8. Builder: how a spec becomes a Squarespace injection

Same pipeline as `christmas-2026/build.py` and `build_page.build()`. Only the markup source changes.

1. `build_spec.py <slug>` loads `page.yaml`, validates each section against its component schema and fails on an
   unknown key, a missing required input, more items than allowed, or an internal link not in `home.LINKS` /
   `ANCHOR_LINKS` / `LIVE_EVENTS`.
2. **Static lint, before rendering:**
   - slot ratio vs tags `w`/`h` (crop over 15%; any crop on `has_text`);
   - repeats through `contains` and `set`;
   - closing photo topic;
   - H1 vs hero art `text`;
   - fact repetition across chips, `facts` and art `text`;
   - primary CTA count;
   - band present when the section count suggests a long page.

   Any FAIL stops the build with the field to change.
3. `components.py` renders each section to sage-class markup with the tokens from section 3. The CSS the sage sheet
   lacks (chips, gallery grid, share row, portrait split) is one `COMPONENT_CSS` string, written once and shared.
   No page-level CSS.
4. `home.site_footer(title, line, buttons, photo)` renders the closing and footer.
5. Wrap: `build_page.clean(markup, slug)` (images to Squarespace URLs or `{{rise-asset:}}` tokens, live slugs, Maps URL),
   then `home.house()` (RISE caps, 8a times), then `build_page.injection(page_css(css, slug) + COMPONENT_CSS, markup, slug)`.
   That keeps the hidden native sections, the crawlable literal HTML, the move-into-place script and `EVENTS_JS`.
   `noindex` adds the robots meta. `check()` runs unchanged (em dash, relative images, live slugs, external links,
   unknown classes). Give pages still go through `give_links()`.
6. Writes `pages/<slug>/inject.html` and `preview.html`, and updates `needs-upload.txt`. The publisher pastes
   `inject.html` into that page's Page Header Code Injection, exactly as today. Nobody logs in from a build session.
7. After publishing: `python -I qa/lint_page.py <slug>` against the live URL. PASS or WARN only; the output goes in the ticket.

## 9. The lint (shipped in phase 1)

```
python -I qa/lint_page.py --all | <slug ...> | <url> [--topic t] [--out dir] [--name base] [--jobs N] [--widths 1440,390] [--raw]
```

- Runs on live URLs in its **own** headless Chrome per job (`--headless=new`, temp `--user-data-dir`, random CDP port,
  never port 9222 or the site admin's browser).
- Each Chrome is killed with its child processes (`taskkill /T /F`) when its job ends, on error and at exit, and the
  temp profile is deleted.
- Python stdlib only (hand-rolled CDP websocket), so `python -I` works on any machine with Chrome.
- Writes `<out>/<name>.md` (scorecard) and `.json`. Exit code: 1 when any page FAILs, 2 on a run error, 0 otherwise.

| ID | Check | Measured how | Severity |
|---|---|---|---|
| L1 | Image crop | per `<img>` and CSS background: `object-fit` crop (`1 - min(rb/rn, rn/rb)`) times the share clipped by `overflow:hidden` ancestors (scrollers excluded); YouTube 4:3 thumbnails measured as 16:9 | FAIL over 15%; FAIL over 2% on `has_text` art; closing photo in the 16:9 phone slot WARN up to 25% |
| L2 | Repeated photo | rendered image names expanded through `contains`, sets counted once, video posters included | FAIL (WARN for `allow_repeat` in `qa/pages.json`) |
| L3 | Closing CTA | `.rise-footer .rf-cta` (shadow roots included): present, title and photo not the site default off `topic: sunday`, photo topic matches | FAIL |
| L4 | Footer | native `#footer-sections` visible, alone or beside the redesign footer | FAIL |
| L5 | Baked text legible | `min_text_px` x rendered width / native width; share previews at least 280px (1440) / 300px (390) wide | FAIL |
| L6 | Section spacing | effective top/bottom padding of each top-level block (own + single-child wrapper chain) | WARN off {0,24,48,56,64,80,96} at 1440, {0,24,48,56,64} at 390 |
| L7 | Type scale | H1, section H2 (24px+), eyebrow size and tracking vs section 3; split-row H2 has an eyebrow, 72px H2 has none | WARN |
| L8 | Corner radius | photo wrapper and card radii (pills, full-bleed and the closing photo exempt) | WARN off 8px |
| L9 | Rhythm | page over 2.5 viewports at 1440 and no block with its own background | WARN |
| L10 | Repetition | a primary label + href more than twice; a heading repeated or restated | WARN |
| L11 | Fact repetition | dates and the venue in the first 1.5 viewports, live text plus `text` of art up there | WARN over 2 |
| L12 | Sideways scroll | `scrollWidth > innerWidth` | FAIL |
| L13 | Copy rules | visible text (as rendered, shadow roots included): em dash; "a.m."/"p.m."/"am"/"pm"; "Rise" as the name not in caps ("Rise up" allowed); "Test site", `{{rise-asset:`, "rise-site-sage" | FAIL |
| L14 | Hero art repeats H1 | `has_text` art and the H1 side by side (vertical overlap) sharing half the H1's words | FAIL |
| L15 | Button size | `.btn` and native Squarespace buttons outside 40 to 48px tall | WARN |

**Not automated** (left to rise-site-qa by eye):
- the logo corner across a share set (C8);
- whether a photo's subject suits the page beyond its tags;
- the home "Catch up on Sunday" video panel rendering empty in headless capture (audit rank 11, unverified; the embed is cross-origin);
- copy quality and sourcing;
- events-list design parity with sage (rank 3 is caught only as crop and button size).

## 10. Migration order

| # | Work | Fixes | Depends on |
|---|---|---|---|
| 1 | `site_footer(title, line, buttons, photo)`, every argument required; a `CLOSINGS` table in `build_page.py` for the 12 sage pages; youth and help closings first | L3 on 14 pages, rank 1 and 6, C13 | the agent editing `home/build.py` finishing; the site admin's photo picks for give, help |
| 2 | Lint baseline into the ticket (done: `final-qa/lint/2026-11-25-baseline.md`) | | |
| 3 | `components.py` + `build_spec.py` + `COMPONENT_CSS`; Christmas as the first spec, diffed against today's page; the a reference church research feeds its layout | Christmas C1 to C13 | 1 |
| 4 | Christmas `art_phone` render and logo position in `graphics/source.html` | L5, C8 | 3 |
| 5 | Port the hand-patched sage pages: youth (drops `youth_main()`), then visit, next-steps, about, missions (hero photo slot 3:2 fixes the 47% to 50% crops) | L1 on 4 pages | 3 |
| 6 | Home: path cards to 3:2 or portrait photos, values card off the lobby hug, series art `contain` | L1, L2 on home | 3 (home stays on `home/build.py`, but uses the component tokens) |
| 7 | Remaining sage pages (kids, groups, give, help, contact, past-message-series) as specs | L6/L7 tidy | 5 |
| 8 | `rise-site-new-page` skill live; the creative director's first real page | | 3, 7 |
| 9 | Escalation: redesign footer on native pages (events, forward, new) through RISE-THEME/header code; events list theme (contain-fit art, 44px buttons) | L4, L1, L15 on native pages | the site admin (site-wide code) |
| 10 | `/new` and `/forward` rebuilt as specs (high-traffic native pages) | L2, L3, L10, L14 | 9 |

## 11. Plug-in to the creative director's skills (`rise-creative/plugins/rise-site/`)

Described here. They are written in phase 2, once the builder exists, so no skill points at a command that does not run yet.

**New skill `skills/rise-site-new-page/`** (`SKILL.md` + `references/components.md` = section 4 of this spec +
`references/page-yaml.md` = section 6):
1. Intake through `rise-site-request-intake`: topic, slug, unlisted or not, the one action, the facts (sourced).
2. Pick components from the library table (hero type by what art exists; one band when the page is long; closing
   always).
3. Pick photos by `topic` and `subject` from `assets/tags.json`. Each must fit its slot's ratio, appear only once, and
   not be inside a graphic already on the page. Upload anything new through `rise-site-images` with tags.
4. Write `pages/<slug>/page.yaml`. Build: `python -I pages/build_spec.py <slug>` (static lint, then `inject.html`).
5. QA the preview: `python -I qa/lint_page.py <preview url or file>` plus `pages/qa.py`.
6. Hand `inject.html` to the publisher, then lint the live URL and paste the scorecard into the ticket.
7. Guardrails: never edit `components.py` tokens from a page request (that is a system change, escalate). A second
   `html` section means a missing component (ticket it). No page-level CSS.

**Router row** in `skills/rise-site/SKILL.md` Step 2:
`| A new page (seasonal, event, ministry landing) or rebuilding a page | rise-site-new-page |`

**QA step** in `skills/rise-site-qa/SKILL.md`, check 12:
`| 12 | Page lint | python -I qa/lint_page.py <slug or url> | no FAIL; WARNs listed in the ticket with a reason |`.
Check 10 (one footer) and check 11 (em dashes) point to L4 and L13.

**Images step** in `skills/rise-site-images/SKILL.md` "Record it": add the `assets/tags.json` entry (section 7) in the
same commit as `urls.json`. `references/images-reference.md` gains the slot ratio table (3:2, 3:4, 16:9) and the
`contains` rule for graphics.

**Fix while there:** `skills/rise-site/SKILL.md` golden rule 7 still says `8:00, 9:30 & 11:15 a.m.`. House style
since round 3 is `8a, 9:30a & 11:15a`, and the lint FAILs "a.m.", so the skill must change with the skill work.

## 12. Decisions for the site admin

1. **Phone closing slot: DECIDED 3:2** (2026-11-25). Built into the page-system closing; the legacy
   `site_footer()` 16:9 slot changes when each page migrates (phase 3).
2. **Topic strictness:** "See you Sunday" + lobby hug is allowed only on `topic: sunday` (home, planyourvisit,
   past-message-series). About and contact could reasonably count as Sunday pages. Say so and their topic in
   `qa/pages.json` becomes `sunday`.
3. **Photos to source:** give and help have no topic photo. Help may close without a photo (crisis page) if you
   prefer.

## 13. Baseline (2026-11-25)

`final-qa/lint/2026-11-25-baseline.md`: 17 live pages, measured with the lint above.
Summary and the gaps against the audit are in that file and in the phase 1 report.

## 14. Phase 2 as built (2026-11-25)

Christmas is the first page built from a spec. Live at `/christmas-2026-preview` (unlisted, noindex); lint PASS.

| File | What it is |
|---|---|
| `pages/components.py` | the components, tokens, themes, `COMPONENT_CSS` and the page-system `closing()` (it renders the closing and the three-column footer itself; it does not call `home.site_footer()`) |
| `pages/build_spec.py` | `python -I pages/build_spec.py <folder-or-slug> [--draft]`: validate, static lint, render, `clean()`, `house()`, `injection()`, `check()`; writes `inject.html` + `preview.html` |
| `pages/christmas-2026/page.yaml` | the Christmas spec |

Changes against sections 4 to 6, all made while building Christmas:

- **Themes and tones.** `page.yaml` takes `theme` (`rise`, or an event palette such as `witness`, taken from the
  church's own art) and each section a `tone`. Adjacent sections must differ in tone (the reference churches both
  alternate every section); a toned section takes band spacing. This replaces "one band minimum" as the rhythm rule.
  A theme may add one display face for H1/H2 (nativity: Cormorant Garamond and Great Vibes, the art's faces); sizes
  stay on the ladder. Since 2026-11-28 `witness` is the WITNESS Advent series theme: the rise tones and type with the
  series accent gold #F3D27A (a series page takes the site's look plus one accent).
- **New components.** `hero.plate` (a text-free 16:9 art plate, never cropped, live text over it from 1100px and under
  it below: the 7 Hills / a reference church event hero; `has_text` art is refused), `ticket` (one when/where card: date stub,
  time chips, place + Open in Maps, up to 2 chips; replaces hero chips + fact cards), `invite` (text a friend:
  ready-made message, `sms:?&body=` link, Copy text with a Copied confirmation and a fallback, plus the share graphics at
  equal width, stacked on phones; labels must name the format).
- **`hero.keyart` as built** (the creative director's final art, 2026-11-25): the titled art full-bleed at native 16:9 on every
  width (it fills 390px on phones so the smallest baked text, tagged `min_text_px`, renders at 10px or more), then a
  centred text block under it. The art carries the title, so the H1 is visually hidden (`sr-only`, still on the
  ladder sizes) unless `h1_visible: true`; it never sits beside the art (L14).
- **Theme `nativity`** (from the creative director's art): navy-charcoal gradient bands with the site's film grain (the same SVG
  noise as `site/native-theme.css`), a warm parchment band, gold accents (eyebrows, chips, rules, primary buttons),
  cream text, one deep-red accent (the ticket stub). Script H2s and closing title in Great Vibes; serif (Cormorant
  Garamond) for the date and the gold spaced small-caps eyebrow, the art's "COME AND SEE." style.
- **Page values.** A top-level `times:` list is the one place service times live; copy uses `{times}`
  ("3p, 4:15p & 5:30p") and `{url}` (the page URL), and the ticket reads the same list through a YAML anchor.
- **Tags.** `w`, `h` and `alt` per asset; a `set` may include a text-free plate of the same artwork (the hero
  background counts with the square and story as one use).
- **Closing.** 3:2 photo at every width; optional `note` (the merged "New to RISE?" text) and `visit_label` (the footer's
  first column heading: "Sundays" on event pages, audit C14).

## 15. Site decisions for phase 3 (2026-11-25)

| Decision | Applies to |
|---|---|
| Closing line "We can't wait to see you!" (replaces "Come as you are.") | every page's closing `line` |
| Menu and footer label "Local & Global Outreach" | site header (`site/build_header.py`), footer explore list (done in the page-system closing) |
| RISE Kids runs at all three Sunday services, so "every service" is correct | Kids copy, visit page |
| Christmas livestream unconfirmed: leave it out | Christmas FAQ (no watch-online question) |
| Christmas Eve times 3p, 4:15p & 5:30p shown on the unlisted review page from the WITNESS art; the site admin confirms with the creative director | `christmas-2026/page.yaml` `times:` |

Phase 3 work: migrate the sage pages to specs (youth first, section 10 order), switch them to the page-system closing
(drops the legacy 16:9 slot and the WARN), apply the decisions above, and write `rise-site-new-page` (section 11).
