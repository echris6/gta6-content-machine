> Written for round 13 (r13). r14 = r13 + the changes listed in rounds/r14/CHANGES.md; same 880-frame timeline.

# Spec: tech (r13)

## Findings
1. **19.70 vs 19.98, impact flash and boom are out of step.** The gameplay cut at 19.70 carries a one-frame brightness flash (luma 120 → 174 → 146 → 132). The crash boom only lands at 19.98 (10 ms peaks pinned near -1.6 dBFS from 19.98 to 20.16), 8-9 frames later. The flash and the hit should land together, ideally on the body hitting the ground at about 20.0.
2. **Soft footage.** The "I feel bad now, bro" cam reframe (9.70-10.90) is a heavy upscale: at native resolution the face is smeared and blocky. The teal "4,000 volts" pass on the gameplay (18.40-19.60) is smeary, with RGB split, and the road detail is lost. Everything else holds up at full size (11.5 overhead and 27.5 chase are fine).
3. **24.43-25.50, the real reaction is cropped.** The cam widens when Speed leaps up, but his head is cut off at the top of the band from 24.43 to 24.90, and from 25.0 to 25.5 he has his back to the camera. Move the crop up or out for these 1.1 s.
4. **Minor:** the BUSTED banner leaves a red horizontal rule across the B&W gameplay at its entrance (23.80-23.90) and exit (26.63-26.70).
5. **Audio:** -13.8 LUFS, -1.5 dBTP, LRA 3.6. Zero clipped samples, no pops at cuts, no silences, no freezes and no flagged flash or black frames. The BUSTED hit peaks at 23.90-23.94, within one frame of the banner landing (23.93): good. The limiter sits pinned at -1.7 dBFS for about 0.5 s there, which is dense but not clipping. The clock ticks over the "10 seconds later" card (12.7-13.4) with the stream audio muted read as intentional. The tail fades over the last 0.1 s.

## Hard defects
None.

## Sub-scores
- layout_footage: 7
- audio: 8
- sync_at_cuts: 7
