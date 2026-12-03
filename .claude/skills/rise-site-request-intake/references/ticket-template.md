# Website change ticket template

Copy this block into `YYYY-MM-DD-<slug>.md`.

```
# Website change: <short title>

Status: Intake | Waiting on requester | Ready | Escalated | Live | Done | Rolled back
Requested by: <name>, <date YYYY-MM-DD>, via <email | form | text | in person>
Needed live by: <YYYY-MM-DD HH:MM CT>     Take down after: <YYYY-MM-DD or "no">
Kind: Routine (the creative director approves) | Escalation (site admin)
Skill(s): rise-site-<...>
Page(s): <live URL> (<code | native>)
Where: Squarespace UI | repo build + paste

## The change
<what, exactly, in the requester's words, then in final published wording>

## Fields
| Field | Value | Source |
|---|---|---|
| | | requester / staff calendar / Church Center |

## Missing (asked <date>)
- [ ] <field>: <example answer>

## Before
<current live text, the copied code box or mapping list, or screenshot path>

## Preview
Desktop: <screenshot>   Phone 390: <screenshot>

## Approval
Routine: Approved by the creative director, <date time CT>
Escalation: sent to the site admin <date time CT>, his reply: "<exact words>"

## Publish log
<date time CT> <what was saved, where>

## QA
<rise-site-qa report, PASS/MISS per check>

## Closed
Requester told: <date>, live link: <url>
```

## Example request to ticket

Email: "Hey can we get Christmas Eve on the website? Same as last year."

- What: new event, Christmas Eve 2026, duplicated from `/events/christmaseve` (2025).
- Missing: 2026 service times (2025 was 3:00, 4:15, 5:30 p.m.), whether to add the
  `/christmas` short link, any registration, any new art.
- Skills: rise-site-events, rise-site-redirects, rise-site-qa. Kind: Routine.
