# page.yaml format

One file per page: `pages/<folder>/page.yaml`.
Build: `python -I pages/build_spec.py <folder-or-slug>`.

## Top-level keys

| Key | Required | Meaning |
|---|---|---|
| `slug` | yes | the live Squarespace slug; must be a live slug or listed in `qa/pages.json` |
| `title` | yes | page title |
| `topic` | yes | one topic id; must match the page's topic in `qa/pages.json`; the closing photo must carry it in `assets/tags.json` |
| `theme` | no | `rise` (default), or an event palette (`nativity`) |
| `noindex` | no | `true` for unlisted previews (adds the robots noindex meta) |
| `photos` | no | a per-page URL file (for example `photo-urls.json`) merged over `assets/urls.json` |
| `times` | no | the one list of service times for the page; copy uses `{times}` |
| `values` | no | other `{name}` values for copy |
| `sections` | yes | ordered list; each item is one component name mapped to its inputs (`references/components.md`) |
| `closing` | yes | `title`, `line`, `buttons`, `photo` (+ `note`, `visit_label`) |

Anything else is refused. YAML tips: quote any value containing `?`, `:`, `#` or a
leading `{`/`[`; use `>-` for long paragraphs.

## Static lint (the build stops on any of these)

- unknown component or input, missing required input, too many items
- a photo whose native ratio needs more than 15% crop in its slot (0% on art with text)
- the same photo twice, counting what each graphic `contains` (a share `set` counts once)
- a closing photo not tagged with the page topic, the lobby hug or "See you Sunday" off a Sunday page
- a primary button label + href more than twice
- two adjacent sections in the same tone; a 5+ section page with no non-base tone
- an in-page link to an `id` the page does not have
- em dash, `a.m.`/`p.m.`, a pending image token, an internal link that is not a live slug
- on `/give`: Pushpay links that differ from the two approved URLs

## The closing

Every page ends with its own closing, then the site footer:

- `title`: "See you Sunday" only when `topic: sunday`. Youth uses "See you Sunday
  night"; an event uses its own ("See you Christmas Eve").
- `line`: the when/where in house style, ending **"We can't wait to see you!"**
- `photo`: 3:2, tagged with the page topic, not used anywhere else on the page.

## Example 1: /youth (a ministry page, rise theme)

```yaml
slug: youth
title: RISE Youth
topic: youth

sections:
  - hero.text:
      h1: RISE Youth
      lead: >-
        Reaching Students. Building Lives. A welcoming space for students in 6th to 12th grade to discover the real
        Jesus and take meaningful steps in their faith.
      buttons:
        - {primary: Plan your first Sunday night, href: "https://risechurchtx2018.churchcenter.com/people/forms/746789"}
        - {ghost: Follow @riseyouthtx, href: "https://www.instagram.com/riseyouthtx/", icon: instagram}

  - facts:
      tone: ink2
      items:
        - label: Sunday nights
          value: Service 5p
          rows: [[Check-in, 4:30p], [Service, 5p], [Service ends, 6:30p], [Parent pick-up, 6:30p-7p]]
        - label: Location
          value: Pedrotti's Ranch, Lone Oak Building
          style: place
          line: 13715 FM 1560 N, Helotes, TX 78023. Students in 6th to 12th grade.
          link: {text: Get directions, href: maps}

  - steps:
      h2: What a night looks like
      items:
        - {title: Meet the team, text: Find the New Student Team at the red tent by the front entrance. We will connect your student with one of our trained volunteers.}
        - {title: Make friends, text: That same leader introduces them to students their age and hangs out with them during service.}
        - {title: "Games, a message, small groups", text: "Our service includes games, a message, and small groups."}
        - {title: Hang out after, text: Students stick around to connect after service. Parent pick-up is 6:30p-7p.}

  - band:
      tone: navy
      eyebrow: For parents
      h2: Parent resources
      body: Our goal as a youth ministry is to partner with you in helping your students become more like Jesus!
      bullets:
        - "**First time?** Fill out the [new student connection card](https://risechurchtx2018.churchcenter.com/people/forms/746789)."
        - "**Questions:** email [youth@risechurchtx.com](mailto:youth@risechurchtx.com?subject=Rise%20Youth)."
        - "**This week:** follow [@riseyouthtx](https://www.instagram.com/riseyouthtx/) on Instagram."

  - faq:
      h2: First night questions
      items:
        - {q: "Where is it?", a: "Pedrotti's Ranch, in the Lone Oak Building."}
        - {q: "When do I pick up?", a: "Service ends at 6:30p. Parent pick-up is 6:30p-7p."}

closing:
  title: See you Sunday night
  line: "Check-in 4:30p, service 5p at Pedrotti's Ranch, Lone Oak Building. We can't wait to see you!"
  buttons:
    - {primary: Plan your first Sunday night, href: "https://risechurchtx2018.churchcenter.com/people/forms/746789"}
    - {ghost: Get directions, href: maps}
  photo: rise-youth.jpg
  visit_label: Sundays
```

(FAQ shortened here; the live spec has seven questions.)

## Example 2: /christmas-2026-preview (an event page, its own theme)

Abridged from `pages/christmas-2026/page.yaml`; read the full file before building an
event page.

```yaml
times: &times [3p, 4:15p, 5:30p]      # the one place the times live

slug: christmas-2026-preview
title: Christmas Eve at RISE
topic: christmas-2026
theme: nativity
noindex: true                         # unlisted review page
photos: photo-urls.json

sections:
  - hero.keyart:
      art: sydney-christmas-eve-come-and-see-1920x1080.jpg   # titled art; the H1 is visually hidden
      h1: Christmas Eve at RISE
      eyebrow: Come and see.
      lead: >-
        Join us for our Christmas Eve Celebration! Each service includes inspiring music, an uplifting message from
        Pastor Aaron, Christmas-themed photo ops, and a special candlelight moment for the entire family.
      buttons:
        - {primary: Plan your visit, href: /planyourvisit}

  - ticket:
      tone: parchment
      label: Christmas Eve
      date: Thursday, Dec 24
      times: *times
      place: Pedrotti's Ranch
      address: 13715 FM 1560 N, Helotes, TX 78023

  - split.portrait:
      eyebrow: Christmas Eve at RISE
      h2: A special candlelight moment
      body: >-
        During this special moment in service, our ushers help you light the candle you received on your way in.
      photo: rise-xmas25-074-candlelight-crowd.jpg   # 2:3 photo in the 3:4 slot: 11% crop
      side: left

  - invite:
      tone: dusk
      h2: Invite your friends and family
      body: Save the image below to invite your friends and family. It won't be the same without you!
      message: >-
        Hey! Join me for Christmas Eve at RISE Church on Thursday, Dec 24. Services are at {times} at Pedrotti's Ranch
        in Helotes. It won't be the same without you! {url}
      graphics:
        - {file: sydney-christmas-eve-come-and-see-times-1920x1080.jpg, label: "Download graphic (1920x1080)"}

closing:
  title: See you Christmas Eve
  line: "Thursday, Dec 24 at {times}, Pedrotti's Ranch, Helotes. We can't wait to see you!"
  buttons:
    - {primary: Plan your visit, href: /planyourvisit}
    - {ghost: Meet Pastor Aaron, href: /about}
  photo: rise-xmas25-124-family-photo-op.jpg
  visit_label: Sundays
```

Notes from building it: the key art carries the title, so the H1 never sits beside it;
the candle photo inside the key art is not used again as a photo; the share graphic is
tagged `role: share` with its format in the label; no "Free, all ages" chip.
