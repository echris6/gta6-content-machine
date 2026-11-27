# The GTA 6 Content Machine — full context

A code-built system that finds what is working in the GTA niche, sources footage, writes and voices the story, builds the edit in HTML (HyperFrames), and refuses to ship anything until a panel of AI critics passes it. It has two halves:

- **Short-form:** turns viral raw clips (X, TikTok, YouTube) into 9:16 Shorts on a cadence: daily, weekly or monthly.
- **Long-form:** researches a topic, writes a sourced script, voices it, sources footage sentence by sentence, builds a 15–20 minute film chapter by chapter, mixes it, and runs it through the same critic loop.

This file is the single context document for the system: what every stage does, which tool runs it, what data flows between stages, the gauntlet loop, the component libraries, and what is still planned. An agent (Claude Code or similar) reading only this file should be able to run either half.

Status legend: **[built]** runs today · **[partial]** runs, with known gaps · **[planned]** designed here, not built yet.

---


> Paths below use this repo's layout: `research/scrapers/` (was tools/niche), `footage/`, `shortform/`, `longform/` (the film toolchain; a film lives in `films/<slug>/` with `build/`), `gauntlet/`, `components/` (the gta-components submodule: `components/NN-slug` long-form, `shorts/NN-slug` Shorts-only). Where a section names a path that only existed in the original workspace (e.g. `gta/`, `gta6/`, `edits/`, `films/gta6-rdr2-gta5/`), read it as the worked example it describes.

## The UI [planned]
A local web UI over the same CLI: a research board (viral queue / idea cards), the pick, a stage tracker per video, the gauntlet verdicts side by side with the evidence frames, and the component gallery. Not built yet; the CLI and Claude Code commands are the interface today.

## 1. The machine at a glance

```
                   ┌──────────────────────── DATA LAYER ────────────────────────┐
   Apify X search ─┤ viral clips (raw 1080p variants)                           │
   Apify TikTok   ─┤ niche census (what top videos do)                          │
   YouTube search ─┤ outliers, official uploads, creator captures (metadata)    │
   Apify YT dl    ─┤ media (official trailers, raw gameplay captures)           │
   Reddit / oEmbed ┤ clips, channel names                                       │
   Commons/Openverse stills (real-world references, licence-free)               │
                   └───────────────┬──────────────────────────┬─────────────────┘
                                   │                          │
                 SHORT-FORM        ▼                          ▼        LONG-FORM
   cadence queue → perceive → director plan        topic/outliers → census → craft bar
   → build (ffmpeg + components) → lint            → facts → brief + see plan → script
   → GAUNTLET (3 specialists + judge)              → voice → footage library + sourcing
   → fix → pass → publish queue                    → edit list → gates → build/render
                                                   → stems mix → GAUNTLET → review
                   └─────────── shared: component libraries, evidence pack, critics ──┘
```

---

## 2. Data layer: the scrapers

All network calls go through small stdlib scripts. Apify is used wherever a site blocks automated access (YouTube media, X). Never work around a bot wall with cookies or yt-dlp against YouTube.

### 2.1 Tools, endpoints, inputs, outputs

