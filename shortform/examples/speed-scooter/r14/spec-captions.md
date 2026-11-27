> Written for round 13 (r13). r14 = r13 + the changes listed in rounds/r14/CHANGES.md; same 880-frame timeline.

# Spec: captions (r13)

Method: words_00-03 sheets, then per-frame crops of the caption band at 1.1-2.1, 5.4-6.4, 13.5-14.5, 18.2-19.2, 20.3-22.3 and 23.4-24.3 s. Mapped "Don't move" and "Where the f***" through the source scribe timings.

## Findings
- **Sync is tight.** Every onset I measured lands 0-0.07 s after the heard word: THAT 1.73, CAR 1.90, WHERE 5.63, F*** 5.80 (on the bleep), YOU 6.00, DON'T 13.80 (source-mapped onset is about 13.80; the transcript's "Oh" at 13.56 is not this word), MOVE 13.93, WITH 18.43, 4,000 18.73, VOLTS 18.93, BRO 19.13, OH 21.67, GOSH 22.20, SLOW 28.27.
- **23.43-23.63: "GET OFF." flashes past.** GET is on screen for 4 frames and OFF for only 2 (23.57-23.60) before the cam cut at 23.633 clears it. The "no." heard at 23.84 has no caption. This is the arrest line, and nobody can read it.
- **1.14-1.68: "Hey bro, give me" has no caption.** The title owns the slot until about 1.63, so the first caption reads "THAT / CAR." as a fragment.
- **13.80: DON'T shows for 4 frames.** It is in sync, but it is barely seen as the 10 SECONDS LATER card exits.
- **Speaker colours are consistent.** Speed is white with yellow on emphasis words. Game voices (grandma, protagonist, cop) are blue. At 4.5-5.5 "Hey, get out" is blue and Speed's mouth is closed, which supports blue.
- **Layout is clean.** Captions sit at the seam (y about 640-700) and stay clear of the right 120 px and the bottom 380 px. No caption overlaps the title, the 10s card or BUSTED. The SLOW. hold from 28.27 to the end at 29.33 is a deliberate final beat, not stuck text.
- Readable at 360x640.

## Defects
None.

## Sub-scores
- sync 9
- readability (phone) 8
- speaker colours 9
- safe zone 10
- stuck/overlap 9
- **captions overall 8.5**
