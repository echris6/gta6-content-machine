# Footage library

A shot-level index of game footage (official uploads first, then credited raw gameplay captures) that the long-form build cuts from, searches by words, and gates for reuse. Media never ships in the repo; `footage/library/` is gitignored and rebuilt from public URLs.

Status: **[built]** every tool ran here on a synthetic video (ingest → split → merge → search → grids → readme) and on `footage/example/` (a SYNTHETIC index, no media). Downloads need APIFY_TOKEN and were not run here.

## Commands (repo root; env `FOOTAGE_LIB=<dir>` picks another library, e.g. `footage/example`)
| Step | Command | Output |
|---|---|---|
| fetch official sources | `python3 footage/fetch_sources.py [--dry] [--only gta6-t1]` (Apify via `research/scrapers/yt_download.py`) | `footage/library/sources.json` (from `sources.example.json`, 25 official Rockstar uploads) + `src/yt-<id>.mp4` |
| split | `python3 footage/split.py [game-key …]` (opencv-python, numpy) | `auto/<game>-<key>.json`, `thumbs/<id>.jpg` |
| review sheets for tagging | `python3 footage/grids.py review /tmp/review` | labelled thumb grids; write `tags/<game>-<key>.json` `{id: {desc, subject[], framing, tod, has_logo, has_title_card, has_hud, has_subtitles, usable, hero}}` by eye (an agent can do it from the grids) |
| merge | `python3 footage/merge.py` | `index.json`, `pairs.json` (cross-game comparison candidates per topic) |
| search | `python3 footage/search.py "trunk weapons" [--game gta6] [--unused films/x/build/edit.py] [--sheet out.jpg] [--json]` | ranked shots; `--unused` drops ids an edit already uses and their take-mates |
| add a capture | `python3 footage/ingest.py FILE --game gta6 --key slug --title "…" --creator "…" --url "…" --license youtube-standard\|x\|reddit\|own --audio game\|voice\|music [--desc "…"]` | `src/tp-<key>.mp4`, placeholder tags, merged; file-locked for parallel agents |
| re-split without losing tags | `python3 footage/carry_tags.py OLD_AUTO NEW_AUTO OLD_TAGS -o NEW_TAGS` | tags carried by mid-time |
| summary | `python3 footage/readme.py` | `LIBRARY.md` |
| free photos | `python3 research/scrapers/stills.py search "words"` / `fetch <url> --slug … --film films/<slug>` | `assets/stills/<slug>.jpg` + `credits.json` |

## Schema
- `sources.json`: `[{key, vid, game, title, channel, uploaded, kind: trailer|gameplay|third_party, file, url, rockstar_channel, reference_only, res, fps, dur, audio: music|voice|game, license?, creator?}]`. `audio` decides whether a clip's sound may be used: only `game`.
- `index.json`: `{generated, about, vocab, sources, counts, shots: [{id: "<game>-<key>-NNN", game, src{…source fields}, in, out, dur, chunk_of_long_take, thumb, desc, subject[], camera[framing, movement], time_of_day, motion{dir,speed,flow_px}, colors, colors_hex, text_safe, flags{has_logo,has_title_card,has_letterbox,has_hud,has_subtitles}, usable, hero, luma}]}`. See `footage/example/index.json`.

## Sourcing rules
1. Official first (Rockstar uploads, press photos). 2. Your own captures. 3. Raw gameplay captures by other players, credited (creator + URL; the shot list doubles as the credits), only when the words need a picture the official footage lacks. 4. License-free stills (Openverse cc0/by, Wikimedia Commons) for real-world references.
- Check every capture's contact sheet first: no creator captions, watermarks, face-cams, subscribe cards, intros/outros. Game HUD is fine.
- Never other creators' edited material, graphics or music; nothing with audible licensed music (trailers carry songs: muted).
- YouTube media only through Apify (`research/scrapers/yt_download.py`); never yt-dlp against YouTube, never cookies. Metadata search (`yt_search.py`) is metadata only. Reddit v.redd.it posts are not YouTube.
- Costs seen: Apify ≈ $0.03–0.6 per video. Library boundaries are approximate: check for fades and title cards; `films/<slug>/build/scenes.py` snaps cuts.