| Tool | Source | Service / actor | Input | Output | Cost |
|---|---|---|---|---|---|
| `research/scrapers/x_search.py out.json "q1" "q2"` [built] | X | Apify `apidojo~tweet-scraper` (`run-sync-get-dataset-items`) | X search syntax, e.g. `"GTA 6 filter:videos min_faves:3000 since:2026-11-18"`; body `{searchTerms, sort:"Top", maxItems: 60/query, onlyVideo:true, tweetLanguage:"en"}` | tweets JSON; each video in `extendedEntities.media[].video_info.variants[]` (pick the highest-bitrate mp4, prefer the raw 1920×1080 upload over reposts with caption bars) | per Apify plan |
| `research/scrapers/yt_search.py <queries.txt> short,medium,long` [built] | YouTube results pages | yt-dlp search scrape, metadata only (no media) | one query per line; sorted by views, filtered to this year; bands short < 4 min, medium 4–20, long > 20 | `research/gta-niche/search/<band>__<query>.json` = `{query, band, entries:[{id,title,channel,view_count,duration,url}]}` (channel/views may be null) | free |
| `research/scrapers/yt_meta.py ids.txt outdir [shorts|watch]` [built] | YouTube | yt-dlp metadata | ids | `<outdir>/<id>.json`: title, channel, followers, views, likes, comments, duration, upload_date, width, height, chapters, language | free |
| `research/scrapers/yt_download.py OUTDIR QUALITY ID…` (via `with_keys.sh`) [built] | YouTube media | Apify `epctex~youtube-video-downloader` | ids; quality 360/480/720/1080 (1440 falls back to 720; 2160 fails) | `OUTDIR/yt-<id>.mp4`, prints run cost | ≈ $0.03–0.6 per video; a 3-min 1080p capture ≈ $0.1–0.3 |
| `research/scrapers/apify_fetch.py <datasetId…>` [built] | Apify datasets | Apify API | finished dataset ids | `research/gta-niche/clips/yt-<id>/full.mp4` | — |
| TikTok census [built, run ad hoc] | TikTok | Apify `clockworks~tiktok-scraper` | hashtags/queries | top TikToks with play URLs | per plan |
| oEmbed [built, inline curl] | YouTube | `youtube.com/oembed?url=…&format=json` | a watch URL | `author_name` (the channel; yt_search often returns null) | free, keyless |
| Reddit [built, inline curl] | r/GTA6, r/GTA, r/reddeadredemption2 | `reddit.com/r/<sub>/search.json?q=…&restrict_sr=1&sort=top&t=all&limit=25` with a generic User-Agent | words | posts; keep `is_video`; v.redd.it media via yt-dlp on the permalink (not YouTube) | free |
| `footage/stills.py search|fetch` [built] | Openverse, Wikimedia Commons | Openverse `/v1/images/` (keyless, cc0/by), Commons API (generator=search, 1920-px thumb URLs) | words; then an image URL + slug/title/creator/licence/url | `assets/stills/<slug>.jpg` + `credits.json` entry | free |
| `research/scrapers/fetch_frames.py [limit]` [built] | downloaded media | ffmpeg | `research/gta-niche/sample.json` | timestamped frames `frames/<key>/t00012.jpg`, labelled contact sheets `sheets/<key>-NN.jpg` | — |
| `research/scrapers/with_keys.sh CMD…` [built] | — | — | any command | runs it with `.env` loaded; never prints keys | — |

Apify limits learned the hard way: long records stream at 50–100 KB/s and drop after 20–55 minutes, so a 25-minute 1080p video (≈ 500 MB) never arrives whole; keep captures under ~5 minutes or fetch long ones from the Apify console.

### 2.2 Research data files (`research/gta-niche/`)

| File | Shape | Written by |
|---|---|---|
| `sample.json` | `[{src: yt-long|yt-short|tiktok, id, title, channel, views, dur, regional}]` — one video per channel, top of the year | selection step |
| `analysis/<key>.json` | `{key, format, edit_density: none|light|medium|heavy, summary, components:[{type, name, what, when, where, style, frame}]}` | analyst agents following `ANALYST.md` |
| `catalog.json` | `{sample, families, density, rows:[{type, videos, long, short, views, share, examples[≤6]}]}` | `aggregate.py` (synonym merge via CANON, families) |
| `proposal.json` | the ranked component list to build (60 → 77 entries) | `build_report.py` + review |
| `search/*.json`, `search-r14/q_*.txt` | YouTube search results and query lists | `yt_search.py` |
| `official/`, `clips/`, `frames/`, `sheets/` | media and frames | downloads |

