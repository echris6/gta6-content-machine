# Writing an edit plan

You are the director. You turn a raw gaming-stream clip into a plan for a 9:16 Short (`plan.json`). The builder (`shortform/build.py`) renders the plan in about a minute. The plan is the whole edit: the story, the cuts, the treatments, the captions, the graphics, the music and the effects.

**Worked example (read it fully first):** `shortform/examples/speed-scooter/plan.r14.json`. The other four passed Shorts are in `shortform/examples/` too, each with its round notes. It is an IShowSpeed GTA 6 clip that passed review at 8/10 after 14 rounds; every rule below comes from those rounds.

## What you get
- **Dossier per source clip** (`perceive.py`): `dossier.json` plus contact sheets.
  - the transcript with timings, and a streamer/NPC guess per word (from mouth motion);
  - the layout: facecam rect, gameplay crop, overlays to avoid;
  - events: impact frames, loud moments (screams), silences, game screen effects, and moments where the face leaves frame.
  - Look at the contact sheets yourself, because the dossier only says where things happen, not what happens.
- **Library:** `shortform/assets/library.json` holds music cues by mood and SFX, already level-matched (generate the files once with `python3 shortform/assets/fetch_audio.py`). `shortform/assets/audition.html` lists them with waveforms and players.
- **Components:** captions, hook, police, timeskip and banner (see Components).

## How to think: story first
1. **Find the story.** A clip is worth a Short when something happens to someone: setup → conflict → consequence → reaction → punchline. Pick a template and name the beats in `story.beats`, each with one feeling ("mischief", "guilt", "danger", "doom", "deadpan"):
   - crime-and-punishment
   - fail
   - clutch/win
   - rage
   - NPC moment
   - wholesome turn
   - prank
2. **The hook.** It decides everything.
   - Frame 0 must already show the most arresting moment and the premise title: about 3–5 words, with one keyword in gold.
   - If the best moment comes late, **cold-open** on it for under a second (`kind: "cold"`), then rewind into the start.
3. **Cut tight.**
   - No dead air and no repeats. Cut at word boundaries or in silences, never inside a word.
   - 20–40 s total.
   - The game band may show a different moment than the cam (`game_in`) when the cam's own gameplay is static, but the cam stays on its true time for lip sync.
4. **Emotion through grade, motion, music and SFX.** Give each beat ONE clear treatment, not all of them:
   - guilt: a drained, cool grade plus a slow push;
   - shock or impact: a jolt on the exact contact frame, with an impact SFX;
   - a threat line: punch in on the streamer's face on the word;
   - the defeat: a slow-mo hit with the real reaction on the cam band, and a banner.
5. **The streamer's real reaction must be on screen, in sync, at the payoff.** For a `hit` segment, `cam_cuts` play the reaction at 1x while the game runs at 0.5x. Jump-cut past any lull.
6. **Graphics only when the story needs them.** A time skip needs the timeskip card, with the number taken from the stream clock. Cops arriving can use police lights. The defeat gets the banner (BUSTED, WASTED, ...). Never add name pills, star or wanted cards, labels or anything else "because we have it". The editor rejected those.
7. **End on the punchline:** its last word as the gold payoff, a short freeze, a 6% punch-in (`finish`) and a record scratch.

