# Relist brief for round 14 (per chapter group)

You are re-cutting chapters of a 19-minute video essay to a reviewer's direction. Everything you need is on disk; read these first, in this order:

1. `BRIEF-r14.md` §3 (the segments), §4 (the see plan: one picture per sentence, with source tier and search queries), §5 (footage rules), §6 (pace).
2. `SCRIPT-r14.md` for your chapters (POINT / breakdown / TAKEAWAY).
3. `build/edit_r14.py`: the schema and the finished hook (ch00) as the pattern. `build/edit.py` is the r13 list (same schema, old voice, old timings): useful for the graphics (PILL/Q/LAB/card/report/focus/slider/tiles/tally/lineage entries per chapter) which you should carry over and re-time; never for shot picks.
4. `.claude/skills/longform-video-direction/SKILL.md` §1 (the seven rules).

## What you produce

A Python file `build/edit_r14_<group>.py` with the same header as `edit_r14.py` (copy its first 15 lines: G5/RDR/G6, PILL, Q, LAB, `CH = {}`) and one `CH["chNN"] = dict(...)` per chapter in your group, keyed to the r14n voice. Then a short report: per chapter the slot count, ASL, the clips you sourced (ids, creator, url), what you could not find, and the gate output.

## Timings

- VO times come from `assets/vo/r14n/chNN.words.json`. Print them with `/usr/bin/python3 build/sentences.py r14n chNN` (sentence start/end) and read individual words from the JSON when a cut has to land on a word.
- Use the word's start time as the slot's `vo_t`. A cut lands within 0.1 s of the word that names what we see; never mid-word.
- System chapters: `card={"num": N, "a": "...", "b": "..."}` (take a/b/v/kick from `build/edit.py`'s entry for the same chapter), `vo_off=3.1`, `tail=2.8` (the breather on the takeaway's clip), `cue` as in edit.py for that chapter (B at ch01 and ch09, C at ch03 and ch11, D at ch06 and ch14; else None). ch08 (the turn): `card=None, vo_off=2.2, tail=3.0`. ch16 (the verdict): `card=None, vo_off=2.2, tail=5.0`. Keep `inserts` out unless a graphic needs a VO pause (none expected).
- The first shot of a chapter with a card starts at the first word (the card irises onto it at 1.5 s); use the POINT sentence's first word time.

## Slots

- 14–18 footage slots per 70 s of VO. Average shot length ≥ 4 s; no hold under 2.0 s except inside a designed `split2`/`split3`; no plain shot over 8 s unless the frame is moving (a long tracking shot ≤ 10 s, or a `still` with its push).
- Every footage slot carries `see: "<the VO words the picture shows>"` using words from that sentence, e.g. `"see": "drove north to hunt: Jason's truck leaving the city on the wetland highway"`.
- One clip, one use across the WHOLE film: before picking, run `/usr/bin/python3 ../../footage/search.py "<words>" --unused build/edit_r14.py --unused build/edit_r14_<other groups>.py` (pass every edit file that exists) so you never reuse an id already taken, and never use the same library shot twice yourself (different `off` on the same shot is still a reuse; a slot that runs past the library shot's end shows the source's next shot, so leave ≥ 0.3 s of margin or set `speed`).
- A slot longer than its clip: set `speed` (0.75–1.0; 0.6–0.75 only for calm shots, interpolation is slow) or use a `still` (`(vo_t, "assets/stills/<slug>.jpg", {"still": 1.08, "see": ...})`, 4–6 s, fetched with `footage/stills.py`). Never a sub-second insert.
- Splits: `split2` for an A/B wipe between two games on the word that turns ("horse"), `split3` for the three games side by side (RDR2 left, GTA V right, GTA VI centre; `exit: G6` when GTA VI should take the frame). Held 4–8 s.
- Graphics (PILL on claims, Q quote tickets with the source's exact words, LAB stamps, the chapter's ported object: report in ch02, tiles in ch03, focus in ch04, slider in ch05, tally/lineage in ch08 and ch16): carry them over from `build/edit.py` and re-time them to the new words. Clear a pill before the next cut. The takeaway sentence gets a 4–6 s hold and nothing new entering during the breather.

## Sourcing (the point of this round)