The census (2026-11-18): ~43 YouTube long-form, 30 Shorts, 34 TikToks, one per channel. Findings: long-form carries the graphics (≈ 22 of 38 medium/heavy), most top Shorts are light; the everyday kit is captions, hook title, hit transitions, title sting, facecam; challenge formats run on progress graphics; essays use evidence cards, maps and social posts; editors rebuild game UI (wheels, mission HUDs).

### 2.3 The footage library (`research/footage-lib/`) [built]

1,210 tagged shots from 25 official Rockstar videos (GTA V 513, RDR2 325, GTA VI 372), plus third-party gameplay captures ingested since (round 14 added 12+).

- `sources.json`: one entry per video: `{key, game, title, channel, url, kind: trailer|gameplay|third_party, rockstar_channel, reference_only, res, fps, dur, license, creator, audio: music|voice|game}`. `audio` decides whether a clip's own sound may be used (`game` only).
- `index.json`: one entry per shot: `{id: "gta6-t2-008", game, src{…source fields}, in, out, dur, chunk_of_long_take, thumb, desc, subject[], camera[], time_of_day, motion{dir,speed}, flags, hero, usable}`.
- Tools: `split.py` (scene-split a source), `merge.py` (tags + auto → index), `grids.py` (review grids, contact sheets), `search.py "words" [--game] [--unused EDIT.py] [--sheet out.jpg]` (token + stem + synonym search over desc/subject/title, excludes anything already used in an edit and its take-mates), `ingest.py FILE --game --key --title --creator --url --license --audio` (third-party capture → split → placeholder tags → merge; file-locked for parallel agents), `stills.py`, `carry_tags.py` (re-split without losing tags).
- Rules: check every capture's contact sheet first (no watermark, captions, face-cam, subscribe cards, intro/outro); never other creators' edited material; nothing with audible licensed music; credit every third-party clip (the shot list doubles as the credits).

---

## 3. Short-form half

### 3.1 Cadence [planned]

The scheduler that makes this a machine rather than a tool:

| Setting | Meaning |
|---|---|
| `cadence` | `daily` (1–3 Shorts/day), `weekly` (5–10 batch), `monthly` (a themed series) |
| `window` | how far back to search (24 h for daily, 7 d weekly, 30 d monthly) |
| `filters` | `min_faves`, `filter:videos`, language, game, creator allow/deny list |
| `quota` | max Shorts per run, max Apify spend per run |
| `review` | `auto` (gauntlet pass → publish queue) or `human` (pass → owner approval) |

Run loop: X/TikTok/Reddit search for the window → dedupe by media hash and dimensions (many accounts repost the same file) → rank by engagement velocity → keep raw 1080p uploads only → queue → run §3.2 per clip in parallel → publish queue with title, caption, credit line. Today each step exists and is run by hand or by an agent from Claude Code; the queue and scheduler are not built.

### 3.2 The shortedit pipeline (`shortform/`) [built]

| # | Step | Tool | Time |
|---|---|---|---|
| 0 | Source: X search, download the raw 1080p variant to `edits/<id>/src/` | `x_search.py` + curl | ~1 min |
| 1 | Perceive every source | `perceive.py SRC OUT --streamer <handle>` | ~1.5 min |
| 2 | Director agent writes `plan.json` | follows `PLAN.md` | ~3–7 min |
| 3 | Build | `build.py plan.json --evidence …` | ~1–1.5 min |
| 4 | Critic round: evidence pack + 3 specialists in parallel | `round.py plan.json NN` | ~3–5 min |
| 5 | Fixer agent edits `plan.json`, rebuild (cached) | | ~2–9 min |
| 6 | Judge; pass = 8/10, no defects; else repeat 5–6 once | | ~2–12 min |

