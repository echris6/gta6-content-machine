# Spec: captions (r01)

## Findings
- **Sync is frame-accurate.** I checked word onsets frame by frame, and for the bleeps I used the ~1 kHz tone in the spectrogram. Every caption lands within ±0.07 s: WHAT 2.53/2.50 heard; F***? 3.333/bleep 3.33; HUH? 7.633/7.60; F***? 10.433/bleep 10.43; IT'S 10.70/10.70; F*** 16.333/bleep 16.33; YOU, 16.60/16.66; WHAT? 19.333/19.34. The censored captions match the bleeps exactly.
- **Readability at phone size is strong:** heavy condensed caps with a dark stroke and shadow. Every word reads at 360x640.
- **Colour logic:** there is one speaker. Gold marks emphasis (BIGFOOT, HUH?, WHAT?) and white is used for filler. This is consistent, with one exception: the final WHAT? (19.33) lands white and turns gold about 4 frames later through a shine sweep, unlike the other gold words.
- **Placement:** the captions straddle the cam/gameplay seam (y≈600-720). They never cover the streamer's face and are well clear of the bottom 380 px. The widest caption, the hook BIGFOOT at 0.0 s, reaches x≈940, just inside the 960 limit.
- **Missing word:** "Hey!" at 0.42 has no caption because the hook title holds the slot. This is minor.
- **Taste:** with one word at a time, "IT'S" shows for only 7 frames (10.70-10.93) and the payoff line is split. Pairing "IT'S BIGFOOT." and "YOU, BIGFOOT." would hit harder.
- **Gap:** the screen is blank for 4 frames (3.20-3.30) between THE and F***?. This is a natural pause and is acceptable.
- No caption is stuck or overlaps another. Every caption clears 0.3-0.6 s after its word ends, and the hook title is gone by 1.57 s.

## Hard defects
None.

## Sub-scores
- Sync: 9
- Readability: 8
- Speaker/emphasis colours: 8
- Safe zone: 9
- Stuck/overlap: 9
- **Captions overall: 8**
