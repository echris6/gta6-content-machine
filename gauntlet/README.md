# Gauntlet: the critic loop (shared by short form and long form)

A builder makes the thing; fresh critics who never saw the build judge only the output against the brief and the niche's best; the builder fixes; repeat until it passes.

```
render → master (−14 LUFS / −1.5 dBTP) → evidence pack → specialists in parallel → judge → verdict.json
  ▲                                                                                      │
  └── fixer: every hard defect + ranked top fixes; CHANGES.md; anything mechanical becomes a lint/gate ◀┘
stop: score ≥ 8 and no hard defects, or the round cap (3 per pass for long-form demos; 2 on taste-only fails for Shorts)
```

## Files
- `evidence.py` **[built, ran offline here]** `python3 gauntlet/evidence.py VIDEO OUTDIR [--no-scribe]` (needs numpy, pillow, ffmpeg; Scribe transcript needs ELEVENLABS_API_KEY). Writes `INDEX.md`, `sheets/` (0–3 s every frame, 10 fps flip sheets, 2 fps contact, phone-size), `cuts/`, `frames/`, `audio/` (waveform, 50 ms levels, ebur128), `captions/` (with Scribe), `stats.json` (flash/black/white frames, freezes, silences, clipping). ~7 s for 15 s of video. This is the shared copy; the film template's `round.py` calls it (and falls back to `shortform/evidence.py`).
- The critic brief per film: `films/<slug>/CRITIC.md` (from `longform/template/CRITIC.md`).

## Roles
- **story**: hook (thesis by 0:05, proof 0:10, authority 0:15, count 0:30), point→takeaway per segment, pictures landing on their words, claims match FACTS.md, payoff, music fit.
- **motion**: cut rhythm (ASL 4–6 s body), entrances/exits, splits, typography, colour, template defaults.
- **tech**: render faults, type floor, title-safe, logos/menus, audio (loudness, music under VO, SFX on hits).
- **footage match** (long form): ≥ 15 shotlist rows checked against `see` within ±0.25 s, unmarked reuse, holds, stills pushing, NAT sound placement. Shorts use **captions** instead of motion.
- **judge**: reads the specs and the previous CHANGES.md, looks at the hook sheet, contact sheet and ≥ 4 flip sheets, spot-checks ≥ 2 claims, overrules only with evidence.

## verdict.json
```json
{"score": 7, "subscores": {"hook": 7, "story": 8, "matches": 6, "motion_craft": 7, "typography": 8, "footage": 7, "audio": 7},
 "defects": [{"t": 0.0, "what": ""}], "top_fixes": ["12.44-13.16: …"], "pass": false}
```
Pass = score ≥ 8 and `defects` empty. 8 = holds its own next to the reference channels; 7 = good but template-grade or one real weakness.

**Hard defects (cap at 6):** a claim FACTS.md doesn't support; invented geography; unreadable or overlapping text on a settled frame; a visual beat > 0.25 s off its word; flash/black/white frames that are the edit's fault; clipping; logos or game menu chrome; another creator's edited material, watermark, face-cam or audible licensed music; an unmarked reused clip; a broken render.

## Running it with Claude Code (subagents)
1. `python3 build/assemble.py NN` (or `python3 round.py NN renders/rNN.mp4`) → `rounds/rNN/`.
2. Spawn the specialists in parallel, each a fresh agent with this prompt: "You are the <role> critic. Read only `films/<slug>/rounds/rNN/` and `films/<slug>/CRITIC.md`. Span: <0–50 s / whole film>. Tool budget ~30 calls. Write `rounds/rNN/spec-<role>.md` (< 300 words, timestamps, sub-scores). Never read build/, compositions/, other rounds, .env. Delete temp frames."
3. Then the judge (fresh agent): "Judge per CRITIC.md; read the spec files and rounds/r(NN-1)/CHANGES.md; write verdict.json + critique.md."
4. Fixer (you or an agent): fix defects and top fixes, write `rounds/rNN/CHANGES.md`, turn every mechanical complaint into a gate. Re-render, next round.
Economics: ~30 tool calls and 70–150k tokens per critic; an unbounded tech critic once burned 16M tokens on a 19 s film. Critics can't hear: measure stems yourself.

## Worked example: the 15 s "Vice City is Miami" demo
r01 **6** (no defects; title covering labels, board read-time, bed 24 dB under) → r02 **6** (payoff words buried by the drop, line draw-on pops) → r03 **7** (no defects; thesis pair reads as two cities, Keys retime stutter) → premium v2 rebuild → r04 **6** with 2 hard defects (a ruler-straight coastline FACTS doesn't support; overlapping text on the settled end frame). Lesson: a rebuild resets the score; facts discipline applies to shapes on a map too.