**Perceive (the dossier).** `dossier.json` per source: transcript with word timings and a streamer/NPC guess per word (mouth motion), the layout (facecam rect, gameplay crop, overlays to avoid; cached per streamer in `layouts/`), impact frames, loud moments, silences, game screen effects with per-frame luma/colour curves, moments the face leaves frame, headroom. Plus contact sheets the director must look at.

**The plan (`plan.json`).** The whole edit as data: `brief`, `story.beats` (template: crime-and-punishment, fail, clutch/win, rage, NPC moment, wholesome turn, prank; one feeling per beat), segments with source in/out (cut on word boundaries), layout per segment (stacked: cam 1080×664 on top, gameplay below; `gameIn` lets the game band come from another time while the cam stays in sync), treatments (slow-mo 0.5× from 60 fps sources or minterpolate, freeze + punch-in, holds), captions (word captions, keyword colour, slurs dropped and bleeped), components with CONFIG, music cues per beat, SFX, screen-effect fixes. Hook rule: frame 0 already shows the arresting moment and a 3–5 word premise title; cold-open on the payoff if it comes late. 20–40 s total.

**Build (`se/`).** `plan.py` (load/validate), `video.py` (ffmpeg base cut and layout), `comps.py` (render components with `bg:none` to webm alpha and composite), `captions.py`, `audio.py` (dialogue compressor, static gain staging, music ducking), `assemble.py`, `lint.py` (rule check).

**Lint rules (every past critic complaint that was mechanical became one):** `grade_pop` (a grade change in one frame inside a continuous shot), frame-count asserts on holds, video vs audio length, `caption_sync` (every caption vs a fresh transcript, error past ±0.15 s), screen-effect span checks, cut fades 25 ms out / 12 ms in, cam aspect (never stretched).

**Short-form components in the builder:** `banner` (BUSTED/WASTED-style status), `captions`, `hook`, `police` (light wash), `timeskip` ("10 SECONDS LATER"). The wider Shorts kit is `gta6/` (§6.2).

**Audio for Shorts.** Dialogue through `acompressor` (threshold 0.025, ratio 5) so NPC lines sit ~3 LU under the streamer; static gain staging (never dynamic loudnorm, which buried a punchline by 10 dB); music stem about 13–15 dB under dialogue, one cue per beat, ducked with sidechaincompress (threshold 0.05, ratio 3), hard-cut at the hit; a mood cue ends with its beat; master −14 LUFS, limiter 0.82.

**Results on record.** The acceptance clip (a streamer stealing a mobility scooter in GTA 6) passed 8/10 at round 14; the calibration run (2026-11-19) passed four new X clips at 8/10 with no defects in 42, 43, 44 and 69 minutes. The 15-minute target is not met yet: the slow steps are LLM work (director, critics, fixer, judge).

---

## 4. Long-form half

### 4.1 Stages (the playbook) [built, run with agents]

| # | Stage | What happens | Output |
|---|---|---|---|
| 1 | Find the topic | Outliers: videos far above their channel's usual views, in GTA and adjacent games | topic + 3 angles |
| 2 | Census | What the niche's top videos put on screen (§2.2) | catalog, craft references |
| 3 | Craft bar | Reference frames and a checklist from the best editors (map-motion channels, top GTA channels) | `research/maps/craft/REPORT.md` §4 (19 items) |
| 4 | Facts sheet | Every claim with exact wording and source URL; a "Can't say" table | `FACTS.md` (the script may only state what is under "Say") |
| 5 | Footage + data | Official trailers into the library; map captures; captures and stills where needed | library, `assets/` |
| 6 | Concept | Three storylines, pick one | `STORYLINES.md` |
| 7 | Brief + script | §4.2 | `BRIEF.md`, `SCRIPT.md` |
| 8 | Voice | ElevenLabs (voice "Todd", `eleven_multilingual_v2`, stability 0.5, similarity 0.8, style 0.10, speed 0.92); a 5-pick audition before a full re-voice; word timestamps | `assets/vo/chNN.mp3/.words.json` |
| 9 | Music | Generated, owned cues per act (ElevenLabs music, instrumental) | `assets/music/cue_*.mp3` |
| 10 | Footage prep | Cut, crop letterbox, retime with motion-compensated interpolation, stills as push-in clips | `assets/footage/` |
| 11 | Build | HyperFrames compositions per chapter + Three.js objects | `compositions/`, renders |
| 12 | Gauntlet | §5 | `rounds/rNN/` |

