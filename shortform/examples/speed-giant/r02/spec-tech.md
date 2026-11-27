# spec-tech (r01)

## Findings
1. **0.0-1.0 s and 16.6-19.0 s: payoff footage is the softest in the video.** Hook frame and the hug beat use a very tight crop of the 1920x1080 source, plus blur and RGB split. Gameplay-band sharpness (Laplacian) is 5-125 here, against 300-700 for the mid-section (7-8 s, 13-16 s). The two shots that sell the premise are mush at phone size. 19.7-20.2 adds RGB split and blur on the same hug, softening it again.
2. **15.17-15.25 s: audio dropout at the cut.** RMS ramps from -13.5 to -42 dB for about 80 ms between "hug him?" and "I feel bad". This audible hole is the flagged "pop" (13.5x). The bed does not carry across the cut.
3. **12.40 s: hard audio onset.** The time-skip card exits from -70 dB to -20 dB inside 10 ms with no fade-in (flagged pop 19x). A possible click. Use a 5-10 ms fade.
4. **15.20→15.23 s: visible gameplay jump cut.** Same pose, shifted camera, grade change, and the HUG/DECLINE prompt vanishes.
5. **7.0-9.5 s: framing.** The giant's fight sits small at the top of the band, under the seam captions. The player's back fills the frame.
6. Burned-in game subtitles ("Oh shit!", "you okay, buddy?") and prompts sit at y≈1850, in the bottom UI zone, duplicating the captions.
7. **Loudness is good:** -13.6 LUFS, -1.6 dBTP, LRA 3.5, 0 clipped samples, no flash, black or frozen frames. The launch hit (21.0-21.4 s, RMS -8, limiter-pinned at -1.7) lands on the leap. The ground slam at about 22.5 s has no accent.
8. Rule-check music levels stand: the bed is too quiet at 12.4 s (18 dB under) and too hot at 21.0 s (10 dB under).

## Hard defects
None.

## Sub-scores
- Layout and framing: 7
- Footage quality and softness: 5
- Cuts, flashes and freezes: 8
- Loudness and peaks: 8
- Audio cleanliness (pops and holes): 6
- Hits vs visuals: 7
- Sync at cuts: 8
