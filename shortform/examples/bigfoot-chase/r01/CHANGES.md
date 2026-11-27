# Changes after r01

Plan lint: **0 errors, 0 warnings**. Not built (no full build run). New length: **18.57 s** (557 frames), down from 20.27 s.

## New output timeline
| seg | out (s) | src (s) | what |
|---|---|---|---|
| E0 cold | 0.00-1.00 | 35.66 (+9 rewind) | Bigfoot charging + HEY |
| E1 | 1.00-1.90 | 5.45-6.35 | the roar (was 5.00-6.40) |
| E1b | 1.90-3.27 | 7.62-9.00 | WHAT THE F***? |
| E2 | 3.27-4.07 | 10.00-10.80 | run (was 9.90-11.50) |
| E2b | 4.07-5.23 | 20.10-21.27 | second roar, HUH? (was out 21.40) |
| E3 | 5.23-5.87 | 29.93-30.55 | third roar onset |
| E3b | 5.87-11.17 | 31.05-36.35 | WTF, IT'S BIGFOOT (7.54), Bigfoot in the brush, HEY (10.90) |
| E5 | 11.17-14.83 | 37.38-41.05 | ripples, 6 shots, F*** YOU BIGFOOT |
| E6 / E6b | 14.83-17.57 | 41.05-41.95 / 44.00-45.84 | the empty pond, WHAT? (17.11) |
| FZ | 17.57-18.57 | hold 45.82 | final freeze, 30 frames (was 15) |

## What changed
**Story and pacing**
- **The 1.0-3.77 sag (pickup):** the roar is cut down to its loud part (src 5.45-6.35, 0.9 s instead of 1.4 s). Idle pickup time drops from 2.77 s to 2.27 s.
- **The 3.77-9.9 sag (6 s of running):**
  - E2 is cut to 0.8 s and E2c (the fence run) is gone.
  - E3 now opens on the roar onset (29.93). It then jump-cuts mid-roar (30.55 → 31.05) into WTF.
  - Running before WTF is now 3.3 s (output 3.27-6.56), down from 6.1 s.
- **Showing the sighting and the dive:**
  - E4 is merged into E3b, which now runs on to src 36.35. Bigfoot reaching the pond and the streamer's HEY (src 36.08, output 10.90) are back in the body. Before, they only appeared in the cold open.
  - The game band punches in on Bigfoot in the brush at **9.72** (amt 0.2, anchored upper-left fx 0.08 / fy 0.22). He stays in frame up to the pond.
- **Hook (0-0.7):** the game band is zoomed 1.3x, anchored top-left (fx 0, fy 0). Bigfoot is about 1.3x bigger and moves away from the BIGFOOT title (about y 915 → 1000).
- **Reveal:** the cam punch on "BIGFOOT" (**7.54**) now holds through the sighting, because E3b and E4 are one segment. Before, it popped back 0.7 s later at the E4 cut.
- **Best reaction (eyes widen):** a cam punch at **11.30** (E5+0.13, amt 0.15).
- **Grade:** the tension look now runs through the whole chase, E1 to E5 (1.0-14.83). Before, it covered only E1/E1b. It drops back to the natural grade for the deadpan "gone" beat at 14.83.
- **Payoff:**
  - A cam punch lands on "WHAT?" at **17.11**.
  - There is a +2.9 dB post-compressor lift (×1.4) from 17.03 to the freeze.
  - The stare before it is 0.3 s longer (E6b now starts at src 44.00).
  - The final freeze is 1.0 s (was 0.5) with the scratch and the 6% finish punch, so the ending is less abrupt.
  - The FZ cam and game zooms match the E6b end framing, so nothing pops at the freeze.

**Sound**
- **Gunshots:**
  - `punch_hit` lands on each muzzle-flash frame: **12.50, 12.83, 13.07, 13.30, 13.50, 13.77**. I checked the flash frames against a 30 fps tile of the gun region (src 38.71, 39.05, 39.28, 39.51, 39.71, 39.98). The first hit is at 0.75 and the rest at 0.6, so the volley no longer fades out.
  - Each hit has a recoil jolt on the game band. The first is amt 0.07 with shake 7. The rest are amt 0.035 with no shake, so the shakes don't stack out of the crop.
  - The library has no gunshot SFX; `punch_hit` is the closest transient.
