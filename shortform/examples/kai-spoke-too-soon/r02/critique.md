# Critique r02 (judge): 6/10, no pass

About 7 without the one defect, which caps it at 6.

## Ranked fixes
1. **12.63-13.10 caption sync (hard defect).** "6" flashes for 4 frames and leaves before "six" (about 12.76-12.90). "IS" lands on "six", about 0.22 s early. Three checks agree. The cause is the zero-length "VI" at src 90.72. Retime "6" to 12.76-12.97 and "IS" to 12.98.
2. **1.00-1.70 stakes masked.** The hook boom and whoosh bury "Five". The fresh transcript hears nothing between 0.44 and 1.84. Duck the SFX.
3. **4.73-10.5 soft middle.** Four lost-him dispatch lines play over a straight highway and a neutral face. Cut "I repeat, vehicle is nowhere in sight" (5.84-7.66).
4. **16.1-20.63 map panel.** It still runs off the right edge into the right-rail zone, and the end zoom at 20.17 crops it further (nit: crop limit).
5. **Audio** is flat (LRA 2.4). Only the dip at 15.7-15.9 and the lift at 16.15 on HOLY give contrast.

## Spot-checks of r01 claims against r02
- Tech, tab bar under the seam: **fixed.**
- Tech, cops panel cut at the right edge: **still true** (t16-t20, cut_016).
- Story, siren wash over the relief: **fixed.** No red or blue after about 4.6 s.
- Captions, "I'M OUT" buried: **still true, a source limit.** The output spectrogram matches the source's siren bed.
- Tech, cold open hot: **partly fixed.** It's still about 4 dB above the body.

## What works
The flash-forward title is a clear irony premise. The pre-hit dip, cam punch and gold HOLY land together at 16.13. The lean-in "whole county want me" at 18.1-20.0 is in sync and is the best moment.

Pipeline note: `evidence/` still holds stale r01 files from past the 20.63 s end (t21-t24, flip_07-08, phone_03, cut_017).
