# spec-tech (r01)

## Findings
- **18.47-18.53: empty gameplay band.** The cut into the map lands on the source's blank slate-blue map-open frame (src about 93.0 s). There are 2 flat frames before the map fades in at 18.53. Start the segment 3 frames later.
- **18.6-24.77: map crop is sloppy.** The game's menu tab bar ("JASON & LUCIA ... PROGRESS") is sliced in half right under the seam at y 665-690. The "cops are actively looking for this area" panel (x 565-1080, y 1140-1385) runs off the right edge ("for" and "LEONA" are cut) and sits under the platform's right rail. The 1.1x centre crop shows only about half the map width, so the "whole county" payoff is cropped. Crop 50 px lower and pan or scale the map so the panel ends before x 950.
- **21.23-21.47 and 21.97-22.23: map holds still** (source map is static). The cam stays live, so this doesn't read as a stall. A slow push-in on the map would keep it moving through the bleep.
- **Audio:** -13.5 LUFS, -1.5 dBTP, 0 clipped samples, no pops. The 50 ms dips at the joins (10.0, 11.0) are clean crossfades. The bleep (1 kHz, 21.65-22.20) sits on the profanity between "Holy" and "Now" and clears the 22.23 cut. LRA is 2.0 LU, a flat wall. The cold open (0-0.8) runs at -9 to -10 dB RMS, about 5 dB hotter than the body (-16). The payoff is the quietest stretch: 18.5-22.2 averages about -18, with holes of -31 at 20.00 and -34 at 21.05 in the middle of "HOLY". There is no impact on the map snap (18.47) or on "HOLY" (20.26).
- **Footage:** the cam is upscaled about 3x and soft, with sharpening halos (fine for the niche). The cold-open RGB glitch (0.87-0.97) is deliberate and doesn't flash.

## Hard defects
None.

## Sub-scores
- layout_footage: 7
- audio: 7
- sync_at_cuts: 8