### 4.2 Direction rules (the `longform-video-direction` skill) [built]

Written after a reviewer's notes on a 16-minute film; each rule has a number and a check so the note cannot recur.

| Rule | The rule | Check |
|---|---|---|
| R1 Structure | Every segment: POINT (sentence 1, ≤ 20 words, names the subject and where it comes from) → breakdown (3–6 sourced facts) → TAKEAWAY (last sentence, ≤ 20 words, ends on a side tag); 60–90 s; no bridge sentences | script lint |
| R2 Pace | ASL 4–6 s in the body, 3–4 s in the hook; no hold under 2 s except a designed split; no plain shot over 8 s unless the frame moves; cuts within 0.1 s of the word that names the subject | `pace.py` |
| R3 One clip, one use | 0 repeats across the film (same take, any in/out); ≤ 3 marked callbacks | `repeats.py` |
| R4 Footage shows the words | ≥ 90 % of sentences have a literal match; source order: official → own capture → credited public captures → licence-free stills; every slot carries `see` | `shotlist.py` |
| R5 Soundscape | VO leads; clip sound 8–12 dB under; music 16–20 dB under while speaking, ≥ 12 dB under in gaps; master −14 LUFS / −1.5 dBTP | `levels.py` on stems |
| R6 Conversational VO | 140–155 wpm; second person; contractions; ≤ 22 words per sentence; spoken numbers | wpm from word tables, lint |
| R7 Thesis first | Thesis in sentence 1; proof by 0:10; named authority by 0:15; the count/promise by 0:30; hook ≤ 45 s | hook word times |

The **brief** (`references/brief-template.md`) is written before any script: thesis, hook spec, segment table (point/takeaway per segment), and a **see plan**: for every sentence, the picture, its source tier (official / new official / capture / still / graphic) and the search query to find it. "The brief is finished when a stranger could cut the film from it."

### 4.3 The film-in-code pipeline (`films/gta6-rdr2-gta5/`) [built]

```
SCRIPT-rNN.md ──script2json.py──▶ chapters.json ──voice_all.py/tts.py──▶ vo/chNN.mp3 + words.json ──vo_pace.py──▶ even 150 wpm
edit list (per chapter, keyed to VO word times) ──build.py [--dry]──▶ plan.json + cut footage + compositions
plan.json ──repeats.py / pace.py / shotlist.py──▶ gates ──proj.py + render_all.sh──▶ renders/chNN.mp4 ──flashscan.py/clipcheck.py
plan.json ──mix.py --stems──▶ mix.wav + stem_vo/music/nat/sfx ──levels.py──▶ levels table
assemble.py NN ──▶ film ──round.py──▶ loudnorm master + evidence pack + rule-check ──▶ gauntlet
```

