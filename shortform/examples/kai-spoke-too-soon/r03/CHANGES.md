# r02 → r03 changes (kai-spoke-too-soon)

The previous plan is saved as `rounds/r02/plan.before.json`. The r01 → r02 notes are in `rounds/r01/CHANGES.md`. Lint (`--lint-only`): 0 errors, 0 warnings. Length goes from 20.63 s to 18.53 s.

New output timeline: C0 0.00 · E1 1.00 · E2 1.83 · E3 3.07 · E5 5.63 · E6 6.60 · E9 8.40 · E10 12.33 (REVEAL/HOLY 14.03) · E11 16.00 · FZ2 18.03 to 18.53. Everything from E5 on is 2.10 s earlier than in r02; everything before 5.63 keeps its r02 time.

## Changed
- **Caption sync on "GTA 6 is" (the hard defect, r02 12.63–13.10, now 10.53–11.00).** Scribe gave "VI" a zero-length token at src 90.72, and its "is" (90.80–91.24) actually covers "six is". I added `captions.shift`, scoped to `segs: ["E9"]` so no other occurrence moves:
  - "6" by +0.14 s. It is now on at 10.66–10.89, which is 7 frames instead of a 4-frame flash. "six" is heard at about 10.66–10.87 (r02's 12.76–12.97).
  - "IS" by +0.29 s, the value the caption_sync rule asked for. It is now on at 10.89–11.24. "is" is heard at 10.94 (r02's 13.04), so the caption leads by 0.05 s, inside the 0.15 s tolerance.
  - GTA holds 10.16–10.66 and WAY starts at 11.24. In `se/timeline.json` every caption holds at least 4 rendered frames and none overlap. The shortest are "I'M" and "OUT, I'M" at 3.55–3.81, which are unchanged from r02 and hold exactly 4 frames each.
- **"Five stars" masked in the hook (1.00–1.70).** I measured each SFX against the dialogue stem. The whoosh at 0 has died out by about 0.3 s, and the boom tail is about 25 dB down by 1.0. The real masker was the **rewind**. At `E1-0.32` (0.68) its loud body (local 0.45–0.62) landed at 1.13–1.30, right on "Five", only about 2.7 dB under the word.
  - The rewind moved to `E1-0.66` (0.34). Its loud part now plays at 0.59–0.99, over the rewind frames (0.70–1.00). By 1.04 only a tail about 29 dB down is left.
  - With that move, the SFX and music under "Five" (1.04–1.30) drop from about 3 dB to about 13 dB under the word.
  - The boom went from 0.4 to 0.18 and the whoosh from 0.3 to 0.25, which also helps the next point.
- **Cold open hot against the body (0–0.70).**
  - The boom was most of it. The cold-open "Holy" dialogue already measured level with the body's speech.
  - `seg_gain` has little effect here because it sits before the dialogue compressor (ratio 5). So I added a post-compressor `lifts` entry of gain 0.8 from 0 to `E1-0.1` (0.90). The cold-open audio has already faded out by 0.70, so the step falls in silence, and "Five" at 1.04 is untouched.
  - In a reconstruction from the r02 stems, the cold open's momentary peak went from −10.7 to −13.3 LUFS, against a body median of −13.4. Its integrated level went from −10.9 to −13.2, against −13.0 for the body. So it is about 2.5 dB down and now level with the body.
- **Dispatch run trimmed (r02 4.73–10.50, now 4.73–8.40).** E3's out moved from src 23.20 to 21.10 (77 frames), which drops "I repeat, vehicle is nowhere in sight" (src 21.28–23.14, r02 output 5.84–7.66).
  - The cut sits in the 20.92–21.28 gap after "gone." E5 still starts at 24.88, in the gap after "headquarters."
  - That leaves 0.21 s of air between GONE. (off at 5.67) and SUSPECT (5.67). The three lines "Vehicle's gone." → "Suspect invisible." → "Suspects have evaded pursuit." still set up the brag at 8.40.
  - The game and cam jump from src 21.09 to 24.88. The quad is on the same highway at the same framing on both sides, so it is a clean jump cut, the same kind as r02's 23.2 → 24.88 cut.
  - The stale caption `drop` for "I" (src 21.27–21.35) is removed, because no segment contains that word any more.
- **Music still ends with its beats.** Every cue is anchored to a segment, so they all moved with the cut:
  - chase 1.00 → 6.58 (E6−0.02);
  - hype from 7.20 (E6+0.6, on EVADED);
  - epic_reveal from 12.35, with its hit on HOLY at 14.03;
  - goofy at 16.05 → 17.99.
  - Police (1.83–4.69) and the E3 lift (3.07–4.59) sit before the cut and are unchanged.

## Not changed
- Everything else in the plan: hook, layout, grades, punches, pushes, payoff, bleep (now 15.51–15.96). The slur at src 103.5–103.98 stays outside every segment (E10 ends at 96.76, E11 starts at 104.82).
- Length: 18.53 s is under PLAN's 20–40 s target but inside the lint's 18–60 s window. This is the cost of the judge's trim.
- The map panel at the right edge (critique #4) is a layout/crop limit, as noted in r01.
- LRA (critique #5) is not addressed beyond the hook changes above.
- No full build was run, so `caption_sync` and the music-level rule (`lint_out`) still need to be confirmed on the next build.
- orchestrator: '6' caption shift +0.14 -> +0.05 (between the Short's transcript 10.48 and the r02 judge's spectrogram 10.66)
