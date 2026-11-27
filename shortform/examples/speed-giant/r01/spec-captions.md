# spec-captions (r01)

Method: I pulled every frame of the caption band (600x150 at the seam) and checked when each word first appears against both transcripts. The source transcript, mapped through the cuts, matches the Short's own transcript word for word wherever they overlap.

## Findings
- **Sync:** about 85% of words land within 1 frame of onset (4.30-9.33, 12.53-15.43, 17.93-19.93). The exception is the fast run at 15.44-15.97. Every word there is held for exactly 4 frames, so the captions fall behind. LIKE shows at 15.57 (heard 15.44, +0.13), I at 15.70 (heard 15.58, +0.12), GOTTA at 15.83 (heard 15.66, **+0.17**) and HUG at 15.97 (heard 15.88, +0.09). They catch up at HIM. (16.10). Fix: pair the words ("FEEL LIKE", "I GOTTA") or drop the minimum hold.
- **Payoff line is unverified (22.13-23.43):** the caption reads BEST / MOMENT / OF MY / LIFE. The Short's own transcript hears "Alright, you mind if I-" (22.10-23.38). The game shows no subtitle there. This needs a human listen. A wrong punchline is the worst caption error possible.
- **Speaker colours:** blue for game voices and white for Speed is consistent, and in-game subtitles confirm "Oh shit" and "you okay, buddy". But LIFE. (22.70) turns gold, which is Speed's emphasis colour, on a game line.
- **Overlap:** DOWN. stays on top of the "16 SECONDS LATER" card from 11.37 to 11.57 (about 6 frames). From 12.5 to 14.3 the in-game subtitle repeats HEY / YOU OKAY, BUDDY? (minor clutter).
- **Readability and safe zone:** a heavy stroked display face, easy to read at 360x640, one word at a time. It sits centred at y≈600-720, well clear of the right 120 px and bottom 380 px. No caption is stuck. The band clears in every pause (10.07, 13.10, 16.53, 20.47).

## Defects
- 15.83 GOTTA is 0.17 s late (marginal: 1 frame over the 0.15 s limit).

## Sub-scores
sync 7 · readability 9 · speaker colours 7 · safe zone 10 · stuck/overlap 8 → **captions 7**
