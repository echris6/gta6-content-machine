# shortform/ — a viral GTA 6 clip in, a reviewed 9:16 Short out

The AI never edits pixels. It writes an edit plan (`plan.json`); a deterministic builder renders that plan in about a minute; mechanical rules check the plan and the render; then blind AI critics judge the result, a fixer edits the plan, and the loop repeats until a judge passes it (8/10, no hard defects).

Status: **[built]** perceive, build, lint, evidence pack, round staging, audio-library generator · **[built, run by agents]** director, critics, fixer, judge (Claude Code agents with the prompts in `RUNBOOK.md`) · **[partial]** `new_short.py` (wraps the real steps; not yet run end to end in this repo layout) · **[planned]** full-frame layout (`--layout full`), the cadence scheduler, a publish queue, automatic chaining of the agent steps.

## The flow, step by step

| # | Step | Command | Input → output | Time |
|---|---|---|---|---|
| 0 | Find clips | `./machine short --window day\|week\|month` (= `python3 research/viral.py --window week`) | dated searches on X / TikTok / YouTube → `research/out/viral-<date>-<window>.json`, a ranked table | 1–3 min |
| 0b | Pick one | `./machine short --window week --pick 3` | queue row 3 → `shortform/inbox/<platform>-<author>-<id>.mp4` + `.json` (metadata, credit line) | ~1 min |
| 1 | Perceive | `python3 shortform/new_short.py shortform/inbox/<clip>.mp4 --id <name> [--streamer <handle>]` | clip → `shortform/edits/<id>/src/clip.mp4`, `dossier/clip/{dossier.json, scribe.json, curves.csv, sheets/}`, `src/clip.scribe.json` | ~1.5 min |
| 2 | Director (agent) | prompt printed by step 1 (also in `RUNBOOK.md`) | dossier + sheets + `PLAN.md` → `shortform/edits/<id>/plan.json` | 3–7 min |
| 3 | Build + lint + evidence + stage | `python3 shortform/new_short.py --id <name> --build` | plan → `se/out.mp4`, `se/lint_plan.md`, `se/lint_out.md`, `se/evidence/`, `rounds/r01/` | 1–1.5 min |
| 4 | 3 specialists (agents, parallel) | prompts in `RUNBOOK.md`, rules in `CRITIC.md` | `rounds/r01/` → `spec-story.md`, `spec-captions.md`, `spec-tech.md` | 3–5 min each |
| 5 | Fixer (agent) | `RUNBOOK.md` | specs + rule-check → edited `plan.json`, `rounds/r01/CHANGES.md` | 2–9 min |
| 6 | Rebuild + judge (agent) | `python3 shortform/new_short.py --id <name> --build --round 2`, then the judge prompt | `rounds/r02/` → `verdict.json`, `critique.md` | 2–12 min |
| 7 | Repeat 5–6 once if needed | stop after round 2 on taste-only failures | | |

The individual tools, if you want them without the wrapper (all run from the repo root):

```
python3 shortform/perceive.py SRC.mp4 OUTDIR [--streamer NAME] [--scribe-json PATH] [--no-cache]
python3 shortform/build.py EDIT/plan.json --lint-only            # plan rules only, no media needed
python3 shortform/build.py EDIT/plan.json --evidence EDIT/se/evidence
python3 shortform/round.py EDIT/plan.json NN                     # stage rounds/rNN for the critics
shortform/stage.sh EDIT_ID NN                                    # build + evidence + stage, logs timing
python3 shortform/critic/evidence.py VIDEO OUTDIR [--no-scribe]  # the critics' evidence pack on any video
python3 shortform/assets/fetch_audio.py [--list]                 # generate the music/SFX library (once)
```

## What each step does

**0. Find clips (`research/viral.py`).** Builds dated searches for the window (X: `"<q> filter:videos min_faves:N since:DATE -filter:replies"`; TikTok: hashtags + queries, filtered on `createTime`; YouTube: Shorts-band search with the upload-date filter, then `yt_meta.py` for dates/likes/followers). Normalises every hit to one schema, scores it (views per hour, engagement, views ÷ followers, raw-ness), merges reposts of the same clip, prints a table and writes the queue. See `research/cadence.md` for windows and volumes. **Pick the raw upload**: the editor rejected a vertical 720p repost with a caption bar; the clip to edit is the streamer's own 1920×1080 upload, which is why reposts are merged under the rawest copy.

