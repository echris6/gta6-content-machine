# r12 vs r11

The spec files in this folder were written about r11. r12 is r11 plus the three changes below. Everything else is unchanged and byte-identical: the timeline (896 frames), the audio mix, and the hook, police, time-skip and banner renders.

1. **18.97-20.10 s, the taser beat.** In the source, the game's own hit effect bleaches the gameplay band.
   - The band is now punched in 5%.
   - It jitters per frame by about ±20 px.
   - Contrast and saturation are raised.
   - The flash and jolt at 20.22 are as before.
2. **1.71 s, opening caption.** "THAT" is now captioned when the title clears (the hook title is fully gone by 1.63 s), so the opener reads "THAT" → "CAR.". In r11 it was "CAR." alone.
3. **23.87 s, the cop's count.** The lone "TWO." caption is dropped, with the rest of the cop's count. "GET OFF." stays.

Verify these spots on r12 yourself, using the r12 evidence pack in `evidence/`.
