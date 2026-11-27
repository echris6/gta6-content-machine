# r02 fixes (plan.json)

New length: 660 frames, 22.00 s (was 658 frames, 21.93 s). The 2 extra frames come from the longer rewind (item 5), so every later segment starts 0.067 s later than in r02.
Lint: 0 errors, 1 warning (the same `cut_mid_word` false positive as r02, explained in r01's CHANGES).
New segment starts (output s): E0 0 · E1 1.067 · E1b 3.067 · E1c 4.90 · E2 8.467 · E3 12.433 · E3b 14.067 · E4a 15.267 · E4b 15.933 · **E5a 17.767 · E5b 18.367 · E6 19.10** · E8 19.967 · FZ 21.40–22.00.
The r02 plan is saved as `rounds/r02/plan.before_r03.json`.

## Changed
1. **The surfacing looked washed out (r02 17.7–19.03, now 17.77–19.10).** E5a now gets a correction too. Before this round it had only the warm grade.
   - **E5a:** a hand `fix` on the game band with a constant curve, contrast +0.5 (×1.5) and brightness −0.27, applied after the warm grade.
   - **E5b:** the same constant fix, after the existing auto fix and the warm grade.
   - **E5b ramp:** the hand ramp at local 0.49–0.72 s (it takes over when the auto table ends) is scaled ×1.5, to contrast 0.3 and brightness −0.18. The builder adds hand `eq` terms together, so with this scaling the result equals the r02 ramp followed by the new constant correction. That keeps the r02 frames step-free where the auto table ends.
   - Measured on the source game band through the new chains (YAVG / YLOW):

     | segment | r02 output | now |
     |---|---|---|
     | E5a | 192–206 / 142–164 | 150–168 / 68–121 |
     | E5b | 181–190 / 127–153 | 139–155 / 64–109 |
     | E6 (for reference) | | 109–142 |

   - The E5a→E5b cut goes from about 151 to 142, so it doesn't jump. Lucia's head, the bridge underside and the swimmer's silhouette now have real shadows (checked side by side on frames 18.0 and 18.6).
2. **Letterbox in E6 (r02 19.03–19.9, now 19.10–19.97).** E6 gets the same game-band `zoom z 1.08, fy 0.9` as E8 and FZ. That crops about 90 px off the top of the band. The top 48 rows under the seam now measure YAVG 101–130 across E6; before, they were a 13–42 px black bar. The game's "You went swimming?" subtitle at the bottom stays in frame.
3. **The fall treatment was heavy (0–0.7 and r02 5.07–6.0, now 5.13–6.07).** The green/cyan cast and the RGB fringing are baked into the stream's footage (dossier `color_cast` at 6.067). The auto cast fix stays as it is, and no new effect is added. A hand `fix` with saturation −0.28 (×0.72) on the game band eases the chroma, which is what makes the fringe and the green read:
   - **E0:** a constant curve over the 0.7 s cold open.
   - **E1c:** full from local 0.26 (the filter's onset frame, src 6.067), easing back to 1.0 over local 1.2–1.7 (output 6.10–6.60) as the stream filter decays.
4. **Music drop under "You went swimming?" (now 19.10–19.97).** In r02 the music stem was already silent there (−inf). The drop didn't read because the bed sat ~14.5 dB under the dialogue bus and faded out early over 0.2 s, ending at E6−0.05. Now:
   - **Hard stop on the cut:** epic_reveal ends exactly at E6 with a 0.03 s fade.
   - **Louder swell into it:** epic_reveal gets `trim` +3 dB, which puts it ~11.5 dB under the speech, inside the 10–18 dB rule.
   - The bed now swells through the surfacing and stops dead on the cut to the officer, and the line plays with no music until goofy starts at E8.
5. **Rewind cue at the 1.0 cut (now 1.067).**
   - **Longer visual rewind:** `rewind_frames` goes from 9 to 11, the full 2× reverse of the cold open (0.37 s instead of 0.30 s). It runs all the way back to the cold open's first frame before the cut, with the builder's tape look (RGB shift and lift) on those frames only.
   - **Louder tape sound:** the rewind SFX goes from 0.7 to 0.9. It still starts at E1−0.5, so its peak (hit_s 0.49) lands on the cut.

## Not changed (and why)
- **No timeskip card for the rewind.** It needs a hold segment and a 48-frame lead, which would overlap the hook title (0–2.2 s). That is a new risk.
- **No tape-stop SFX for the music drop.** It is 1.2 s long and would play over "Come on, Lucia" (18.39–18.93).
- **The cutscene's own score in E6.** The game's low end is in the dialogue bus (source E6 below 200 Hz: −25.7 dB). The plan has no per-band filter, and lowering E6's `seg_gain` would bury the officer's line.
- **The fall plays twice (cold open + E1c).** That is the cold-open structure PLAN.md asks for. Only the chroma treatment was changed.
- **Police-light glows at the band edges (8.0 / 14.0 / 14.5) and the "TIME." timing.** These are judge nitpicks, not top fixes, so they are left as they are.
