# spec-tech (r01)

## Findings
- **5.07 s (f152), defect.** A one-frame flash in the gameplay band (luma 70 -> 116 -> 59). The first frame of the new shot is the ungraded bright cyan look, then the grade and an RGB-split glitch start one frame late at 5.10. The cam band is unaffected, so the edit caused this.
- **18.33 s (f550), defect.** A one-frame dark frame inside the surfacing white-out (gameplay 179 -> 123 -> 220). The cam band dips on that same frame too (137 -> 120 -> 137), and both bands register a cut at 18.33 and again at 18.37. That points to a one-frame orphan slice at a segment seam, not game exposure. Drop or hold f550.
- **5.10-~9.5 s, footage.** After the cut the gameplay has heavy RGB fringing and a green cast (for example, the trees at 9.0 s). It doesn't match the clean look of 0-5 s, so the band looks like two different sources.
- **20.33-22.07 s, crop.** The cutscene letterbox isn't cropped out. There is a black bar of about 60 px under the seam (y 662-722) and another at the bottom. The in-game subtitle sits at y about 1805, inside the bottom 380 px of platform UI. At 21.57 a cam punch-in crops Kai's hairline.
- **0-15.2 s, crop leak.** A blue glowing stream-overlay blob sits at the bottom edge of the gameplay band.
- **Cam.** The webcam is upscaled about 2.8x from a ~390 px overlay, so it is soft and blocky at full size. That comes from the source and is acceptable.
- **Audio.** -13.6 LUFS, -1.5 dBTP, no clipping, no pops, no dead air. LRA is 1.8 LU and peaks ride the ceiling throughout, so the mix is squashed. The tail fade at 21.75-22.07 cuts off Kai's next line ("They put the storyline-").

## Sub-scores
- layout_footage: 5
- audio: 7
- sync_at_cuts: 5
