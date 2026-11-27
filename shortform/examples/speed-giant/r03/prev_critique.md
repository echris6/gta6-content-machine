# Judge critique: speed-giant r02

**Score 6 (capped by one defect). Without it, 7. Not a pass.**

## Ranked fixes
1. **21.77-22.27: broken render (defect).** The video stream is 21.767 s (653 frames) and the audio is 22.266 s. The FZ2 freeze, its 6% punch and the scratch are not in the video track. The edit stops on the 21.733 frame while 0.5 s of audio plays on. r01's streams matched. Pad the video with the freeze, and add a rule that checks stream durations.
2. **0.00-1.00: hook face.** Better than r01, but at phone size it reads as eyes-down and mild, over soft source bloom. His wide-eyed "hurting" face (18.60-18.70) would make frame 1 land.
3. **1.00-3.28: no giant on screen.** 2.3 s of Jason clutching his head by the barn, and the brute only reads at about 4.0. Trim this toward "What the hell?".
4. **14.20-14.25:** a smaller audio dip remains at the join (5 ms RMS down to -37 dB). The gameplay is now continuous there.

## Confirmed in r02 evidence
- The card reads **27**. `DOWN.` clears at 10.33, before the card.
- Caption sync: GOTTA +0.07 (r01's +0.17 is fixed), HELL? +0.10, THIS +0.07, HUG +0.05, WHAT THE- +0.04.
- The payoff "What the-" is Speed's own line, mouth moving. The bed drops to about -20 dB before it and the slam lands at 21.6. An honest, modest button.
- The source has the hug softness, RGB split and red vignette (clip.mp4 98-99 s and 101.5-102.5 s), so I don't penalise them.

## Specialist spot checks (specs are r01)
Tech's loudness still holds (-13.6 LUFS, -1.6 dBTP, 0 clipped). Tech's dropout at the cut is reduced, not gone. Captions' fast-run lag and card overlap are fixed.