Pick, per sentence, in this order:
1. **Library** (`search.py`): official trailer/gameplay shots. Literal match first (the thing named is on screen); a mood shot only when the sentence names nothing visible, and say so in `see`.
2. **Capture** when the library has no literal shot (hunting, fishing, the trunk, the police report icons, Focus, the Criminal Profile screen, the gym, the phone, the radio wheel, weather, ragdoll, witnesses, greet/antagonize, safehouse interiors…): search YouTube with `/usr/bin/python3 research/scrapers/yt_search.py <queries.txt> short,medium` (write your queries to `research/gta-niche/search-r14/q_<group>.txt`; results land in `research/gta-niche/search/`), X with `research/scrapers/x_search.py`, Reddit with `curl -A "footage-research/0.1" "https://www.reddit.com/r/GTA6/search.json?q=<words>&restrict_sr=1&sort=top&t=all&limit=25"` (download v.redd.it posts with `yt-dlp "<permalink>" -o footage/library/inbox/reddit-<id>.mp4`). Prefer short raw-gameplay uploads ("no commentary", "4K", "PS5 Pro", 1–5 min) over guides. Download YouTube ONLY via `research/scrapers/with_keys.sh /usr/bin/python3 research/scrapers/yt_download.py footage/library/inbox 1080 <id>` (Apify; ≈ $0.05–0.3 per video; keep your group under ≈ $4; never run yt-dlp against YouTube).
3. **Check every capture before ingesting**: make a contact sheet (`ffmpeg -i f.mp4 -vf "fps=1/10,scale=320:-1,tile=6x3" -frames:v 1 sheet.jpg`) and look at it. Reject or trim away anything with the creator's captions, watermark, logo, face-cam, intro/outro cards, menus, or a visible subscribe button; game HUD is fine. Listen for licensed music: a quick `ffmpeg -i f.mp4 -ss <t> -t 8 -af astats -f null -` is not enough, so use judgement from the title/description (a "no commentary" free-roam capture is `audio=game`; anything with narration is `voice`; anything with a song is `music`, and then its sound is never used).
4. **Ingest** the usable capture into the library: `/usr/bin/python3 footage/ingest.py footage/library/inbox/yt-<id>.mp4 --game gta6 --key <short-slug> --title "<video title>" --creator "<channel>" --url "https://www.youtube.com/watch?v=<id>" --license youtube-standard --audio game|voice|music --desc "<one line of what is on screen>"` (the lock inside makes parallel ingests safe). It prints the new ids (`gta6-<slug>-NNN`); open `footage/library/thumbs/gta6-<slug>-*.jpg` to pick the exact shot, then write a better `desc` for the shots you use in `footage/library/tags/gta6-<slug>.json` and re-run `/usr/bin/python3 footage/merge.py`. Then `cd films/gta6-rdr2-gta5 && /usr/bin/python3 build/scenes.py` so the cutter knows the new file's cuts.
5. `nat: True` only on captures ingested with `--audio game`, and only where the brief's see plan says "Sound: yes" (the takeaway breather clip, and a few moments where the game sound is the point). The build refuses `nat` on any other source.
6. If a literal shot cannot be found within reason, use the best library mood shot, write `see` honestly and add `"todo": "<what to source>"` to the slot so it shows in the report.

Allowed: official video and photos; raw gameplay captures by other players (credited automatically through the library source). Not allowed: other essayists' edited material, anything with their graphics/captions/watermark/face-cam in frame, anything with audible licensed music.

## Check your chapters

```
cd "<local path> Editing Components/films/gta6-rdr2-gta5"
EDIT=edit_r14_<group> VO_DIR=assets/vo/r14n PLAN_OUT=build/plan_<group>.json /usr/bin/python3 build/build.py --dry
/usr/bin/python3 build/repeats.py --plan build/plan_<group>.json          # must PASS within your file
/usr/bin/python3 build/pace.py --plan build/plan_<group>.json             # every chapter PASS (ASL ≥ 4, no hold < 2 s, no plain hold > 8 s, no underfill)
/usr/bin/python3 build/shotlist.py --plan build/plan_<group>.json --out build/shotlist_<group>.md --lenient   # 0 slots without see; read the warnings
```
`--dry` cuts nothing; it only does the maths. `PLAN_OUT` keeps your plan file separate from the other groups' (never write `build/plan.json`). Fix every fail before reporting. Do not run `build.py` without `--dry`, do not render, do not touch `build/edit.py`, `build/edit_r14.py` or other groups' files.
