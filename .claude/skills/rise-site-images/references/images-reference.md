# Images reference

## Where things are

| What | Where |
|---|---|
| Custom Files manager | Design > Custom CSS > Manage Custom Files (TODO: confirm 7.1 menu path) |
| URL prefix for uploads | `https://static1.squarespace.com/static/586c2259579fb3ccd8b5cd4a/t/<id>/<timestamp>/<name>` |
| Native image CDN (block uploads) | `https://images.squarespace-cdn.com/content/v1/586c2259579fb3ccd8b5cd4a/...` (append `?format=1500w` for a size) |
| Manifest (repo) | `assets/urls.json` (`out`: name to URL) |
| Waiting for upload (repo) | `assets/pending/`, listed in `pages/needs-upload.txt` |
| Token in built pages | `{{rise-asset:<name>}}` |

## Already uploaded (2026-11-25, `assets/urls.json` `out`)

rise-hero-fill.jpg, rise-icon.png, rise-hero-room.jpg, rise-baptism.jpg,
rise-lobby-hug.jpg, rise-kids-worship.jpg, rise-logo.png, rise-new-family-dinner.jpg,
rise-new-here-desk.jpg, rise-team-footer.jpg, rise-worship.jpg,
rise-first-responder-baskets.jpg, rise-grijalva-family.jpg, rise-group-table.jpg,
rise-jesus.jpg, rise-kids-check-in.jpg, rise-making-lunch.jpg, rise-youth.jpg,
rise-next-steps-class.jpg, rise-prayer-before-serving.jpg, rise-rise-team.jpg,
rise-room-rise-stage.jpg, rise-serve-day-friends.jpg, rise-serve-day-rally.jpg,
rise-serve-team.jpg, rise-serve.jpg.

Example: rise-hero-room.jpg =
`https://static1.squarespace.com/static/586c2259579fb3ccd8b5cd4a/t/6b067244db4104510a44ac1e/1795584580471/rise-hero-room.jpg`

Series art already on Squarespace: Making Change,
`https://images.squarespace-cdn.com/content/v1/586c2259579fb3ccd8b5cd4a/a3d53a86-9a90-4cd9-8e2b-297b1be643aa/mc+website.png?format=1500w`.

## Slots and tags (page system)

Pages built from a `page.yaml` (rise-site-new-page) place every image in a slot of a
fixed ratio. The build reads `w` and `h` from `assets/tags.json` and refuses a photo
that would lose more than 15% to the crop; art with baked-in text may not be cropped.

| Slot | Ratio | Takes |
|---|---|---|
| landscape | 3:2 | almost every photo (3:2 crops 0%; 4:3 crops 11%) |
| portrait | 3:4 | 2:3 and 4:5 photos (11% or less) |
| wide | 16:9 | key art and video only, never cropped |

The `contains` rule: a graphic counts as a use of every photo inside it. If the
Christmas invite is built on a candle photo, that photo cannot also appear as a photo on
the same page. List each source in the graphic's `contains` (file names, or
`photo:<id>` / `art:<id>` for sources that only exist inside graphics). A `set` (square
+ story of one artwork) counts as one use.

## Sizing notes

- The redesign hero is full-bleed; on phones it crops to the centre. Keep faces and
  text in the middle third.
- Text baked into an image is unreadable at 390 px below about 5% of image height,
  and invisible to screen readers. Put words in the page, not the picture.
