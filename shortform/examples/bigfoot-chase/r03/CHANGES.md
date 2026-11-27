# Changes after r02

Plan lint: **0 errors, 0 warnings**. Not built (no full build run). New length: **18.30 s** (549 frames), down from 18.57 s. That is above the lint's 18 s floor. The r02 plan is saved as `rounds/r02/plan.r02.json`.

The only timeline change is the freeze (30 → 22 frames). Every segment before FZ keeps its r02 output time.

## Judge fix 1: idle stretch, 1.00-3.27
- **Cam punch on the roar:** E1 gets a cam `punch` at local 0.1 (**output 1.10**), with amt 0.15, dur 0.08 and the usual cam anchor (fx 0, fy 0.2). It lands where his eyes widen and holds to the E1b cut at 1.90.
- **The parking-lot walk is gone from the game band:**
  - E1b (WHAT THE F***?) now has `game_in` 10.00. While he says it, the game band shows the run (src 10.0-11.37) instead of the walk away from the pickup (src 7.62-9.00).
  - The run now starts at **1.90**, not about 3.3.
  - E2 gets `game_in` 11.37, so the run continues with no repeated footage (src 11.37-12.17, still in the lot and heading to the fence).
  - The cam stays on its true time, so the lip sync for WHAT THE F*** is unchanged.
  - I checked game-crop frames at src 10.0, 10.4, 10.7, 11.0, 11.38, 11.8 and 12.18. He is running in all of them, and the "x3 streak!" overlay doesn't spill in (it starts about 14 s).
- The only idle game footage left is E1 (0.9 s at the pickup), under the roar and the new cam punch.

## Judge fix 2: the sighting is crushed by the grade, 9.4-11.17
- **Lighter grade on the game band:**
  - In E3b the `tension` look is now on the cam band only, so the cam keeps its chase look.
  - The game band instead gets the hand `fix` form with a constant curve (`[[0,1],[6,1]]`): brightness +0.06, contrast -0.08, saturation -0.1.
  - This lifts a 10% shadow to about 19% (tension had pushed it to about 5%), and it keeps the tension look's slight desaturation.
  - It also drops the vignette, which was darkening Bigfoot at the left edge.
- **Re-anchored 9.72 game punch:**
  - The anchor is now fx **0.0** (was 0.08); fy stays 0.22 and amt stays 0.2. The punch now keeps the source crop's full left edge.
  - In the source crop Bigfoot runs from about x 0.33 (src 34.95) to about x 0.02-0.11 (src 35.6, which is output 10.4), then to about x 0.2-0.29 (src 36.2).
  - With fx 0 he is fully in frame throughout.
  - I checked this with ffmpeg grabs of src 35.3, 35.6 and 35.9, comparing the old chain (tension, fx 0.08) with the new one (lift, fx 0). In the old chain he is clipped and vignetted at 35.6; in the new one he is whole and visibly lighter.

## Judge fix 3: payoff and freeze, 17.11-18.57
- **Emphasis moved to the game band:**
  - The E6b cam punch on WHAT? is removed (it was zooming into headphones).
  - In its place there is a game-band `punch` at local 1.38 (**output 17.11**, the WHAT ignite), with amt 0.15, dur 0.1 and the anchor at fx 0.0, fy 0.45.
  - The character stands at the left of the source crop, at about x 0.0-0.35 (src 45.38-45.82), with his head at about y 0.42. The punch enlarges him as he turns to camera (17.3-17.6) without cropping him out.
  - The cam stays at its base framing (z 1.15, profile visible).
- **Freeze matched:** the FZ cam zoom goes 1.28 → 1.15 (no cam punch to match now). The FZ game zoom goes 1.068 → **1.218**, at fx 0, fy 0.45. That is the E6b end push (1.0675) plus the 0.15 punch, so nothing pops at the freeze.
- **Digital silence:** FZ goes from 30 → **22 frames** (0.73 s). It now ends at 18.30. In r02's levels.csv the scratch tail is at -40.6 dB at 18.25 and -56.7 dB at 18.30, and the mix is digital silence from 18.40. So the video now ends as the scratch dies, and the 6% finish punch and the scratch are unchanged.

## Not changed
- The gameplay crop rect [541, 0, 928, 1080] is unchanged, so the @CHUMBUCKET DRAMA watermark stays out.
- Captions, SFX, music, lifts, the cold open, E2b, E3, E5 and E6 are all as in r02. The music refs are expressions, and no segment before FZ moved.
- Judge items 4 (soft cam) and 5 (chase_2 level at 3.27) were not in this round's fix list and are untouched.
- **Not verified on a render:** the lift strength in motion, and the game-band punch framing on the turn. Both were checked only on single ffmpeg grabs of the source.
