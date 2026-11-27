# Long form: idea → finished, gauntlet-judged film

Status legend: **[built]** ran here offline · **[built, needs keys/media]** the code is the one used on the real films, not re-run in this repo (needs API keys, footage or a render) · **[planned]**.

What ran offline in this repo (2026-11-27): `research/ideas.py --dry` on the synthetic sample; `longform/new_film.py` into `films/test-film` (then deleted); in that film `build/build.py --dry` + `repeats.py` + `pace.py` + `shotlist.py` on the sample edit list and the synthetic footage index (all PASS); `build/sfx_make.py`, `build/sample/make_sample_audio.py`, `build/mix.py --stems` and `build/levels.py` on stand-in audio (FAIL at `--music-db -14`, PASS at `-20`, as designed); `footage/ingest.py → split.py → merge.py → search.py → grids.py → readme.py` on a synthetic video; `gauntlet/evidence.py` on a test pattern. Not run here: TTS, Apify downloads, a full (non-dry) build, HyperFrames render, `round.py` on a real render.

## Layout

| Path | What |
|---|---|
| `research/ideas.py`, `research/IDEAS-PROMPT.md` | stage 1: research → aggregate → draft idea cards (script) → final cards (agent) |
| `longform/new_film.py` | scaffolds `films/<slug>/` from `longform/template/` with the picked card |
| `longform/template/` | the film-in-code project (see its `README.md`): build tools, gates, mix, kit, ported 3D objects, CRITIC.md, templates |
| `longform/examples/edit_example.py` | the real 19-minute film's edit list (round 14), the schema by example |
| `footage/` | the footage library tools (search, ingest, split, merge) |
| `gauntlet/` | evidence pack + critic loop shared with short form |
| `.claude/skills/longform-video-direction/` | the seven rules R1–R7, templates, cut list, self-check |
| `examples/` | worked examples (text only) **[planned in this repo: not copied yet]** |

## The 12 stages

Run from the repo root unless it says `cd films/<slug>`. Times are what the real films took.

| # | Stage | Command | In → out | Time / cost |
|---|---|---|---|---|
| 1 | Idea | `python3 research/ideas.py [--n 6]` then an agent follows `research/IDEAS-PROMPT.md`; offline: `--dry research/samples/longform_sample.json` | queries → `research/out/ideas-<date>.json` (`aggregate`, `ideas[]` with `id, title, hook_line, angle, format, evidence[], footage_plan, facts_to_source[], est_runtime, risk, status`) | script ~2–5 min (yt_search is metadata-only and free; X via Apify ≈ $0.02–0.1; Reddit free), agent ~5 min |
| 2 | Brief | `python3 longform/new_film.py idea-02 --ideas research/out/ideas-<date>.json --name my-film`, then finish `films/my-film/BRIEF.md` with the skill | card → `IDEA.json`, draft `BRIEF.md` (thesis, hook spec, segment table with point/takeaway, per-sentence see plan, pace and sound targets) | 30–60 min (agent + your approval). "The brief is finished when a stranger could cut the film from it." |
| 3 | Facts | write `FACTS.md` from `templates/FACTS.md` (web research) | claims → Say / Quotes / Can't say tables | 1–2 h for ~100 claims (the example film had 139 claims, 29 can't-say) |
| 4 | Script | write `SCRIPT.md` (`templates/SCRIPT.md`), then `python3 build/script2json.py SCRIPT.md assets/vo/chapters.json` | script → TTS text + lint (sentences > 22 words, digits, missing POINT/TAKEAWAY, runtime at 150 wpm) | 1–2 h |
| 5 | Voice | audition 5 settings on one paragraph with `python3 tts.py audition/0N <voice> eleven_multilingual_v2 '<settings>' '<text>'`; then `python3 build/voice_all.py assets/vo/chapters.json r01 '<settings>'`; `python3 build/vo_pace.py r01 r01n --target 150` | text → `assets/vo/r01n/chNN.{mp3,words.json}` | minutes. ElevenLabs bills characters: a 19-min film ≈ 17k chars; the Starter plan's ~30k/month ran out once mid-project |
| 6 | Footage library + sourcing | `footage/README.md`: `fetch_sources.py`, `split.py`, tag, `merge.py`, `search.py "<words>" --unused build/edit.py`, `ingest.py` for captures, `research/scrapers/stills.py` for free photos, then `cd films/my-film && python3 build/scenes.py` | public URLs → `footage/library/index.json` | Apify ≈ $0.03–0.6 per video; the example film ≈ $4 per chapter group of captures. Hours of tagging |
| 7 | Edit list | `cp build/edit_template.py build/edit.py`; one `CH["chNN"]` per chapter keyed to word times (`python3 build/sentences.py r01n`). Parallel: one agent per chapter group per `build/RELIST-BRIEF.md`, then `python3 build/merge_groups.py --base edit` | words + library → `build/edit.py` | the 17-chapter film was relisted by 3 agents in ~1 h |
| 8 | Dry gates | `EDIT=edit VO_DIR=assets/vo/r01n python3 build/build.py --dry && python3 build/repeats.py && python3 build/pace.py && python3 build/shotlist.py` | edit → `build/plan.json`, `repeats.txt`, `pace.txt`, `shotlist.md` (also the credits) | < 1 s per run |
| 9 | Build + render | `python3 build/build.py` (cuts footage, writes compositions), `python3 build/clipcheck.py`, `python3 build/proj.py`, `build/render_all.sh ch00 ch01 …`, `python3 build/flashscan.py renders/ch00.mp4` | plan → `renders/chNN.mp4` | ~40–50 s per chapter render (HyperFrames 0.9.72, two at a time) |
| 10 | Mix + levels | `python3 build/sfx_make.py`; music via `python3 music_gen.py cue_a assets/music/plan_example.json`; `python3 build/mix.py --stems`; `python3 build/levels.py` | plan + VO + cues + SFX + clip sound → `build/mix.wav`, four stems, `build/levels.md` | ~1–2 min |
| 11 | Master | `python3 build/assemble.py 01` (concat + mux + `round.py`) | renders + mix → `rounds/r01/film.mp4` at −14 LUFS / −1.5 dBTP, `evidence/`, `rule-check.md` | ~1 min; check it prints `normalization_type=linear` |
| 12 | Gauntlet + review folder | `gauntlet/README.md`: 4 specialists (story, motion, tech, footage-match) + judge on `rounds/r01/`, fix, next round; hand-off folder: film, BRIEF, SCRIPT, shotlist.md, gate outputs, per-note table | → `verdict.json`; pass = score ≥ 8 and no hard defects | 3–5 min per critic, 5–12 min judge; ~30 tool calls each |