- **Edit list** (`build/edit_rNN.py`): per chapter `card` (chapter card), `vo_off`, `tail` (breather), `cue` (music), `shots=[(vo_t, shot_id, {see, speed, still, nat, callback, todo, off})]` or split events (`split2` A/B wipe, `split3` three-game triptych), and `gfx=[(from, to, {type…})]` (pills, quote tickets, labels, tally, lineage board, ported objects). `see` = the VO words the picture shows; `todo` = a stand-in still to source.
- **build.py**: cuts each slot from the library (crop detect, lanczos to 1080p, 30 fps, scene-snapped so no orphan frames), retimes (`setpts`, `minterpolate mci` under 0.75×), makes stills into push-in clips, writes `plan.json` (chapters, VO segments, cues, SFX, breathers, every shot with its shown span and fill, natural-sound slots). Env: `EDIT=<module> VO_DIR=<dir> PLAN_OUT=<path>`; `--dry` does only the maths in under a second, so gates run per chapter.
- **mix.py**: one ffmpeg graph. VO chain `highpass 80 → acompressor 2.5:1 → alimiter 0.56` (keeps the final loudnorm linear); music gained per played window, carved under the VO (3:1, threshold 0.05, 25/400 ms), −14 dB; natural-sound bus for `audio: game` captures at −10 dB, ducked 2:1; SFX −26 dB; `--stems` writes each bus for measurement.
- **Parallel relisting**: chapter groups are handed to separate agents, each writing `edit_rNN_<group>.py` and its own `PLAN_OUT`; `merge_groups.py` folds them; `repeats.py` then runs across the whole film.

### 4.4 Short long-form pieces

`films/gta6-map-cold-open/` (a 19 s map-guide cold open: 3D pause-map rebuild, fog of war, route, regions) and `films/gta6-real-florida/` (a 15 s concept demo: "Everyone says Vice City is Miami. So I checked, street by street." — game shots against licence-free real photos, the two state shapes, a title) use the same stages with one root `index.html` and sub-compositions instead of chapter projects.

---

## 5. The gauntlet loop (shared by both halves and the component libraries)

Based on the Gauntlet Loop method: a builder makes the thing, fresh critics who never saw the build judge only the output against real references, the builder fixes, repeat until it passes.

```
build ─▶ render ─▶ master (−14 LUFS / −1.5 dBTP) ─▶ evidence pack ─▶ 3 specialists (parallel) ─▶ judge
  ▲                                                                                                 │
  └──── fixer: fix every hard defect + the ranked top fixes; write CHANGES.md; mechanical → lint ◀──┘
                                    stop: score ≥ 8 and no defects, or the round cap
```

**Evidence pack** (`gauntlet/evidence.py VIDEO OUTDIR`, ~7 s): every frame of 0–3 s, 10 fps flip sheets, a 2 fps contact sheet, phone-size sheets (640×360), cut list, a fresh transcript, waveform, 50 ms levels and loudness, `stats.json` (flash/black/white frames, freezes, clipping). Plus `rule-check.md` with everything measured mechanically (critics are told to trust its numbers) and the brief.

**Specialists** (each a fresh agent, ~3–5 min, writes `spec-<role>.md` under 300 words with timestamps and 1–10 sub-scores):
- **story**: hook (frame 0, premise by 2 s), whether a stranger follows, pictures landing on their words (vs transcript times), numbers readable, facts match the brief exactly, payoff, music fit.
- **motion**: the craft-bar checklist (0/1/2 × 19 items), camera moves, transitions with a cause, typography, one accent colour, anything that reads as a template default (void with floating elements, glow, everything fading up, glass cards, drifting text).
- **tech**: render faults (aliasing, flicker, banding, judder on retimes, interpolation artefacts, black/white frames), text under 28 px, audio (loudness, peaks, clipping, music level under VO, SFX on hits ±2 frames, pops), anything that must not be in frame (logos, the Pricedown font, menus, watermarks).
- Long-form adds **footage match**: ≥ 15 shot-list rows checked (picture shows the words within ±0.25 s, no unmarked reuse, holds in range, stills pushing, clip sound under the VO and above the music). Shorts use **captions** instead of motion.

**Judge**: reads the three specs and the previous CHANGES.md, looks at the hook sheet, contact sheet and ≥ 4 flip sheets itself, spot-checks ≥ 2 specialist claims, overrules only with evidence, writes `verdict.json` + `critique.md`:

```json
{"score": 7, "subscores": {"hook": 7, "story": 8, "matches": 6, "motion_craft": 7, "typography": 8, "footage": 7, "audio": 7},
 "defects": [{"t": 0.0, "what": ""}], "top_fixes": ["12.44-13.16: …", "…"], "pass": false}
```

