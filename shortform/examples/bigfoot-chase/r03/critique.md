# Judge: r03. Score 8/10, no hard defects, pass

No `spec-*.md` files were in the round folder, so I ran the story, captions and tech checks myself from the pack and from extra frames I pulled.

## Ranked fixes (nitpicks)
1. **IT'S BIGFOOT. has no emphasis (7.30-8.50).** He is visible, but only as a ~50 px figure crossing the road mid-frame. A short game-band punch on him at 7.55 would land the money line.
2. **Grade pop at 14.83.** Both bands brighten by about 16 luma in one frame: cam 57→73, game 94→110. The game band has no cut there. Ease it over 4-6 frames, or move it to the 15.73 cut.
3. **Music at 3.27-4.05.** chase_2 is 9.3 dB under the speech (rule-check warning), then sags to -25 to -31 dB RMS mid-run. Separately, the cam is soft and waxy throughout, smeared at x≈680-1050. That comes mostly from the source.

## r02 fixes, checked against the r03 render
- **Hook (1.00-3.27): fixed.**
  - The cam punch is real: f31 and f36 show the face clearly larger, and it holds to 1.87.
  - The run now starts at 1.90 (cut_001).
  - The only idle game footage left is 0.9 s at the pickup, under the roar (-10.7 dB) and the title.
- **Sighting (9.4-11.17): fixed.**
  - Compared side by side with r02 at f288, f300, f312 and f320, the game band is visibly lighter. Bigfoot reads as a hairy figure, not a black blob.
  - At 10.4 he is whole at the left edge.
  - Luma ramps smoothly (101→73→93) with no step at 9.4.
- **Payoff (17.11-18.30): fixed.**
  - The game punch at 17.11 enlarges him as he turns to camera with a deadpan face (17.4-18.3), under WHAT?.
  - The cam is at its base profile framing.
  - The audio fades to -51 dB at 18.25, so there is no digital-silence tail.

## Still good
- **Cold open:** Bigfoot is in frame 0, the title reads, and the RGB-split rewind into 1.0 is clean.
- **Captions:**
  - WHAT 2.03/2.02, HUH? 4.83/4.80, IT'S 7.30/7.30, BIGFOOT. 7.57/7.54, HEY 10.90/10.90, YOU 13.90/13.96 and WHAT? 17.13/17.14 (shown/heard, in seconds) are all within 0.06 s.
  - They are inside the safe zone and don't cover his mouth.
- **Audio:** gunshots peak at -1.6 to -1.8 dB at 12.50-13.75, on the muzzle flashes. Loudness is -13.6 LUFS and -1.4 dBTP, with 0 clipped samples and 0 flash frames.
