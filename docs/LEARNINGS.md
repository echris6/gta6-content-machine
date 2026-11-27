# LEARNINGS — everything we learned editing video in code (2026-10-15 → 2026-11-24)

One context file for the whole codebase: the AI component library, the GTA 6 Shorts library, the GTA-niche library, the GTA 6 map cold open, the viral Short pipeline, the Shortedit system, and the 16-minute "GTA 6 is RDR2's systems inside GTA 5's world" long-form. Every rule below was paid for by a rejected render, a failed critic round, a crash or a director note. Paths are relative to `<local path> Editing Components`.

Sources merged here: the project memory notes, every `DECISIONS.md` / `SUMMARY.md` / `CRITIC.md` / `BUILDER.md` / `OWNER.md` in `films/`, `tools/`, `gta/`, `gta6/`, `library/`, the round critiques and verdicts, the playbook `<your output folder>`, and the session logs from 2026-11-21 to 2026-11-24.

---

## 0. The ten rules that matter most

1. **Footage first, and footage that shows the words.** Official game footage carries at least half the runtime of a GTA film (part 1 of the long-form is ~90%); every sentence gets a picture of the thing it names, official first, then own or public gameplay captures where the library has no shot of it; one clip, one use. A designed object is connective tissue between real shots, never the show. the editor: "half the video is just the map." the reviewer: "showing what is being said… one clip, only use it one time."
2. **Nothing that reads as AI.** No stacked stat cards (kicker + big number + caption), no node-and-line diagrams, no abstract metaphor objects. If a graphic needs the voice-over to be understood, it fails ("I don't even get what that is"). Show the claim the way the niche shows it: same-scale shapes, map pieces, a chip, the real quote.
3. **The bar is 8/10 from a fresh blind critic, with no defects, on every variant.** 7 means "a template site could sell it" and fails. Hard caps at 6: not the creators' component, flat surfaces, timid type, fade-only motion, dashboard look.
4. **One payoff beat per object, built as a state change with light and physics.** A press, a lock-in, a fill hitting max, a light raking across a material. Hold it 1 s+.
5. **Real 3D on the payoff object breaks the 7 plateau.** MeshPhysicalMaterial + clearcoat + PMREM env, key + hemisphere, ACES; render from the GSAP proxy and `hf-seek`, never rAF; crisp DOM labels pinned to projected faces.
6. **Edit in code, not with agents writing HTML.** An edit list by voice-over word time → chapter compositions → ffmpeg mix → master. Agents are for critique.
7. **Measure before you critique.** Motion curve (cut steps ≤ 2×, no stalls), loudness, contrast, type floor, frozen frames. "Don't spend a 40-minute round on a measurable problem."
8. **Brief → script → VO → footage plan → picture → mix, in that order.** The brief fixes the thesis, each segment's point and takeaway, and the per-sentence see plan before a word is scripted (the reviewer: the direction is set "in the initial stages"). Lock the VO first; cut to its word times; the script states only sourced facts ("Say" list), attributes every opinion, and never repeats a claim on screen in the VO's words. Skill: `.claude/skills/longform-video-direction/`.
9. **Sound is heard, not scored.** Blind critics can't hear. VO first, clip sound second (8–12 dB under speech, raw gameplay captures only), music in the background (16–20 dB under while speaking, ≥ 12 dB under in gaps, no lift where a breather carries clip sound), SFX about level with the bed, no bright instant-attack hits (they read as gunshots), master −14 LUFS / −1.5 dBTP after render with `normalization_type: linear` (dynamic means the VO was limited).
10. **Show the director early, with 3–5 curated options.** The biggest changes always came from the editor at r01/r02, never from critics at r04. When he must judge by eye or ear, pre-filter to ~5 picks.

---

## 1. What the editor rejected, and the rule each became