**1. Perceive (`perceive.py` + `perception/`).** Writes `dossier.json`: the Scribe transcript with word timings and a streamer/NPC guess per word (from mouth motion), the layout (facecam rect, gameplay crop, overlays to avoid; cached per streamer in `layouts/`), impact frames, loud moments, silences, game screen effects with per-frame luma/colour curves, moments the face leaves frame. Plus contact sheets the director must look at. Three layouts ship: `ishowspeed.json`, `kaicenat.json`, `bigfoot-streamer.json`.

**2. Director.** An agent writes `plan.json` following `PLAN.md`: story template and beats (one feeling each), segments cut on word boundaries, the stacked layout (cam 1080×664 over gameplay), treatments (grade, push, punch, jolt, slow-mo hit, freeze), captions, components, music cues per beat, SFX. Hook rule: frame 0 already shows the arresting moment and a 3–5 word premise title. 20–40 s.

**3. Build (`build.py`, `se/`).** `video.py` (ffmpeg base cut and layout), `comps.py` (renders the five builder components in `components/` with HyperFrames, `bg:none` to alpha webm, and splices them), `captions.py`, `audio.py` (mix), `assemble.py`, `lint.py`. Renders are cached by content hash, so a fix only re-renders what it touches.

**Lint rules** (every mechanical critic complaint became one): caption under the title, caption on screen < 4 frames, lone fragment, cut inside a word, jolt without an impact SFX, music outside 10–18 dB under speech, a cue running > 0.6 s past its beat, an unfixed game screen effect, `grade_pop`, length outside 18–60 s, no hook on frame 0; on the render: loudness −14 ±1 LUFS, true peak ≤ −1 dBTP, single-frame flashes, unplanned freezes, and `caption_sync` (every caption vs a fresh transcript of the Short, ±0.15 s).

**4–6. The gauntlet.** See "Critics" below.

## Rules that are not negotiable

- **Story first, no components for their own sake.** A clip is worth a Short when something happens to someone: setup → conflict → consequence → reaction → punchline. Emotion comes from grade, motion, music and SFX, one treatment per beat. The streamer's real reaction is on screen, in sync, at the payoff. Graphics only when the story needs them (a time skip, cops arriving, the defeat banner). A name pill and a wanted-stars card were rejected by the editor as "there because the library had them".
- **Audio.** Transcripts come from ElevenLabs Scribe (`/v1/speech-to-text`, `scribe_v1`, word timestamps, diarize). Dialogue runs through one compressor (threshold 0.025, ratio 5) so NPC lines sit ~3 LU under the streamer; static gain staging to −16 LUFS (never dynamic loudnorm: it buried a punchline by 10 dB); music cues at a −18 LUFS stem, **13–15 dB under the dialogue** (lint allows 10–18), ducked with sidechaincompress (threshold 0.05, ratio 3), one cue per beat, hard-cut at the hit, a mood cue ends with its beat; master −14 LUFS, limiter 0.82. Profanity is starred on screen and bleeped; slurs are dropped and bleeped. Critics can't hear: the music level is measured on the stem, not judged by ear (music once sat 24 dB under and no critic flagged it).
- **No raw clips, no licensed audio in the repo.** `inbox/` and `edits/` are gitignored. Credit the original poster when you publish (the `--pick` step prints the credit line).

## Critics (Claude Code agents)

Run from Claude Code with the Agent tool; the exact prompts are in `RUNBOOK.md`, the rules in `CRITIC.md`.

