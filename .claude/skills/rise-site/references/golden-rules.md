# Golden rules, with the reason for each

| # | Rule | Why (what went wrong or could) |
|---|---|---|
| 1 | Never touch a Give link without click-testing it; never change one without the site admin. Expected: `https://pushpay.com/g/risechurchtx` (Give) and `https://pushpay.com/c/eeb5dc50f63743498ce7352361caac47/N32MT7AXP0FKn6KndVoZ9A` (FORWARD). | A wrong giving link costs real money and trust. The repo build fails if these change; the Squarespace UI has no such check. |
| 2 | Never delete. Removing content is an escalation. | 2026-11-24: a panel item titled "Past Messages New" was actually the live `/past-messages` page. Seasonal landing pages were deleted and never backed up. |
| 3 | Never hand-edit inside the RISE-HEADER, RISE-THEME or JSON-LD markers. | They are generated from the repo; hand edits are overwritten, and a broken tag there breaks every page. |
| 4 | Desktop + phone check after every change. | Squarespace CSS once split "RISE" mid-word on phones; only a 390 px look caught it. |
| 5 | Old URLs keep working via 301s with absolute https destinations. | Relative destinations chained two hops; 79 of 108 redirects did this until 2026-11-25. |
| 6 | Copy the old value into the ticket before overwriting. | Code Injection and URL Mappings have no undo or history. |
| 7 | Times are Central, written `8a, 9:30a & 11:15a` and ranges `5p-6:30p`. | The site and the homepage events strip render in America/Chicago. House style since round 3; the page lint (L13) fails "a.m." and "p.m.". |
| 8 | No em dashes in published copy. | House style; the build scripts reject them. |
| 9 | the creative director logs in; Claude never handles passwords or account settings. | Her account, her session. |
| 10 | Never redeploy Vercel to change the church site. | Squarespace is the source of truth; rise-site-sage is a reference example only. |

## When something looks wrong

Stop, take a screenshot, write what you saw in the ticket, and do not try a second fix
on top of the first. Put the copied "before" value back. If the site is still wrong
after that one rollback, escalate to the site admin with the ticket.

TODO: The site admin's escalation channel (text, email, Teams).