| Date | What was shown | His words | Rule |
|---|---|---|---|
| 2026-10-15 | First 5 "Clean AI" components, serif + Inter Tight, YouTuber-style picks | "copied the YouTube guys", disliked fonts | Real AI products recreated from the real current UI, official sources only; Inter-like type; a named grid of moving tiles |
| 2026-10-15 night | Overnight frames with node diagrams, tiny cards in empty canvas | "slop"; pointed at rareui.com as the cleanliness bar | One hero object, big, tactile depth, restrained palette, precise type; craft bar, not copying |
| 2026-11-18 | 50 GTA 6 Shorts components, critic mean 7.2 | "basic as fuck, not professional or clean" | Pass mark 8+ both variants; hard caps for generic cards, soft footage, timid type, fade-only motion |
| 2026-11-18 | craft v2: big type over trailer shots | "just basic lower thirds… basic text" | Components are designed objects or systems with 10+ elements, material, light, depth, 3–6 state changes; text-over-footage as the main element is an auto-fail |
| 2026-11-18 | My invented "objects" direction | "research the top gaming videos… you are just not getting it" | Derive the list from a census of top GTA 5 / RDR2 videos (long + short), ranked by use weighted by views; show the ranked catalogue first |
| 2026-11-18 | Review page with h1, stats, categories, big tiles | "just the components"; "the shots are too big… reads like random videos" | App bar + flat list; small equal 16:9 stage tiles, 5 across; each tile is the graphic alone on a dark stage, never raw footage |
| 2026-11-19 | Speed-scooter Short with name pill + wanted stars | "there because the library had them… not good enough yet" | Story first: setup, conflict, guilt, consequence, payoff; emotion via grade, motion, music, SFX; real reaction in sync at the payoff |
| 2026-11-19 | Music at ~24 dB under, then ~10 dB under | "there's no music" / "a bit loud" | 13–15 dB under dialogue; a mood cue ends with its beat |
| 2026-11-20 | Cold open r04, 80% map | "half of the video is just the map" | ≥ 50% official footage |
| 2026-11-20 | r05 | "not smooth, pacing is off" | One energy curve: every cut ≤ 2× speed step, no stalls (`motion_curve.py`) |
| 2026-11-20 | Brian stock voice, fragment-and-pause script | "doesn't sound natural", "feels AI-like" | Todd (PVC `g14YnDYCsy3k7XLlcKlO`, multilingual v2, stability 0.4, similarity 0.8, style 0.15); flowing spoken paragraphs |
| 2026-11-20 | 12 more voice samples | "not too many, get really good 5 samples" | ~5 curated options, pre-filtered |
| 2026-11-20 | 2× size stat card | "I don't like this component. Feels like AI." | No kicker/number/caption stacks; show size as same-scale map pieces; prototype 3–4 stills over real footage and let him pick |
| 2026-11-20 | LEONIDA title 145 px low | "Why is LEONIDA not centred?" | End titles at the exact frame centre |
| 2026-11-20 | SFX at critic-recommended +4–6 dB over bed | "too loud"; "a bullet sound" | SFX level with the bed (−6 dB by ear); low-passed, slow-attack hits; confirm the timestamp before changing a sound |
| 2026-11-24 | Lineage board "stuck" mount: navy slab, two green pucks, STUCK | "it looks like slop. I don't even get what that is." | No abstract metaphor objects. Cut the mount; illustrate the line with footage + the real quote. Keep the board only where the years/games are literal |
| 2026-11-24 | Library 71–73 only lightly critiqued | "why are the components so bad? You didn't run the gauntlet." | Every new component goes through the full owner loop (fresh blind critic per round, up to 3 rounds, sticky locks) before it ships in a film |
| 2026-11-26 | r13 of the 16-min long-form (the reviewer's review) | "each segment starts with the point and then gets broken down until there's some sort of takeaway or conclusion" | Segment template point → breakdown → takeaway with a side tag; set in the brief before scripting; the ledger stated honestly |
| 2026-11-26 | r13 | "cut a little bit too fast… allow clips to be shown for longer, with less cutting… slow down images or videos to match it to the beat of the voiceover" | ASL 4–6 s body, 3–4 s hook, min hold 2 s, cuts on the word; retime or a pushed still, never a sub-second insert; `build/pace.py` gate |
| 2026-11-26 | r13 | "it's repeating a lot of clips. We generally only want to use one clip one time in the video" | 0 repeats across the film, ≤ 3 listed callbacks; expand the library instead; `build/repeats.py` gate |
| 2026-11-26 | r13 | "showing what is being said… research keywords or Google searches that pull up those videos… copyright-free or license-free sites that have images… official trailer footage or photos" | Per-sentence see plan and query list in the brief; official → own → public gameplay captures (credited) → free stills; `build/shotlist.md` is the review artifact and credits |
| 2026-11-26 | r13 | "the music is a little bit too loud… the voiceover at the forefront, the clips if they're going to have stuff you can hear, the music in the background" | Four stems; music 16–20 dB under while speaking, ≥ 12 under in gaps; clip sound 8–12 under; no lift where clip sound exists; `build/levels.py` gate |
| 2026-11-26 | r13 | "a more casual pace… speak more casually, more conversationally… make the voiceover feel a little bit more prominent" | 140–155 wpm (Todd at speed ~0.92), second person, ≤ 22-word sentences, signposts; light VO chain before the mix |
| 2026-11-26 | r13 | "the hook is pretty weak. It doesn't really get to the point… GTA VI is half Red Dead II and half GTA V… more simple and attention-getting" | Thesis in sentence one, proof by 0:10, authority by 0:15, count by 0:30, hook ≤ 45 s |
| 2026-11-26 | r13 | "it's the skill of organizing the video and receiving the creative direction… in the initial stages when giving the instructions" | Direction lives in `BRIEF.md` before the script; skill `longform-video-direction` with a dated cut list and a self-check |

---

## 2. Pipelines, end to end

### 2.1 Long-form film in code (`films/gta6-rdr2-gta5/`)
- `build/edit.py`: the whole edit by VO second. Per chapter: `card`, `vo_off` (3.1 with a card, 0.3 for the hook), `tail` (0.6; longer tails become breathers), `inserts` (breather holes in the VO), `cue`, `shots=[(vo_t, shot_id, {off,focus})]` or `(vo_t, {"split3":{clips, focus, exit}})`, `{"split2":...}`, `{"lineage":{"mode"}}`, and `gfx=[(from, to, {type...})]`. Helpers: `PILL(*parts, game, x, y)`, `Q(game, text, hl, outlet, by, date, …)`, `LAB(text, cls, x, y)`.
- `build/build.py`: cuts footage from `research/footage-lib` (letterbox crop via `cropdetect` on 5 midpoint frames, lanczos to 1920×1080, 30 fps, crf 16, cached as `{shot}_{off}_{dur}.mp4`), writes `compositions/chNN.html`, `index.html`, `build/plan.json` (chapters, VO segments, cues with splices, SFX events, breathers). `L(t) = vo_off + t + inserts before t`. First shot under a card starts at 1.50 (ported card's window) or 2.55.
- `build/proj.py`: one render project per chapter (`build/proj/chNN`): real copies of compositions and kit, symlinked footage/sfx/fonts, hosts rebased to chapter time, 3D boards ordered under the chapter, overlays over it.
- `build/render_all.sh chNN…`: `HYPERFRAMES_RENDER_LOCK=off`, two chapters at a time, 4 workers each, `-q looks`. ~40–50 s per chapter when the machine is free.
- `build/mix.py --music-db -13 --sfx-db -22 --carve 8 --out build/mix.wav`: the whole mix in one ffmpeg graph.
- `build/assemble.py NN`: concat → mux → `round.py NN` (two-pass loudnorm −14/−1.5, evidence pack with `--no-scribe`).
- Script and VO: `SCRIPT.md` / `SCRIPT2.md` (fact IDs per line), `assets/vo/chapters*.json` (TTS spellings: "GTA Six", "Red Dead Two", years spelled out), `tts.py NAME VOICE MODEL 'settings' 'text'` writes `.mp3`, `.align.json`, `.words.json`.
- Part 1 = 9 chapters, 9:04. Part 2 (2026-11-24) = 8 more chapters, total 970.9 s = 16:11, 17 chapters, ~410 footage cuts.
- r14 (2026-11-27) additions: `build.py` env `EDIT=<module> VO_DIR=<dir> PLAN_OUT=<path>` and `--dry` (plan only, 0.6 s); per-slot `see` / `speed` / `still` / `nat` / `callback` / `todo`; gates `repeats.py`, `pace.py`, `shotlist.py` (all take `--plan`, and read the VO word files recorded in that plan, never the env); `levels.py` on `mix.py --stems`; `merge_groups.py` folds `edit_r14_<g>.py` group files into one list. Parallel chapter agents each get their own `PLAN_OUT` and edit file; the lead merges and runs `repeats.py` across the whole film. `tally` gfx: `sides` + `at` colour and time each token by its half.

### 2.2 Cold open (`films/gta6-map-cold-open/`)
- SPEC where "every adjective is a number"; a builder agent per round; `FIX.md` briefs win over SPEC; `round.py NN renders/rNN.mp4` masters and builds the evidence pack; three critics + judge. 13 rounds for 19 s. Final r13 in `<your output folder>`.
- Cut on the music grid (100 BPM, 18 frames/beat); every transition has a cause; never fade to black; read budget ≤ 3 new labels per 2 s, each holds ≥ 1 s + 0.25 s/word.

### 2.3 Shorts (`shortform/`, `edits/speed-scooter/`)
- `perceive.py` dossier (layout, speakers, impacts, luma curves) → director `plan.json` → `build.py` → `round.py` + 3 specialist critics → fixer → judge. Pass = 8 with no defects.
- Calibration 2026-11-19: four clips passed 8/10 in 42–69 min each; the 15-minute target was not met (LLM steps are the slow part: director 4–7 min, critics 3–5 each, fixers 4–9, judges 5–12).
- Every critic complaint becomes a lint rule (`se/lint.py`) or a PLAN.md taste note: "never fix the same complaint twice."

### 2.4 Component gauntlet (`tools/gtalib/`, the most evolved)
- Owner agent per component (`OWNER.md`): stop check (`sticky_status.py`) → build round per `BUILDER.md` → **fresh blind critic in the foreground** with the exact prompt → stop check → repeat to round 3 → `tile.json`.
- `capture.sh <proj> <round> <heroA> <heroB>` with `HF_VERSION=0.9.72`: checks, renders plate (+ `bg:none` for overlays) through a 6-slot machine pool (`/tmp/gta-render-slots`), hero PNG, strips, entrance sheet, checkerboard composite, blind pair, SSIM vs previous.
- Sticky locks: a variant locks at 8+ when its render is unchanged (SSIM ≥ 0.985); a later 7 doesn't unlock, a 6 does. Without this, builders re-rolled 8s into 7s every round.
- Keep ~10 owners running at once; 12 plus nested critics hit the agent limit. Seven owners at once burned the 5-hour usage limit in ~25 minutes, twice.

### 2.5 Research and sourcing (`research/scrapers/`, `research/`)
- Census of 106 top GTA videos (one per channel) → `catalog.json` of 82 editor-added graphics ranked by use × views → 60–70 component briefs. Long-form carries the graphics; most top Shorts are light.
- Downloads only through Apify (`with_keys.sh … yt_download.py OUTDIR QUALITY IDs`; 1080p max; 1440/2160 fail). Never yt-dlp around the bot wall, never cookies. Keys live only in `.env`, sent only as headers, never echoed. Agents never read `.env` or `research/.gauntlet_keys*`. Apify streams a long record at 50–100 KB/s and drops the connection after 20–55 min, so a 1609 s 1080p file (493 MB) never arrives whole (10 tries, 2026-11-27); keep captures under ~5 min, or fetch a long one from the Apify console in a browser. `yt_search.py` returns `channel: null`; the public oEmbed endpoint (`youtube.com/oembed?url=…&format=json`, `author_name`) gives the channel without a key.
- Third-party captures: `footage/ingest.py FILE --game --key --title --creator --url --license --audio game|voice|music` → `src/tp-<key>.mp4`, split, placeholder tags, merge (fcntl lock; parallel agents safe). Check the contact sheet first (no watermark, captions, face-cam, subscribe cards). `nat: True` (clip's own sound in the mix) only on `audio: game` sources. A continuous take splits into fixed chunks with 0 scene cuts; `repeats.py` counts overlapping spans in the same file as reuse.
- Facts: `research/rdr2-idea/FACTS.md` has 139 sourced claims with exact wording and a 29-row "Can't say" table. The script may only state what is under "Say".
- Footage library `research/footage-lib/index.json`: 1,210 shots (GTA VI 372, RDR2 325, GTA V 513) from 25 official Rockstar videos. Shot boundaries are approximate: check for fades to black inside a shot and overruns into title/logo cards ("ROCKSTAR GAMES PRESENTS" leaked into the verdict chapter from `rdr2-t3-003`; `gta5-ps5ann-009` and `gta6-extlook-150` carry trailer caption text; `rdr2-t3-012` is three shots; `gta6-launch-028` fades at 2.5 s; `gta5-nextgen20-036` holds jets at its in-point).

---

## 3. HyperFrames: the gotchas that cost hours

1. **Fonts bundle only when named inline in the composition's own `<style>`.** A kit stylesheet alone leaves every label in a fallback sans. Also gate heavy builds on `document.fonts.load("700 100px Oswald")`; `document.fonts.ready` alone can resolve before unused faces load.
2. **GSAP cannot interpolate clip-path with mismatched units.** `inset(0 100% 0 0)` → `inset(0 0 0 0)` snaps. Use `inset(0% 100% 0% 0%)` → `inset(0% 0% 0% 0%)`.
3. **A cloned `<video>` is never seeked** (paints black). Every video that must play is a real `.clip` in the HTML.
4. **A single-root render pre-extracts every clip** (3.7 GB for 9 minutes) and trips the CLI's 2 GB plan cap. Render per chapter.
5. **`HYPERFRAMES_RENDER_LOCK=off`** to run two renders at once. Symlinked composition dirs are "outside the project"; symlinked media is fine.
6. **`hf-seek` carries the film's global time.** A sub-composition renders from its GSAP proxy's local time, never from the event.
7. **A sibling sub-composition host paints UNDER a chapter's clips unless it has its own z-index.** The chapter root creates no stacking context, so its videos (z-index 1…N) beat a later host sibling with `z-index: auto`. Symptom: the chapter card and its chip vanished the instant the first shot activated (1.5 s), on renders only; `snapshot` paints hosts differently and never shows it. Fix: emit `style="z-index:900"` on every overlay host, `0` on boards that belong underneath.
7b. **Never add GSAP tweens to a registered timeline after an async build.** The runtime nests the timeline as soon as the key exists; tweens added later (fonts.ready, Three.js) are missing on some parallel workers. Register synchronously with the clock proxy only and compute every motion in `renderAt(t)` (what every ported Three.js object does now, including the chapter card).
7d. **Library shots are shorter than edit slots more often than not** (136 of ~410 slots in the 16-minute film). Cutting straight from the source silently runs into the trailer's next shot; clamping leaves freezes. The rule that works: continue into the source's following shots (the trailer's own cut), but stop before any title/logo/unusable shot and never leave an orphan head under 0.2 s (that orphan is every "flash frame" a critic ever found).
7e. **Library in/out points are not cut points: snap to a scene detector.** The footage library's boundaries sit 2–4 frames past the source's real cuts, so even a 1-frame inset left 19 one-to-three-frame orphan shots in the 16-minute film (the judge's flash frames). Scan every source once (`ffmpeg select='gt(scene,0.3)',showinfo` plus `blackdetect`) into a JSON, then in the cutter start after any detected cut inside the first 0.17 s and end before any inside the last 0.17 s, and never show a fade to black (start after one, end before one, warn when that would freeze more than 0.15 s). 249 of ~290 clips moved. And cut whole frames only, with one frame of margin before the cut: a length rounded to 0.01 s leaked the next shot's first frame into 92 of 354 clip files even after the snap (`build/clipcheck.py` scene-detects every clip file and flags any cut inside its first/last 0.25 s; it is the ground truth, the render scan is the confirmation). Then run the same detector on the render (`build/flashscan.py`): any two cuts under 4 frames apart is an orphan; that scan is the gate before a critic round, since contact sheets at 1 fps never show them.
7c. **Never write `data-start="-0.000"`.** Float noise in a rebase (`st - chapter.start`) prints a negative zero; clamp to 0.
8. **The runtime treats a `<template>` sub-composition as inlined**: wrap all consts in an IIFE, never use fixed element ids, rename the root to `cid`, query inside the root.
9. **Building a single chapter must not blank the others.** `build.py chNN` used to write every other chapter with `src=""`; thirteen chapters rendered black. Cuts are cached, so always resolve every source.
10. **Disk.** The CLI's render history (`~/.cache/hyperframes/history`) grew to 135 GB and filled the disk mid-render (`ENOSPC`). Critic frame dumps once filled 53 GB. Check free space before a batch; clear history older than a day.
11. **Renderer floors frames** (`floor((t − start)·30)`): start a clip 1 frame early when a specific frame must land.
12. **CSS `mask-image` and image-based SVG filters paint one frame late after a cut**; an incoming video can paint 1 frame late at a hard cut; the runtime forces `visibility: visible` on active clip videos (hide wrappers with `opacity: 0`); an `<img>` first visible mid-render paints black (keep it painted from frame 0).
13. **Never a `//` comment before a trailing comma in a CONFIG** (`out: 1.8 // note,`): the script throws and the render silently shows the raw plate.
14. **zsh**: `$E5F:end` and `$var:s` parse as modifiers; always `${var}` in ffmpeg strings.
15. **Lint rules worth obeying:** nested timed videos inside timed wrappers (`video_nested_in_timed_element`), gradient text on split parents (`Look.fill` on leaves), text-shadow under background-clip text, glint overlays occluding text. `data-layout-allow-overflow/overlap/occlusion` where a 3D canvas sits under text.
16. **Slow motion** below ~0.6× on 30 fps footage steps visibly; `minterpolate mi_mode=blend` ghosts; play shots at 1.0× or pre-interpolate with `mi_mode=mci`.
17. **A tear** appears when a DOM layer blurs or clips a moving WebGL map; motion blur must live inside WebGL (sub-frame accumulation ≥ 32).
18. **Render speed is contention-bound:** four library renders plus a film render dropped capture to 1.6 fps and the encoder timed out after 10 minutes without a frame. Never render the film while owners render.

---

## 4. Design rules that critics and the director both held

### 4.1 Objects
- The creators' real component, in the same place, at the same scale, executed far better (vernacular + craft). Evidence frames first; `job_match` is scored.
- Materials: gradient stops, lit edges, inner shadows, contact shadows, specular, clearcoat. Flat fills with a drop shadow are a hard cap.
- One hero object, big (60–70% of frame width on 9:16), tactile depth; everything else crisp DOM.
- No glow, bloom, halos, neon, glass, lens flares, particles, 4-point sparkles, confetti, sunbursts, purple gradients, typewriter entrances, zero-thickness flips.
- Our own lettering and marks only: no GTA/Rockstar logos, no Pricedown, no platform logos, no other franchises' IP.

### 4.2 Motion
- Entrances 0.22–0.30 s `expo.out` as mask wipes (+24 px slide) or slides; opacity reaches 1 within 0.05–0.08 s; nothing ghost-fades in.
- Exits are whole-object wipe-outs `power3.in` 0.20–0.24 s with 6–8 px directional blur, cut on the zero frame; never dissolves, never half-alpha frames; ≤ 0.6 s footage-only tail.
- Stamps spring 0.6 → 1.07 → 1 (position/scale only) with a 3-frame impact and an audible hit.
- Text swaps roll through an `overflow:hidden` window; two labels stacked even one frame is a defect.
- Camera never static: drift ≥ 1% width/s; one continuous curve per shot; no reversals; labels stay inside title-safe as it drifts.
- Cut rhythm for narrated B-roll (the reviewer, 2026-11-26, supersedes the teardown's 2–3 s): ASL 4–6 s in the body, 3–4 s in the hook; minimum hold 2 s except a designed split/wipe; never a plain shot over 8 s without motion in frame (≤ 10 s with it); cuts within 0.1 s of the word that names the subject; one clip, one use; one breather per segment (2–4 s, clip sound where the clip has it); splits held 4–8 s; every cut's speed step ≤ 2×, no stalls. Gates: `build/pace.py`, `build/repeats.py`.
- Hold every read 1.2 s+; it must read within 0.6 s at phone size (640×360 / 360×640). Judge the hero frame downscaled before capture.

### 4.3 Type and colour
- One family per film (Oswald in the GTA films: 600 labels, 700 tabular numbers, 500 tags). Type floor 36 px at 1080p (cap height ≥ 26 px); 64 px+ for the key word on 9:16.
- Optical alignment to ink edges; a 20 px misalignment is a defect.
- Colour is identity, never decoration: GTA V green `#46B64F`, RDR2 oxblood `#A3262F` (text `#D9444F`), GTA VI pink `#F2558E`; navy `#181E38`, card `#0E1226`, ink `#ECEBFA`.
- Text over footage sits on a solid chip (`#0E1226` at 90–94%, 1 px white edge); contrast ≥ 3:1 measured at p90 over moving footage; no scrims.
- Safe zones 16:9: x 96–1824, y 54–1026 (title-safe x 192–1728). 9:16: x 72–936, y 230–1480; hooks y 230–620; captions y 1050–1400.
- End titles at the exact frame centre.

### 4.4 Edit grammar for comparison films
- Fixed screen geography (RDR2 left, GTA V right, GTA VI centre/result); triptych rhythm; live three-way splits with persistent game tags, winner takes the frame.
- "X BECOMES Y" chapter card + visible NN/14 progress chip after it.
- Source pills (outlet · author · date) only on claims, cleared before the next cut; quote tickets with the source's exact words, the key phrase in the game colour; the VO paraphrases.
- End on a verdict object, never a subscribe tail.
- The 30-second contract: a named authority by 0:15, the count by 0:30.

---

## 5. Audio

- VO at 1.0, Todd on `eleven_multilingual_v2` (settings above); trim pauses > 0.35 s; the `.words.json` tables are the sync reference when Scribe is out of quota.
- **Measure the stems, not the mix, and never trust a remembered number.** r07–r13 were documented as "bed 19–23 dB under speech"; `build/levels.py` on the real stems (2026-11-27) showed the bed AT speech level in eight chapters, +11 dB in the hook (the hook envelope and the +6 dB on cues B/C/D against a −22 LUFS raw VO). the reviewer's "music too loud" was literal. `mix.py --stems` writes VO/music/nat/SFX stems in one run; `levels.py` reports Δ per chapter while speaking, in gaps and in breathers and fails outside the window. Also: ffmpeg's sidechaincompress threshold compares smoothed power, so with a −17 LUFS VO key only thresholds around 0.05–0.08 carve at all (0.25–0.3 never trigger); match every VO file to the mean loudness before the chain (`--vo-match`), or loud chapters overshoot and quiet ones undershoot by 4 dB; keep the VO limiter ceiling at about −5 dBFS so loudnorm's linear gain stays under −1.5 dBTP (a 0.95 ceiling forces `normalization_type: dynamic`, which is the "VO sounds limited" complaint); after every `adelay` add `asetpts=N/SR/TB` or a clip that starts with `atrim=from:…` plays at 0 s.
- **Measure the music bus alone** (`MIX_NOVO=1 build/mix.py`), never the full mix: speech masks everything. Three critics heard "audio holes" and "music 20 dB under"; the carve was blamed first, but the bus measurement showed a hook-only envelope (`…,0.4)` after 56 s) applied to the whole bus, so every cue after the hook played 8 dB low for 15 minutes. Limit per-cue envelopes to the cue's span, gain every cue to the same LUFS before the trim, splice over a cue's quiet bars, and use equal-power (`curve=qsin`) crossfades: linear fades dip 8 dB in the middle. Keep the carve light (`threshold=0.3:ratio=2:release=80`); the bed belongs about 12 dB under speech, filling the gaps.
- Music: one cue per act; ElevenLabs `/v1/music` with a composition plan so the drop time is known; crossfade 1.6 s at chapter cards; the last cue spliced so its ending lands on the film's last second; `sidechaincompress=threshold=0.012:ratio=8:attack=12:release=300` keyed by the VO plus a static trim (−13 dB); breathers ×1.33; music 16–20 dB under speech while speaking, ≥ 12 dB under in gaps, never above the clip-sound bus (clip sound 8–12 dB under speech, from raw gameplay captures only); where a breather carries clip sound the bed does not lift (else ≤ ×1.33, ≤ −10 dB); always dump the VO, clip, music and SFX stems (`mix.py --stems`) and measure per chapter with `build/levels.py`.
- SFX from the cold open's accepted set, `lowpass=f=2500`, about level with the bed; `data-start = picture hit + 0.033 − peak time in the file`; no bright instant-attack clicks; a 5 ms fade-in on files that start hot.
- Master after the render with two-pass `loudnorm I=-14 TP=-1.5 LRA=11 linear=true`; never judge loudness on the raw render (the Todd VO is ~4.5 dB quieter); Shorts: static gain staging, not dynamic loudnorm (it buried the punchline by 10 dB).
- Trailer audio carries licensed songs and the official gameplay videos carry a narrator: those clips stay muted. Breathers carry the clip's own game sound where the clip is a raw gameplay capture (`audio: game` in the library); only where no such clip exists does the bed lift, and then ≤ ×1.33.
- ElevenLabs Starter: 4 concurrent requests; ~30 k characters a month; the quota ran out on 2026-11-21 and reset on 2026-11-24.

---

## 6. Critics: how to spend them

- Protocol: three blind specialists (story / motion / tech) in parallel on a mechanical evidence pack (`gauntlet/evidence.py`), then a judge who spot-checks ≥ 2 claims. Critics never read the plan, the build, other rounds, `.env` or the keys, and delete their temp frames.
- Economics: ~30 tool calls per critic; hook plus flagged chapters only; 70–150 k tokens each. An unbounded tech critic once burned 16 M tokens re-measuring a 19 s film.
- Give critics the verbatim quotes; otherwise a real quote gets called invented.
- Critics converge at 7–8 by round 3 and then contradict each other; never reverse a deliberate decision for taste, only for a defect, a hard cap or an evidence mismatch.
- Critics can't hear: measure music and SFX yourself.
- What critics reliably catch: fallback fonts, one-frame pops, black panes, flash cuts, pills riding across cuts, labels off safe, type under floor, frozen frames, music riding up in gaps, hot breathers.
- What only the editor catches: "feels like AI", "looks like slop", pacing that isn't smooth, music too quiet, SFX too loud or gun-like, a graphic that doesn't communicate. Show the editor at r01/r02.

---

## 7. Scores on record

- AI library v2 (2026-10-16): 150 variants, mean 6.9 (129×7, 6×8, 14×6, 1×5).
- GTA 6 Shorts v1 (2026-11-18): 100 variants, mean 7.21 (25×8, 71×7, 4×6); rejected as basic. Craft v2: 04 passed 8/8 first.
- GTA-niche library (2026-11-19): 70 built, 59 on the review page by 06:00; word-captions passed 8/8 in r03 once its payoff word became real geometry; title-sting took 8 rounds.
- Cold open: r01 6 → r02 7 → r03 6 (tear) → r04 7 → r12 7 (no defects); final r13 by director's ear.
- Speed-scooter Short: r14 passed 8/10. Shortedit calibration: four clips passed 8/10.
- Long-form part 1 hook: specialists story 5–8 / motion 5 / tech 6 on r03; judge 6/10 on r05 (hook 7, story 7, comparison craft 8, motion 6, objects 7, typography 8, footage 7, audio 6); two hard defects fixed in r07, not re-judged.
- Library 71–77 (2026-11-21–24, full gauntlet): 71 lineage board 8/8 (r05), 75 honor slider 8/8 (r03), 76 police report 8/8 (r02), 73 chapter counter 16:9 7 / Shorts 8 (r05), 77 animation tiles 16:9 7 / Shorts 8 (r03), 72 three-way split 7/7 (r05), 74 focus button 7/7 (r03). All ported into the film as Three.js sub-compositions.

---

## 8. Process lessons

- Build the pipeline once, then every change is a line in `edit.py` and a 40-second chapter render. Part 2 (8 chapters, 7 minutes) was scripted, voiced, cut and rendered in one morning.
- Prototype stills over real footage before building any object, and let the editor pick.
- Record every decision with its number in `DECISIONS.md` as you go; the summary writes itself.
- Verify renders frame by frame at the fix point (a 7-frame remnant, a 2-frame flash and an intermittent missing card were all invisible on contact sheets at 1 fps).
- Use `videoCount` in the render log as a cheap sanity check that a chapter's footage was in the composition.
- Keep the Desktop delivery folder as the single hand-off: final MP4, prototypes, SUMMARY, DECISIONS, BRIEF, edit list, critics, alternatives.
- Usage limits: parallel agents share one 5-hour budget; resume paused agents with a message, they keep their context; set a background timer for the reset.
- Set the direction in the brief, before scripting: thesis, each segment's point and takeaway, the per-sentence see plan, pace and sound targets. r13 had a precise edit and a disorganised film because the brief fixed footage share and ASL but never the structure or the picture plan (the reviewer, 2026-11-26). When a review comes in, append it to the skill's cut list and this table, and add a gate so the note cannot recur.

---

## 9. Open items (2026-11-24)

- Round 8 of the long-form (16:11) is assembled next; the hook's abstract board mounts were replaced by footage; chapter cards, the police report, Focus button, slider, tiles and the years board are the gauntlet versions. Part 2 has not been critiqued.
- Music cues A–D have never been heard; cue levels and the cue A ride-down need an ear.
- Library 9:16 variants exist for 71–77; the site/review page has not been rebuilt with them.
- Cold open: re-capture the pause map on your own console before publishing.