**Scoring.** 8 = holds its own next to the reference channels, only nitpicks left. 7 = good but template-grade, or one real weakness. **Hard defects cap the score at 6**: a claim the facts sheet doesn't support; invented geography; unreadable or overlapping text on a settled frame; a visual beat more than 0.25 s off its word; flash/black/white frames that are the edit's fault; clipping; logos or game UI chrome; another creator's material; a broken render.

**Rules that keep the loop honest.**
- Critics read only the round folder, their brief and the craft references; never the project source, other rounds, or `.env`. They delete their temp frames (one run filled 53 GB).
- Every mechanical complaint becomes a lint rule or a gate; every taste note becomes a rule in the director's guide or the skill. "Never fix the same note twice by hand."
- Blind critics measure audio but cannot hear it: always measure stems (music once sat 24 dB under the voice and nobody flagged it).
- Stop after round 2 on taste-only failures for Shorts; cap long-form demos at 3 rounds per pass.

**Component gauntlet variant** (`tools/gtalib/`): `capture.sh` renders the plate and a transparent webm; `blind.py` pairs our frame with a real frame from a top channel; the critic picks blind and scores `job_match` (hard cap if it isn't the component the evidence shows). One owner agent per component (`OWNER.md`), up to 3 rounds, then a review tile.

---

## 6. Video components

Every component is a HyperFrames project: HTML + CSS + a seekable GSAP timeline (Three.js where depth matters), all content in one `CONFIG` object, rendered to MP4 or to a transparent webm (`bg: none`) for overlay. Deterministic only (no `Date.now`, `Math.random`, network). Design rules: our own lettering (Oswald family, never Pricedown), game colours (GTA V green `#46B64F`, RDR2 oxblood `#A3262F`, GTA VI pink `#F2558E`) on navy, one accent per frame, no stacked stat cards, no glow/glass defaults, objects with material, light and state change rather than flat cards.

### 6.1 Long-form library — `gta/` (77 components, two variants each) [built; ~60 passed the component gauntlet]

| Family | Components |
|---|---|
| Channel furniture | 01 subscribe ask · 02 end screen · 06 handle watermark · 25 sponsor card · 52 socials row · 61 disclaimer card · 62 like goal · 60 song credit |
| Captions & titles | 03 word captions · 04 speaker captions · 05 hook title · 08 title sting · 19 chapter card · 20 game title card · 73 chapter counter card |
| Cuts & emphasis | 07 hit transitions · 12 punch-in zoom · 13 circle and arrow · 14 callout label · 15 meme cut-in · 16 SFX word · 17 emoji pop · 21 speed lines · 22 celebration FX · 23 cinematic bars · 51 drama grade · 53 freeze-frame intro |
| Creator presence | 09 facecam frame · 10 avatar cutout · 11 reaction cutaway |
| Reframing | 24 blur-fill reframe · 39 comparison split · 72 three-way split |
| Progress & numbers | 26 transformation meter · 27 upgrade ladder · 28 level counter · 29 cash counter · 30 price tag · 31 collectible tracker · 32 timer badge · 33 goal checklist · 34 stat card · 50 star checklist · 63 attempt counter · 64 bond meter · 65 scale slider · 77 animation count tiles |
| Lists & picks | 35 list number · 36 ranking board · 37 clip grid counter · 38 spin wheel · 47 selection wheel · 59 choice branch |
| Evidence (essays) | 40 footage card · 41 web evidence card · 42 social post card · 58 quote card · 69 source tag |
| Maps & place | 44 map route (3D) · 45 district pop-up · 56 earth zoom |
| Time | 46 evolution timeline · 55 date stamp · 66 time-passing clock · 71 lineage board (3D year slabs) |
| Game UI rebuilds | 43 alert toast · 48 mission HUD · 49 status banner · 54 phone call · 57 holo scan · 67 feature steps · 68 settings label · 70 HUD inset · 74 focus button · 75 honor-to-profile slider · 76 police report icons · 18 name tag |

Each entry in `gta/manifest.json` has its job ("use it when…"), evidence frames from the census, and both variants' render. `gta/DESIGN.md` holds the design lessons (e.g. lesson 24: the payoff word as real extruded 3D glyphs is what lifted captions from 7 to 8).

### 6.2 Short-form library — `gta6/` (50 components, 9:16) [built]

01 clip counter · 02 rank badge · 03 hook title · 04 word captions · 05 labelled split · 06 blurred fill · 07 release countdown · 08 wanted level · 09 wasted stamp · 10 mission passed · 11 news chyron · 12 location card · 13 source tag · 14 circle callout · 15 magnifier · 16 arrow label · 17 freeze detail · 18 slow-mo replay · 19 name tag · 20 spec card · 21 before/after · 22 evolution timeline · 23 tier list · 24 versus card · 25 stat bars · 26 stat counter · 27 podium (3D) · 28 carousel (3D) · 29 poll card · 30 facecam split · 31 clip grid · 32 cinematic bars · 33 social frame · 34 time skip · 35 sunset wipe · 36 zoom transition · 37 chapter card · 38 post card · 39 headline card · 40 leak stamp · 41 comment reply · 42 preload bar · 43 phone message · 44 minimap · 45 objective line · 46 cash counter · 47 race HUD · 48 character intro · 49 follow CTA · 50 end card.

### 6.3 Film-specific objects

Built for the long-form film and reusable: the 3D lineage board (three lit year slabs, modes years/stuck/carry/tally/question), the 14-token tally (tokens coloured by side), the chapter card with a counter drum, police-report icons, focus button, honor-to-profile slider, animation tiles, the 3D pause-map board with fog of war (map cold open).

### 6.4 Using a component

```bash
cd gta/39-comparison-split/b
# edit CONFIG at the top of index.html (labels, clips, timings, colours)
npx hyperframes check .
npx hyperframes render . -q high -o out.mp4                    # full frame
npx hyperframes render . --format webm -o out.webm             # transparent overlay (CONFIG bg: none)
```

---

## 7. Audio standards (both halves)

| Bus | Short-form | Long-form |
|---|---|---|
| Voice / dialogue | compressor 5:1 (thr 0.025), static gain | highpass 80 → 2.5:1 compressor → limiter 0.56 |
| Clip / game sound | from the source, dialogue-matched | 8–12 dB under VO, only `audio: game` sources |
| Music | ~13–15 dB under dialogue, per-beat cues, hard-cut at hits | 16–20 dB under while speaking, ≥ 12 in gaps, never above clip sound |
| SFX | on the visual hit ±2 frames | level with the bed, low-passed |
| Master | −14 LUFS, limiter 0.82 | −14 LUFS / −1.5 dBTP, two-pass linear loudnorm |

Always render stems and measure them (`levels.py`); never trust a number that wasn't measured on the stem.

---

## 10. Honest status (2026-11-27)

| Part | State |
|---|---|
| Scrapers, footage library, ingest, stills | built and used daily |
| Shortedit pipeline | built; 5 Shorts passed 8/10; 42–69 min each, 15-min target not met |
| Cadence scheduler, publish queue | planned |
| Long-form pipeline, gates, mix, skill | built; the 19-min film's round 14 is being re-cut to the seven rules (relist by parallel agents, then render, mix, critics) |
| 15 s long-form demo | round 3 judged 7/10, no defects; a premium v2 (earth-zoom opener, scan-and-ghost check, callouts, 3D board) is being built and re-judged |
| Component libraries | 77 long-form (≈ 60 passed), 50 Shorts components |
| UI demo | planned (§8) |

---