## Plan format
```
id, fps (30), work ("se"), out ("se/out.mp4")
sources   {name: {file, transcript}}             transcript = the Scribe JSON from the dossier
dossiers  {name: path to dossier.json}           lets the rule check see screen effects
assets    {sfx: dir, music: dir}                 optional edit-local files; otherwise library ids
layout    {kind: "stacked", seam: 664, cam: [x,y,w,h], cam_focus: [fx, fy], game: {source: [x,y,w,h]}}
                                                 cam = dossier layout.cam.rect, game = layout.gameplay.crop.rect (per source).
                                                 The builder trims the cam rect to 1080x664's aspect around cam_focus
                                                 (fractions, default [0.5, 0.42]); check sheets/cam.png that the face stays in.
effects_ok {src: [[src_t, "why"], ...]}          dossier screen effects that are the scene, not a bleach (optional)
story     {template, beats: [{beat, segs, feel}]}
events    {NAME: time expr}                      story moments other entries refer to (FALL, TASE, ...)
segments  [ ... ]                                in order; ids are anchors for time expressions
captions  { ... }
components [ ... ]
finish    [ full-frame treatments, absolute time exprs ]
audio     {seg_gain, lifts, sfx, music, stem, duck}
```
**Time expressions:** `"E6+2.75"`, `"hit-0.04"`, `"FZ-1f"` (frames), `"FALL"`, `"end-0.25"`, `"payoff"` (the payoff word's ignite time).
- A segment id means its start on the output timeline; `<id>.end` means its end.
- `hit` is the slow-mo hit, and `end` is the total length.

### Segments
| kind | fields | use |
|---|---|---|
| normal | `in`, `out` (source s), optional `game_in` | most of the edit |
| cold | `in`, `game_in`, `frames`, `rewind_frames` (about 9) | a cold open on the payoff, rewinding into the start |
| hold | `at`, optional `game_at`, `frames` | a freeze (under a time-skip card, or the final freeze) |
| hit | `in`, `hit`, `slow_frames`, `cam_cuts` [[src_t, frames]...], `react_pop`, `interp` | 1x up to the hit, then 0.5x: real frames from a 60 fps source, motion-interpolated from a 30 fps one (`interp` mci, blend or none). `cam_cuts` frames must sum to `slow_frames`. |

Each segment can also take `fx: [...]`, its treatments. Times are segment-local seconds, and `band` is cam, game or both:
- `grade` look: `guilt`, `bw`, `tension` or `warm`.
- `push` {z0, rate, until?, fx?, fy?}: a slow push-in. Use rate 0.02–0.03.
- `zoom` {z}: a static reframe.
- `punch` {at, amt 0.13–0.17, dur 0.07–0.1, fy 0.38–0.4}: snap in on a word. Use it on the cam band.
- `jolt` {at, amt 0.07–0.08, k 4.5–5, shake 7, flash 0–0.24}: an impact on the **contact frame**. It must have an impact SFX within 0.1 s.
- `jitter` {from, to, amp 0.36, zoom 0.05}: a shock or electrocution.
- `fix` {auto: true, band: "game"}: undoes a game screen effect (a taser white-out, a flash, a colour cast) frame by frame from the dossier's measured curves. **Every luma-jump screen effect the gameplay band shows needs one** (the rule check errors without it). Critics read a raw game bleach as a "blown grade". Options: `effect` (src seconds, to pick one), `strength` (default 0.85). Don't fix the game's own scene transitions (a fade to white or black, diving under or surfacing from water, entering a building): cut around them, or list them in the plan's `effects_ok` {src: [[src_t, "why"], ...]} so the rule check accepts them. The hand form {curve [[t,k],...], contrast, brightness, saturation, cast} still works but is rarely needed.

### Captions
One word on screen at a time, sitting on the seam. Every rule here came from a review finding.
- `hook_end`: no captions until the title has cleared. The title clears at the hook's `out - trim_start + 0.28`, which is 1.63 for the defaults.
- `hot`: the keywords that land gold. Use them for the punch words, about 1 in 6.
- `npc`: rules for words not spoken by the streamer, which get blue captions. Use the dossier's mouth-motion flags, checked against the clip.
- `replace`: fix Scribe mishears, e.g. DAMN → DON'T.
- `drop`: words to leave uncaptioned: a voice buried under the streamer, collapsed Scribe timings, or a lone fragment like "TWO.".
- `off_caps`: clear a word before a card, a hit or another voice. The word still needs at least 4 frames on screen.
- `payoff`: the punchline's last word as gold 3D.
- Profanity is starred on screen and bleeped in the mix automatically.
- `shift`: [{word, segs?, by}] moves a word Scribe mis-timed (zero-length or collapsed timings) by `by` seconds. The output rule `caption_sync` checks every caption against a fresh transcript of the Short and prints the shift to use.

### Components (use only what the story needs)
| use | params | when |
|---|---|---|
| `hook` | line1 (white), keyword (gold), trim_start 0.45, out 1.8, end 2.2 | always: the premise title on frame 0 |
| `captions` | (none; it takes the caption words) | always |
| `timeskip` | hold (a `hold` segment id), lead 48, tail 18, from, to, caption | a jump in time ("10 SECONDS LATER", from the stream clock) |
| `police` | at, to (or frames) | cops arrive: red and blue light washes the gameplay band |
| `banner` | at (a `hit` segment), title, keep_cam true | the defeat or status moment, over the slow-mo hit, with the live reaction cam band kept |

### Audio
- **`sfx`** is a list of `[id, time expr, volume]`.
  - Impact SFX sit on the contact frame.
  - Use whooshes into cards.
  - A ding goes on a payoff ignite.
  - A rewind sits under the cold-open rewind.
  - A siren leads the cops in by about 0.3 s.
  - A slow-mo whoosh goes 0.04 s before the hit, and a scratch on the final freeze.
  - Volumes run 0.3–1.0.
- **`music`** is a list of `{cue, from, to, fin, fout, offset, trim}`.
  - Use one cue per beat, matched to its feeling.
  - **A mood cue ends with its beat**: never let the sad cue run into the next scene.
  - Hard-cut music at the hit, then bring a swell in under the banner.
  - Library cues are at -18 LUFS, and the mix ducks them under speech. Use `trim` (dB) per cue only to balance.
- **`seg_gain` / `lifts`** raise quiet game voices or a quiet punchline, e.g. NPC lines recorded 5 dB under the mic.

## Rules the build checks (`se/lint_plan.md`, `se/lint_out.md`)
Errors block delivery. Warnings go to the critics as known weak spots.
- **Caption errors:** a caption under the title.
- **Caption warnings:** a word on screen under 4 frames; a lone fragment.
- **Cut warnings:** a cut inside a word.
- **Sync warnings:** a jolt without an impact SFX, or an impact SFX on no visual hit.
- **Music errors and warnings:** music too quiet or too loud against the speech. It must sit 10–18 dB under, ideally 13–15. A cue running more than 0.6 s past its beat is also flagged.
- **Screen-effect error:** a luma-jump screen effect (conf ≥ 0.8) on the gameplay band with no `fix`. A colour-only cast is a warning; a cast longer than 8 s is scene lighting and is ignored.
- **Output errors:** loudness off -14 ±1 LUFS, true peak above -1 dBTP, a single-frame flash, an unplanned freeze (a freeze where the source itself is still is only a warning), or a caption more than 0.15 s off the word heard in the Short (`caption_sync`).
- **Grade warnings:** `grade_pop`, a grade or fix that changes in one frame across a cut that continues the same game shot. Ease it with a fix-curve ramp or match the looks.
- **Other warnings:** length outside 18–60 s; no hook on frame 0.

## Deliver
Write `plan.json` in the edit folder, run `python3 shortform/build.py plan.json --lint-only`, and fix every error. Then reply with a 5-line rationale: the template, the beats, the hook, the payoff, and the one treatment per beat.
