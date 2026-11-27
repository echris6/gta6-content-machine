> Written for round 11 (r11). r12 = r11 + three targeted changes, listed in rounds/r12/CHANGES.md.

# Spec: captions (r11)

Checked every frame of the caption band at 1.0-2.4, 5.6-6.8, 16.5-17.5, 18.7-19.5 and 23.9-25.3, and every second frame elsewhere. Where the fresh transcript misheard, I mapped timings from `src/*.scribe.json`.

## Findings
- **Sync:** captions start within ±0.07 s of the speech on every word checked (CAR 1.90, WHERE 5.63, F*** 5.80, DON'T 14.33, WITH 18.97, OFF 24.13, SLOW 28.83). Three words differ from the fresh transcript, but each one matches the source: "DO" is the bleep, "I'LL SHOOT", "GET OFF".
- **1.14-1.87, opening line mostly uncaptioned:** the title holds the caption slot until about 1.57 s. Then 8 frames (1.60-1.87) have no text while "me that" is spoken, and "CAR." pops up alone at 1.90. The premise line never reads. Fix: caption "GIVE ME THAT CAR" as the title exits, or move the title up.
- **24.23-27.53, no captions for 3.3 s:** this covers the loud "no." (24.38-24.9), the climax reaction, under BUSTED. "TWO." at 23.9 has no "one" or count before it.
- **Speaker colours:** Speed's words are white with gold keywords, and NPC and cop words are blue, used consistently. Speed's mouth is shut during the blue "HEY, GET OUT." (4.5-5.4), so the colour is correct.
- **Readability:** heavy condensed type, about 90 px tall with a dark outline, clearly legible at 360x640. Nitpick: the gold gift on the sweater sits against the right edge of most words (for example 4.5-6.5 and 18.7-19.4), so it reads like a stray emoji.
- **Safe zone:** text sits centred at y≈560-700, on the seam over Speed's chest. It is well clear of the bottom 380 px and the right 120 px, and never covers his face.
- **Stuck or overlapping text:** none. Words swap cleanly, the text clears in every silence, and it never collides with the title, the "10" counter or BUSTED.

## Defects
None.

## Sub-scores
- Sync and coverage: 8
- Readability: 8
- Speaker colours: 8
- Safe zone: 9
- Stuck or overlapping text: 9
