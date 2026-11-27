# spec-tech (r01)

## Sub-scores
- layout_footage: 6
- audio: 6
- sync_at_cuts: 8

## Hard defects
None. 0 clipped samples, 0 flash/black/frozen frames, -13.6 LUFS / -1.5 dBTP / LRA 4.5 (on target).

## Findings
1. **Gunshots have no punch (15.20-16.47).** There are 6 muzzle flashes, at 15.20, 15.53, 15.77, 16.00, 16.20 and 16.47. None of them has a transient above the bed: RMS is -11, -14, -15, -16, -18 and -20 dB, so the volley gets quieter as it goes. The loudest moment of the Short (14.82-14.98, -9 RMS / -2 pk, the source roar) lands while branches still block the frame. Fix: put a pistol hit on each flash frame and duck the bed 4-6 dB under it.
2. **Audio hole at an undetected cut (8.167).** Both bands cut here, but the pack missed it. The audio falls from -13 to -30 dB at 7.98, bottoms at -43/-49 dB from 8.12 to 8.16, then slams back +20 dB. That is a 170 ms dead spot with no visual hit to justify it. Fix: crossfade it, or cut tighter.
3. **Cam is soft.** The webcam region is about 345x210 px in the source, blown up about 3x. It shows macroblocking on the right (x≈650-850, at 5 s and 10 s). The face sits left (x≈150-540), and about 45% of the band is blank wall. Fix: re-centre and crop tighter on the face, and add light denoise/sharpen.
4. **Hook teaser (0-1.0) is degraded.** RGB-split and blur (peaking 0.7-0.97) make Bigfoot (upper-left, about y 840-1100) unreadable. "HE CHASED" (y≈520-600) covers the mouth until 1.5 s.
5. **Minor:** a fragment of source overlay text ("…ak!") leaks in at the left edge (x 0-50, y≈1830) from about 5.0 to 7.0 s.

## Checked OK
- All 6 cuts change cam and gameplay together. A/V matches the source frame at 11.0.
- The 1 kHz bleeps at 3.32-3.78, 10.40-10.66 and 16.30-16.58 cover each "fuck" (mapped from source).
- The gameplay crop is only 1.17x and crisp, with Bigfoot framed at 11.0.
- The end fade (19.97-20.27) is clean.