- **Old SHOT:** removed. Its `impact` SFX and jolt sat at src 38.33 (old 14.82), which is the source roar while branches block the frame. That was the loudest moment of r01, and it no longer has an SFX stacked on it.
- **Bed under the volley:** the `chase` cue is split at SHOT-0.02 with a continuous offset (1.313). Before the shots it is trimmed -2 dB. From the first shot it is trimmed -2.5 dB.
- **Audio hole at old 8.17:**
  - It was **real source silence**. After "Huh?" (ends 21.22) the source is at -37 to -50 dB from 21.25 to 21.50. Before the roar onset (29.925) it is at -41 to -51 dB from 29.80 to 29.90.
  - The fix: E2b now ends at 21.27, and E3 starts at 29.93, right on the roar onset. The cut at 5.23 goes from the Huh? decay straight into the roar.
- **Music level warning (chase_2 9.3 dB under the speech at old 3.77):** the hunt cue gets trim -4 dB. On r01's stems that is about 13.3 dB under.
- **Swooshes:** `swoosh_short` now sits on the two remaining jump cuts (E2b at 4.03, E3b at 5.83). It was on E2c/E2b.

**Layout**
- **Cam reframe:**
  - `cam_focus` [0.5, 0.45] → [0.5, 0.55] lifts the face about 80 px with no extra upscale.
  - Every segment gets a modest `zoom` on the cam (z 1.15, fx 0, fy 0.2), and punches use the same anchor.
  - Together these:
    - move the face centre from about 0.33 to about 0.40 of the width;
    - cut part of the blank wall and the macroblocked right side;
    - keep the mouth above the hook title (about y 470 vs the title at 530). The hook was covering the mouth until 1.5 s.
  - I checked this with ffmpeg crops of src 5.6, 8.6, 32.8, 36.1, 37.6 and 45.5.
- **Cam softness:** `layout.cam_sharpen` is now `hqdn3d=2:1.5:4:3,unsharp=5:5:0.5`. That adds a light denoise before a slightly softer sharpen; the default was `unsharp=5:5:0.6` alone.
- **"…ak!" leak at the left edge:**
  - It is the source "x3 streak!" overlay (src x 375-585, about 14-23 s), which spills 44 px into the gameplay crop.
  - E2c is gone, and E2b gets a game `zoom` z 1.1, fx 0.7. That crops 59 src px off the left and about 8 px off the right.
  - The gameplay crop rect is unchanged, so the @CHUMBUCKET DRAMA watermark stays out.

**Captions**
- **Payoff ignite** 0.14 → 0.05: WHAT? now lands gold almost at once, like the other gold words.
- **HEY.** is captioned in the body at 10.90.

## Not changed, and why
- **Pairing "IT'S BIGFOOT." / "YOU, BIGFOOT." into one caption:** this contradicts PLAN.md, which says one word on screen at a time. IT'S is on screen 8 frames (above the 4-frame minimum).
- **Captioning "Hey!" at 0.42:** this contradicts PLAN.md (no captions under the title). HEY is now heard and captioned in the body.
- **Showing the splash/dive:** this is a source limit. Bigfoot goes into the water during the weapon-wheel blur (src 36.40-37.30). The first clear view of the water is the ripples at src 38.6+. Instead the edit shows Bigfoot reaching the pond (punched in) and then the ripples.
- **RGB-split/blur in the hook at 0.7-1.0:** this is the PLAN cold-open rewind device (9 frames). It is kept. The first 0.7 s now shows Bigfoot bigger.
- **"What?" face turned to the side:** this is a source limit (at src 45.38 he faces off-camera). It is compensated with the cam punch, the lift and the longer freeze.
- **Ducking the bed a full 4-6 dB under the shots:** on r01's stems the volley window measured 14.8 dB under the speech. A 4-6 dB duck would put the cue past the 18 dB music-level limit. So the duck is partial (-2.5 dB), and the punch comes from the per-shot transients and jolts. SFX don't key the sidechain duck in `audio.py`.
- **Length 18.57 s (PLAN guide is 20-40 s):** this is deliberate. The story critic asked for the 6 s run to be cut to about 3 s, and padding would bring the sag back. It is above the lint's 18 s threshold.
- **Not verified:** none of this is verified on a render, because there was no full build:
  - music-vs-speech levels;
  - the new cam framing in motion;
  - the stacked recoil jolts.
