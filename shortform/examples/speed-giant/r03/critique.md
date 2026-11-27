# Judge critique: speed-giant r03

**Score 8, no defects: pass.** The round folder had no `spec-*.md` files, so I ran the specialist checks myself from the evidence pack and from frames and audio I extracted.

## Ranked fixes (polish only)
1. **13.22-13.33: audio hole at the E3c-E4 join.** It sits between "him?" and "I". 5 ms RMS falls from -14 to -47 dB for about 100 ms, so the bed drops out too. Add a short crossfade, or keep the bed running under the join.
2. **19.10-20.30: lull before the launch.** Jason stands in the dust and Speed's face is flat for 1.2 s after the leap hit (19.07). Trim about 0.4 s so the launch (20.4) and "What the-" come sooner.
3. **5.00-6.70: weak shot.** The camera holds on Jason's back, and the brute-vs-cops fight is a tiny blob in the fire at phone size. Punch toward it or shorten the shot.

## r02 issues re-checked on this render
- **Defect fixed.** Video and audio both run 21.333 s (640 frames). FZ2 renders from 20.83 to 21.33: the held launch frame, a slow punch, and the caption clearing at 21.30.
- **Hook face fixed.** At 0.00-0.66, brows are knit and the mouth is open with teeth bared, which reads as pained at 360x640 under "SPEED HUGGED RED HULK" over the hug. The RGB rewind at 0.70-1.00 hands off cleanly.
- **Slow start fixed.** The brute is in the game band at 3.10, down from about 4.0. The 2.23 jump cut reads as a cut, not a glitch.

## Confirmed
- Caption sync is within limits: HELL? +0.10, I -0.12, WHAT THE- +0.06. OH, / SHIT. / TAKE HIM DOWN. match the source offsets.
- Game lines are consistently blue. The title and the card stay inside x<960 and clear of the bottom 380 px.
- The card reads 27 and clears at 10.47.
- Loudness is -13.6 LUFS and -1.6 dBTP, with 0 clipped samples. The 10.47 "pop" is a single transient as the card exits, not a click. The curse at 5.2-5.35 is ducked under F***.