1. **Three specialists in parallel**, each a fresh agent that reads only the round folder (`short.mp4`, `evidence/`, `BRIEF.md`, `rule-check.md`) and never `plan.json`, `se/`, other rounds, `.env` or key files. Roles: **story** (hook, pacing, emotion, need for each graphic, music fit), **captions** (sync vs the words heard, readability at phone size, speaker colours, safe zone), **tech** (framing, softness, freezes, flashes, loudness, peaks, pops, SFX on hits). Each writes `spec-<role>.md` (< 250 words, timestamps, 1–10 sub-scores, hard defects) and deletes its temp frames (one session filled 53 GB).
2. **Fixer** edits `plan.json` for every defect and the useful findings, skips source limits with a reason, runs `--lint-only`, writes `CHANGES.md`.
3. **Judge** (fresh) on the rebuilt round: reads the specs and CHANGES.md, looks at the hook sheet, contact sheet and flip sheets itself, spot-checks ≥ 2 claims, writes:

```json
{"score": 8, "subscores": {"hook": 8, "story_pacing": 8, "graphics": 8, "captions": 8, "layout_footage": 8, "audio": 8},
 "defects": [{"t": 0.0, "what": ""}], "top_fixes": ["", "", ""], "pass": true}
```

**Pass = score ≥ 8 and no hard defects.** Hard defects cap the score at 6: stuck/overlapping text, captions > 0.15 s off, flash/black/white frames that are the edit's fault, clipping, text outside the safe zone on a settled frame, a broken render.

## Inputs and outputs (file shapes)

- `shortform/inbox/<name>.mp4` + `<name>.json` (the queue row: platform, id, url, author, views, score, parts, raw_notes …).
- `shortform/edits/<id>/plan.json`: see `PLAN.md` § Plan format (id, fps, sources {name: {file, transcript}}, dossiers, layout, story, events, segments, captions, components, finish, audio).
- `shortform/edits/<id>/se/`: `out.mp4` (1080×1920, 30 fps), `timeline.json`, `lint_plan.md`, `lint_out.md`, `cache/`, `evidence/`.
- `shortform/edits/<id>/rounds/rNN/`: `short.mp4`, `evidence/` (INDEX.md, sheets, cuts, captions, frames, audio, stats.json), `BRIEF.md`, `rule-check.md`, `spec-*.md`, `CHANGES.md`, `verdict.json`, `critique.md`.
- `shortform/assets/library.json`: `[{id, kind: music|sfx, file, tags[], description, prompt?, duration_s, lufs, true_peak_db, hit_s, onsets_s?, onsets_db?, lead_silence_ms?, source}]`. The shipped file lists the measurements of the original takes; `fetch_audio.py` rewrites it for your takes.

## Folder map

| Path | What |
|---|---|
| `new_short.py` | the entry point (wraps perceive → director prompt → lint → build → evidence → round) |
| `perceive.py`, `perception/` | the clip reader (numpy, scipy, opencv, pillow, requests) |
| `build.py`, `se/` | the builder and the lint (stdlib; ffmpeg + `npx hyperframes`) |
| `round.py`, `stage.sh` | stage a critic round |
| `critic/evidence.py` | the mechanical evidence pack (numpy, pillow) |
| `PLAN.md`, `CRITIC.md`, `RUNBOOK.md` | director guide, critic guide, agent prompts |
| `components/` | the five builder presets (hook, captions, police, timeskip, banner) + `_shared/` fonts (Archivo, Barlow Condensed, Inter, JetBrains Mono; all OFL) and the `look` kit. The wider component library is the separate repo linked as `components/` at the root. The presets' sample-footage backgrounds are not shipped; `se/comps.py` swaps in black placeholders (they are hidden in every builder render). |
| `layouts/` | cached facecam layouts per streamer |
| `assets/` | `library.json`, `build_library.py`, `fetch_audio.py` (audio is generated, not shipped) |
| `examples/` | the five passed Shorts as text: plans, per-round BRIEF, rule-check, specs, CHANGES, verdicts, critiques, timing logs (no media, no transcripts) + `synthetic/` for an offline lint test |
| `inbox/`, `edits/` | your downloads and edits (gitignored) |

## Setup

