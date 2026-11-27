# r02 -> r03 changes (speed-giant)

Backup of the r02 plan: `rounds/r02/plan.r02.json`. Lint (`--lint-only`): 0 errors, 0 warnings. New planned length 21.33 s (was 22.27).
Output times below are r03 times. From E1b onward everything is 0.93 s earlier than r02, because 28 frames of silence came out of E1.

## Not touched here: the missing end freeze (verdict defect, fix #1)
The builder bug that dropped FZ2 from the video track is being fixed in the builder by the orchestrator. FZ2 is unchanged in the plan: 15 frames at cam 119.48 / game 117.18, output 20.83-21.33, with the 6% punch and the scratch.

## Hook face (fix #2, output 0.00-0.70)
- **E0 cold-open cam moved from 101.00 to 104.20** (21 frames, src 104.20-104.90). The game band is unchanged: 99.85, the hug, with the 98.133 fix.
- **The face**, checked with ffmpeg grabs of the source cam:
  - 104.20-104.47: brows up, eyes wide on camera, mouth open with teeth showing. This is the "hurting" look from r02's 18.60-18.70 (src 103.43-103.53), minus the word.
  - 104.50-104.90: a clenched, teeth-bared grimace.
  - The old 101.00-101.70 looked down and away, which is the "eyes-down, mild" the judge saw.
- **No words, so no repeated caption:**
  - Scribe has `[groaning]` from 104.00 to 108.30, and the dossier marks no_speech from 104.00 to 108.38.
  - "me." ends at 104.00. RMS is about -37 dB from 104.00 to 104.45, then a groan (about -22 dB) from 104.50 to 104.95.
  - Captions skip cold segments.
  - E4b's cam ends at 104.06, so no footage repeats either.

## Slow start (fix #3, output 1.00-3.40)
- **E1 (7.80-11.12) is split into E1 7.80-9.03 and a new E1a 9.95-11.12.** This removes 0.92 s of the no_speech gap (8.92-10.08) where Jason stands with his hands on his head.
  - E1 is 37 frames, at output 1.00-2.23. "OH," still lands at 1.68, after the title clears (hook_end 1.66), and "SHIT." runs 1.82-2.36. That is about 0.6 s of "Oh, shit" past its onset.
  - E1a is 35 frames, at output 2.23-3.40. "WHAT" is now at 2.36 (was 3.28). Jason turns and the brute enters the game band at src 10.75, now output 3.03 (was about 3.95).
- **Both cuts are in silence:**
  - 9.03 is 0.11 s after "shit." ends (8.92).
  - 9.95 is 0.13 s before "What" (10.08). RMS there is about -16 dB of game noise, against the shout rising at 10.00.
- **The E1 to E1a join at 2.23 is a jump cut on both bands:** Jason goes from hands on head (9.03) to turning toward the noise (9.95), and Speed's cam jump-cuts. I checked the frame grabs and the two frames are clearly different, so it is not a stutter.
- **The lead before "Oh" is unchanged** at 7.80-8.48 (output 1.00-1.68). It can't shrink without putting "OH," under the title.
- `story.beats` "the monster" is now E1, E1a, E1b.

## Music / SFX
- I didn't change any cue or SFX. All their times are tied to segments, so they move with the cut:
  - tension runs E1 to FZ-0.04 (1.00-9.36) and still ends on the card;
  - emotional runs E3 to E4b.end+0.2;
  - busted runs from the hit (19.07) to E6+0.02.
- The rewind stays at E1-0.5, and the boom, whoosh and ding stay at 0 / 0 / 0.47. Each cue still ends with its beat.

## Not changed
- Everything else, as briefed: captions, the card (still 0→27, now at 9.40-10.50), E2-E6, the hit, the payoff and the finish.
- **The audio dip at the E3c to E4 join** (judge #4, now about 13.27-13.32) was out of scope for this round.

## For the critics to check on the render
- **The cold open's audio is quiet for its first 0.3 s** (src 104.20-104.50), before the groan comes in. The boom and whoosh at 0 sit on top of it.
- **The E1 to E1a jump cut at 2.23:** check that it reads as a cut, not a glitch.
- builder: hold segments now sample a 1.5-source-frame window, so the FZ2 freeze renders on 30 fps sources; base frame count is asserted and an output rule checks video vs audio length
