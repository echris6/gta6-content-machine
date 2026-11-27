# Judge critique: r14 (score 8, pass)

## Ranked fixes (nitpicks only)
1. **26.73-27.0:** "that car was so slow" plays over full-colour, pre-arrest riding footage, so for a beat it can read as an escape. Add a rewind whoosh, or a short replay or desat tag that clears by SLOW. (28.27).
2. **12.67-13.67:** the 10 SECONDS LATER card blurs Speed's face for 1.0 s. Cut that to 0.4 s or less.
3. **18.37-19.70:** the taser band is neutral now, but still washed out, with a red-cyan fringe on the lane lines. Halve the split.
4. **Minor:**
   - 23.84-24.34: the heard "no." has no caption.
   - A thin red rule crosses the gameplay at BUSTED in and out (23.80 and 26.63).
   - The cam at 9.7-10.9 is soft at full size but fine on a phone.

## r14 changes, verified
- **Taser:** gameplay chroma U is 124-127 and V is 126-129 (neutral is 128). The teal is gone.
- **Jolt:** the flash is on frame 600 (20.00 s; luma 124 → 162 → 142 → 133). The thud starts in the 19.95-20.00 window (−1.8/−1.6 dBFS), so they land together. Nothing is left at 19.68.
- **"OFF.":** GET runs 23.43-23.53 and OFF. runs 23.57-23.80 (8 frames): readable, and clear of the BUSTED text. The source scribe has "Get off.", so the wording is right.
- **Head crop:** in src/arrest.mp4 (about 24.6-27 s), his head leaves the top of the small webcam window, with the overlay above it. Source-limited; accepted.

## Specialist spot-checks
- **Tech, soft cam:** confirmed.
- **Story, B-roll ambiguity:** confirmed (fix 1).
- **Captions, sync:** SLOW. comes in 0.03 s after the heard word.

## Hard defects
None. 0 clipped samples, −13.8 LUFS and −1.5 dBTP. No flagged frames, and captions stay inside the safe zone.