- Python 3.9+, ffmpeg with `minterpolate`, `zoompan`, `ebur128`, `sidechaincompress`, `acompressor`; Node 20+ for `npx hyperframes@0.8.162` (the version this builder was validated on; `HF_VERSION=0.9.72` to override).
- pip: `numpy opencv-python scipy pillow requests` (perceive + evidence). The builder and lint are stdlib.
- Keys in `.env`: `ELEVENLABS_API_KEY` (Scribe, SFX, music), `APIFY_TOKEN` (search + downloads).
- Once: `python3 shortform/assets/fetch_audio.py` generates the 17 music cues and 31 SFX from their prompts (ElevenLabs credits; check `python3 shortform/assets/build_library.py credits` before and after). Your takes will differ from the originals; files that fail the library's checks (loudness, clipping, duration, lead silence) are left out of `library.json` and can be re-rolled with `--force --only <id>`. Without ElevenLabs, put your own files in `shortform/edits/<id>/sfx|music/` and set `"assets": {"sfx": "sfx", "music": "music"}` in the plan.

Offline check that runs today: `python3 shortform/build.py shortform/examples/synthetic/plan.json --lint-only` (a made-up plan and transcript; it prints 0 errors and 2 `cut_mid_word` warnings by design). Delete the `se/` folder it writes afterwards.

## Results so far

| Short | Length | Rounds | Wall time | Verdict |
|---|---|---|---|---|
| speed-scooter (streamer steals a mobility scooter, gets arrested) | 29.3 s | 14 (hand-held; the system was built from these lessons) | ~3 h | 8/10 |
| kai-spoke-too-soon | 18.5 s | 3 | 42 min | 8/10, no defects |
| speed-giant | 21.3 s | 3 | 43 min | 8/10, no defects |
| bigfoot-chase | 18.3 s | 3 | 44 min | 8/10, no defects |
| kai-bugged-escape | 21.2 s | 4 | ~69 min | 8/10, no defects |

Score paths: speed-scooter 6 → 6 → 6 → 7 → 7 → 8 → 7 → 8; the calibration clips went 6–7 → 8. The 15-minute target is **not met**: the slow steps are the LLM steps (director 4–7 min, critics 3–5 min each, fixers 4–9 min, judges 5–12 min). Builds are 33–91 s.

## Costs (per Short)

- Search: Apify X scraper (per result, ≤ 60 per query) + TikTok scraper (~$1.70 per 1,000 results); a week run is a few hundred results. YouTube search/metadata is free.
- Download: X mp4 direct (free); TikTok via the actor's download add-on (charged); YouTube via Apify downloader (~$0.03–0.6 per video).
- ElevenLabs: Scribe on the source clip and once per round for the evidence pack (a 2-minute clip is a few minutes of transcription). The audio library is a one-time cost.
- LLM: ~5–8 agent runs per Short (director, 3 specialists, fixer, judge, sometimes a second fix + judge), 70–150 k tokens each.

## Failure modes

- **Disk**: renders need ~6 GB of temp frames; `stage.sh` refuses to build with < 8 GB free. Critics must delete their frame dumps.
- **Scribe quota** out: perceive stops; pass `--scribe-json` with an existing transcript, or wait for the reset. evidence.py skips the caption sheets without a key (the captions critic then has less to go on).
- **Collapsed Scribe timings** on overlapping speakers: `caption_sync` flags them; fix with `captions.shift` or `drop`.
- **Game screen effects** (taser bleach, flashes) read as a "blown grade": every luma-jump effect on the gameplay band needs `fix {auto:true}` or an `effects_ok` entry; lint errors otherwise.
- **30 fps sources**: slow-mo is motion-interpolated (minterpolate); check for artefacts.
- **The face leaves the cam window**: a source limit; the fixer skips it with a reason.
- **New streamer layout**: perceive detects it; check `sheets/layout.png` and `sheets/cam.png` before trusting it.
- **Critics disagree at 7–8**: never reverse a deliberate choice for taste, only for a defect; stop after round 2 on taste-only failures.
- **HyperFrames CONFIG**: a `//` comment before a trailing comma silently breaks a component render (the raw plate shows).
- **Regenerated audio**: hit times differ from the original takes, so the example plans' SFX/music offsets will not land exactly; they are reference material, not one-click rebuilds.
