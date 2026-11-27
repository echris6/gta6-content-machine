> Written for round 11 (r11). r12 = r11 + three targeted changes, listed in rounds/r12/CHANGES.md.

# spec-tech r11

## Findings
- **Stack is clean.** Cam on top (0-660), gameplay below, thin divider. No frozen spans, no flagged black or white frames, no 1-frame orphans. The paired cuts at 13.17/13.20, 14.20/14.23 and 28.80/28.83 are the counter card's in/out and a punch-in, not glitches.
- **18.9-20.0: the "4,000 volts" effect washes the gameplay out.** It turns near-white and milky, with very low contrast and RGB fringing. Trevor and the scooter melt into the road for about 1.1 s. Readable at phone size (phone_02 19s), but it looks like a blown grade, not a shock.
- **25.1-25.7: Speed's head leaves the top of the cam crop** when he jumps up (f762). This is the biggest real reaction in the video and his face is missing for about 0.5 s. The crop should go wider or follow him.
- **13.17-14.20:** both bands blur under the "10 seconds later" card, so his face is hidden for 1 s. Acceptable for a time skip.
- **Facecam is soft and blocky at full size** (upscaled stream cam, t5). Fine at phone size. Gameplay is slightly soft.
- **Audio:** -13.8 LUFS, -1.5 dBTP, 0 clipped samples, no pops at cuts, no silences, LRA 3.5. Momentary peaks reach about -8.3 LUFS on the volts hit (19.3) and BUSTED (24.6). The limiter holds at -1.7 dBFS through 24.35-24.95, so the sting is squashed but not clipped. The tail fades cleanly (-34 dB at 29.8).
- **Hits line up with the visuals:**
  - shove spike 7.40, grandma yanked 7.4-7.5;
  - volts rise 18.90, effect starts 18.90;
  - BUSTED ramp 24.2, peak 24.45, title slams 24.5;
  - clock ticks (gated 50 ms bursts) 13.25-13.9 under the counter roll.

## Defects
None.

## Sub-scores
- layout_footage: 7
- audio: 8
- sync_at_cuts: 8
