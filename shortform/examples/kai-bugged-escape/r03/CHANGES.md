# r03 fixes (plan.json)

New length: 637 frames, 21.23 s (was 660 frames, 22.00 s). E1c is 23 frames shorter (item 3), so every segment from E2 on starts 0.767 s earlier than in r03.
Lint: 0 errors, 3 warnings. These are the same three that the current lint code gives on the r03 plan:
- `grade_pop` E1b→E1c (unchanged);
- `grade_pop` E4b→E5a: the heuristic compares the fx lists, so it can't see the new ramp. The rendered frames are measured below.
- the `cut_mid_word` false positive on E8, explained in r01.

New segment starts (output s): E0 0 · E1 1.067 · E1b 3.067 · E1c 4.90 · **E2 7.70** · E3 11.667 · E3b 13.30 · E4a 14.50 · E4b 15.167 · E5a 17.00 · E5b 17.60 · E6 18.333 · E8 19.20 · FZ 20.633–21.233.
The r03 plan is saved as `rounds/r03/plan.before_r04.json`. Not fully rebuilt. Picture checks were rendered through the builder's own `bands_for` chains on source frames. Audio checks used `audio.build_mix` run into a scratch work dir.

## Changed
1. **Murky payoff (r03 17.3–18.6, now 16.53–17.83).**
   - **Ramp into E5a:** E4b gets a hand `fix` on the game band with curve `[[1.3,0],[1.8,1],[1.9,1]]`: contrast +0.575, brightness −0.27, saturation +0.15. Over E4b's last 0.5 s (15 frames) it rises from 0 to exactly E5a's total correction. E5a's total is the warm look's eq (contrast 1.05, saturation 1.15) followed by the hand fix (contrast 1.5, brightness −0.27), so the contrast comes to 1.05 × 1.5 = 1.575. Game band, source frames through the real chains:

     | | r03 | now |
     |---|---|---|
     | E4b last 15 frames, YAVG / YLOW / YHIGH | 152→190 / 79→134 / 212→231 | 152–160 / 58–79 / 212–226 |
     | E4b last frame → E5a first frame, YAVG | 190.3 → 150.2 | 153.3 → 150.2 |
     | top-left corner, last frame → first frame | 218 → 186 | 197 → 186 |

     U/V chroma differs by about 1 unit across the cut, so no cast term is needed.
   - **Vignette:** the plan adds none. `warm` is eq + colorbalance only (`LOOKS` in `se/video.py`), and no segment near there uses `guilt` or `tension`. The dark top edge is the river bank in the source frame. In r03 it popped because E5a's ×1.575 contrast switched on in one frame. It now eases in over the ramp.
   - **E5b's flat head:** trimmed on the **game band only**, with `game_in` 48.71 (was 48.38). The gameplay now starts on the stroke frames (the frames r03 showed at 18.7). The cam band and the audio stay at 48.38, so "Come on, Lucia" (48.40–48.94) and Kai's lip sync are untouched.
     - The hand ramp moves by the same 10 frames, to `[[0.1567,1],[0.3867,0.55],[0.668,0]]`. It still takes over on the frame where the auto table ends (source 48.883). After that it keeps the same slope to 0, across the 0.33 s of new source (49.10–49.43).
     - E5b now measures YAVG 142–155, YLOW 56–85, YHIGH 172–211 (r03 head: YLOW 94–109, YHIGH 151–163). Its first frames are identical to r03's 18.70+ frames, and Lucia is mid-stroke rather than a blob.
2. **The punchline needs air (r03 19.10–21.4, now 18.33–20.63).**
   - **Goofy moves to the freeze:** it now plays from `FZ` to `end` (fin 0.02, fout 0.1, trim −3 dB), after the record scratch. From the cut to the officer until the freeze the music stem is silent, so "You went swimming?" and the whole answer play with no bed.
   - **E6 dip:** a post-compressor lift of gain 0.71 (−3 dB) over all of E6. The line fills the whole segment, so `seg_gain` can't separate it from the bed. `seg_gain` also sits before a 5:1 compressor, so it barely moves the level. Nothing else plays there, so the line isn't buried.
   - **Measured** on the new mix (full / <120 Hz / 300 Hz–3 kHz, dB):

     | window | r03 | now |
     |---|---|---|
     | E5b tail | −14.2 / −17.8 / −19.6 | the same |
     | E6, the officer's line | −15.1 / −22.6 / −19.3 | **−18.1 / −25.6 / −22.2** |
     | E8 gap between "It" and "seemed" | −20.1 / −30.1 / −29.0 | −20.7 / **−39.0** / −30.1 |

     The step down at the cut to the officer is now about 4 dB (r03: about 1 dB).
   - **"at the time" lifted:** a new lift of 1.6 on `E8+0.98`–`E8+1.19` (source 63.76–63.97), from the gap after "idea" to the end of "time". Per-frame pitch puts Lucia's "time" at about 200 Hz, ending 63.96. Kai's "They" (about 320 Hz) starts at 63.98.
   - **Old lift removed:** the r03 lift of 1.41 on `E8+1.2`–`E8.end` lifted Kai's talk-over, not Lucia.
   - **Result:** "at the time" goes from −14.5 to −12.2 dB, and Kai's talk-over from −14.3 to −15.7 dB. "time." now peaks 3–5 dB above "They put the". There are no sample discontinuities at the lift edges.
3. **The repeated fall (r03 5.13–8.47).** E1c's out moves from 9.38 to **8.6**, which trims 0.767 s (23 frames).
   - **The cut:** it lands in the silence between "up." (ends 8.54) and the next "Get" (9.06). It drops the third "Get up." and 0.8 s more of Lucia lying at the prompt.
   - **Result:** the second pass is now 5.13–7.70, and the cop's line starts 0.77 s sooner.
   - **Anchors:** FALL (E1c+0.567), E1c's fix curve, and all lifts, SFX and music anchors are unchanged. chase_2 still ends on DIVE.
   - Total stays above 18 s (21.23).

## Not changed (and why)
- **The hook.** The brief says it stays.
- **No extra contrast on E5b's head.** The `game_in` trim already starts it on the stroke frames. Pushing contrast harder on the haze would add noise and darken the lens ring.
- **E8's `seg_gain` and its gaps.** The gaps inside Lucia's answer are 0.04–0.18 s, so post-compressor dips there would pump. The gap between "It" and "seemed" already lost 9 dB of low end with the goofy bed gone.
- **No dip on Kai's talk-over after "time."** Removing the old lift already drops it by 3 dB. A deeper hard-switched step at his onset would risk a click.
- **Judge nitpicks:** "TIME." colour, the missing caption on the first "get up", and the police-light glows. These are not top fixes, so they are unchanged.
