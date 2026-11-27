# Judge: r12

**Score: 7/10. No hard defects. Not a pass.** The arc is clean and the BUSTED payoff is native and lands. Two real weaknesses keep it below 8.

## Ranked fixes
1. **18.90-20.10 taser wash: still the weakest beat.** I compared r11 and r12 at 10 fps. The changes are hard to see: the 5% punch-in and the ±20 px jitter add a little energy, but the band is still a pale cyan-grey wash with RGB fringing. Measured on the gameplay band (y 660-1920):
   - 10th-percentile luma: 96-115 (r11: 104-112);
   - mean saturation: about 10 (r11: about 7);
   - the spread between the 10th and 90th percentile is still only about 60-75 levels.

   It still looks like a broken grade, not a shock. Fix it with a hard levels stretch (about 100 → 20, about 170 → 235), or shorten the bleach to 3-4 frames on the 18.90 hit.
2. **25.30-25.40 (f759-f762): Speed's head is cropped out of the cam** as he leaps up, the biggest reaction in the video. Widen the crop or track it up.
3. **9.7-11.5:** a near-static lull. Trim 0.5-0.8 s.
4. Nitpicks:
   - BRUH holds until 21.73 over the cop's "one, two" (21.48-21.74, speaker 3). Clear it by 21.45.
   - "NO." (24.38) and "Oh my God" (25.24) go uncaptioned under BUSTED. That's defensible, because the banner owns the frame.
   - The music bed is flat (LRA 3.5).

## The three r12 changes, checked on r12 frames
- **1.71 "THAT":** on screen 1.73-1.87 (spoken 1.72-1.84), then "CAR." at 1.90. It's in sync, and the opener now reads as a line. There are 3 empty frames (1.60-1.70) after the title clears. This is an improvement.
- **23.87 "TWO.":** confirmed gone. r11 showed it at about 23.83-23.93. In r12, GOSH clears at 23.63, the slot stays empty to 23.97, and GET comes in at 24.00 (spoken 23.96). The orphan caption is gone, and nothing new is out of sync.
- **Taser:** see fix 1. The change is marginal.

## Spot-checks of specialist claims
- **Tech, head crop at 25.1-25.7:** confirmed in flip_08.
- **Captions, sync within ±0.07 s:** confirmed on the tail. BRO 27.60 against 27.56 spoken, THAT 27.70/27.70, CAR 27.90/27.90, WAS 28.20/28.16, SO 28.40/28.38, SLOW 28.80/28.78.
- **Audio:** -13.8 LUFS, -1.5 dBTP and 0 clipped samples, confirmed in ebur128.txt and stats.json.
- No black or white flash frames from the jitter, and no exposed edges.