## The numbers (skill rules R1–R7)

- **R1 structure:** every segment POINT (sentence 1, ≤ 20 words) → 3–6 sourced facts → TAKEAWAY (≤ 20 words, side tag); 60–90 s; no bridge sentences. Check: script2json lint, shotlist warning.
- **R2 pace:** ASL 4–6 s body, 3–4 s hook; min hold 2 s except designed splits; no plain shot > 8 s without motion; cuts within 0.1 s of the word; long slots filled by `speed` 0.6–1.0 or a pushed still, never sub-second inserts. Check: `pace.py`.
- **R3 one clip, one use:** 0 repeats, ≤ 3 marked callbacks. Check: `repeats.py` (counts take-mates and overlapping spans).
- **R4 footage shows the words:** ≥ 90 % literal matches, `see` on every slot; official → own capture → credited raw captures → free stills. Check: `shotlist.py`.
- **R5 sound:** VO first; clip sound 8–12 dB under; music 16–20 dB under while speaking, ≥ 12 dB in gaps; master −14 LUFS / −1.5 dBTP, linear. Check: `levels.py` on stems, `round.py`.
- **R6 VO:** 140–155 wpm, second person, contractions, ≤ 22-word sentences, spoken numbers. Check: `voice_all.py` wpm, script lint.
- **R7 hook:** thesis in sentence 1, proof by 0:10, named authority by 0:15, count by 0:30, ≤ 45 s / 115 words.

## Failure modes we paid for (from the real films)

- Library in/out points sit 2–4 frames past real cuts → flash frames. `scenes.py` + snapping in `cut()`, `clipcheck.py` on files, `flashscan.py` on renders; contact sheets at 1 fps never show them.
- Slots longer than the library shot (136 of ~410 in the 16-min film): `cut()` continues into the source's next shot but never into a title/logo card or an orphan < 0.2 s.
- A single-root render pre-extracts every clip (3.7 GB) and trips the 2 GB cap → render per chapter (`proj.py`). The HyperFrames history cache grew to 135 GB once; clear it.
- Overlay hosts paint under a chapter's clips unless `z-index:900` (renders only, not snapshots). Never `data-start="-0.000"`.
- Fonts bundle only when named inline in the composition's own `<style>` (Oswald, OFL). GSAP clip-path needs matching % units.
- Music "19–23 dB under" was never measured: the stems showed it AT speech level. Measure stems, never trust a remembered number. sidechaincompress thresholds 0.25+ never trigger on a −17 LUFS VO; use 0.05–0.08.
- A VO limiter at 0.95 forces loudnorm into dynamic mode ("VO sounds limited"); keep the ceiling at 0.56.
- After every `adelay` add `asetpts=N/SR/TB` or a trimmed clip plays at 0 s.
- Bright instant-attack SFX read as gunshots; keep hits low-passed and level with the bed.
- Critics converge at 7–8 by round 3 and then contradict each other; the big changes came from the human at round 1–2. Show the hook early, with ~5 curated options.
- Apify drops long downloads (> ~5 min at 1080p) after 20–55 min.
