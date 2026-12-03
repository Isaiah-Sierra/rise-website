# Sermons reference

Source: `pages/build_page.py` and `home/build.py`.

| Item | Value |
|---|---|
| Sermons playlist | `PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9` (https://www.youtube.com/playlist?list=PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9) |
| Playlist feed the build reads | https://www.youtube.com/feeds/videos.xml?playlist_id=PLjEbXFBA4PNtpo3SPGiX4iNFGtvNuzzo9 |
| YouTube channel | https://www.youtube.com/channel/UCh9sBxjog6dj1irzGyGeqmQ |
| Apple Podcasts | https://podcasts.apple.com/us/podcast/rise-church-weekly-message/id1434616942 |
| Spotify | https://open.spotify.com/show/4j2Zf3oM8q5ZEysIm99ox2 |
| Watch page | https://www.risechurchtx.com/past-message-series |
| Podcast blog | https://www.risechurchtx.com/podcast |
| Making Change messages (Resi) | https://sites.resi.io/makingchangemessages (not spot-checked) |

## Files (this repo)

| File | Role |
|---|---|
| `pages/past-message-series/sermons.json` | Built list (146 messages on 2026-11-25: 143 curated + 3 from the feed) |
| `apps/rise-site/content/sermons/*.json` | Curated entries; only `status: "published"` with a `youtubeId` count. Stops at 2026-11-02. |
| `pages/series-playlists.json` | Past series playlist grid (28 playlists) |
| `pages/past-message-series/inject.html` | Publish target |

Excluded from the past-series grid (not sermon series): "Making Change Sermon
Resources", "Hot Seat Videos", "2024".

## Commands

```
python pages/build_page.py past-message-series --sermons
python pages/qa.py past-message-series
```

`qa.py` screenshots sage vs ours at 1440 and 390 in a private headless Chrome and
kills only its own Chrome processes.

## Old series URLs

25 old series slugs 301 straight to their YouTube playlists (1 hop, all live).
62 older ones 301 to `/past-message-series`. See rise-site-redirects.
