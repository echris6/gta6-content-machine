# Spec: captions (r01)

**Hard defects: none.** Sync, safe zone, stuck text and overlap all pass.

## Findings
- **Sync:** every word checked against `words_00-02` lands within about 2 frames of onset: WHAT'S 6.32 heard, on by 6.40; VEHICLE'S 7.04 heard, 7.10 on; HOLY 20.26 heard, 20.30 on; THE right on the 22.23 cut. Where the fresh transcript heard different words ("gunshots", "Last and digital", "Now all Kelly"), the captions follow the source transcript (FIVE STARS, SUSPECT INVISIBLE, THE WHOLE COUNTY COUNTY), which is more believable.
- **3.52-3.80:** "GOT **A** SPIKE STRIP": the "A" is dropped (GOT goes straight to SPIKE).
- **8.14 "I" (about 3 frames), 8.98 IS, 9.56 IN:** captions show one word at a time, so the fast dispatch chatter flickers. Use 2-word chunks for the radio lines.
- **4.80-6.30 "AH, AH, I'M OUT, I'M OUT, I'M OUT.":** the fresh transcript hears no speech here. The levels are a flat bed at about -15 dB, so his voice may be buried and the captions may be subtitling nothing. Lift his voice or cut the line down.
- **Colours:** dispatch is blue, Kai is white, and gold marks the key words (FIVE, CRAZY, FUN, HOLY, COUNTY). This is consistent and reads well. The blue text loses edge contrast against the blue police-flash overlays at 3.90, 7.10 and 8.70.
- **Placement:** the captions sit across the seam (y≈610-720), well clear of the platform UI. They never cover his face, including the lean-in at 22.3-24 (checked full size). The hook title leaves at 1.57 and the first caption arrives at 2.30, so they don't overlap.
- **0.00-0.44:** "Holy" is heard under the hook title with no caption. This is minor.

## Sub-scores
- Sync: 8
- Readability at phone size: 7
- Speaker colours: 8
- Safe zone: 10
- Stuck/overlap: 9
