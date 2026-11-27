# r01 → r02 changes (kai-spoke-too-soon)

The previous plan is saved as `rounds/r01/plan.before.json`. Lint: 0 errors, 0 warnings. Length goes from 24.77 s to 20.63 s.

New output timeline: C0 0.00 · E1 1.00 · E2 1.83 · E3 3.07 · E5 7.73 · E6 8.70 · E9 10.50 · E10 14.43 (REVEAL/HOLY 16.13) · E11 18.10 · FZ2 20.13 to 20.63.

## Changed
- **Hook dead zone and repeat (story: 1.0–2.3 had no words, stakes arrived at 2.3–3.5).** E1 is now src 0.28–1.10, the first "Five stars." only. It plays at 1.00–1.83 under the title, so the stakes are heard at 1.04. The repeated "We have five stars" is gone (PLAN: no repeats), and the first caption, GOT A, now lands at 1.87 instead of 2.30. The punch moved onto "stars" (local 0.38, output 1.38). FIVE is out of `hot` because it now sits under the title, uncaptioned.
- **"Chat, that was crazy" cut (story: 12.86–14.5).** E8 is removed, and the brag (E9) now follows "evaded pursuit" directly at 10.50. E9 `game_in` is now 61.85, so the quad ride carries on from E6 with no jump. CRAZY is out of `hot`.
- **Buried "AH AH" (captions: 4.80–6.30).** E3 now starts at src 18.52, on "I'm", which drops the five "ah"s (0.67 s). The old caption drop for them is no longer needed. A `lift` of ×1.5 sits on "I'm out ×3 / What's my position?" at 3.07–4.59. The dossier's mouth energy shows he is talking there; his voice was just low.
- **Siren wash steps on the relief (story: should die at "vehicle's gone").** Police now runs `E2` → `E3+1.62` (1.83–4.69) and stops just before VEHICLE'S (4.73). This also takes the blue dispatch captions off the red/blue flashes (captions: contrast at 7.10 and 8.70).
- **"GOT A SPIKE STRIP" missing "A" (captions: 3.52).** Added a replace GOT → "GOT A" in E2 (1.87). The lone "a" was being dropped as filler.
- **"I" flicker of about 3 frames (captions: 8.14).** "I" in "I repeat" is dropped (src 21.27–21.35), so REPEAT, shows on its own at 5.93.
- **Blank map-open frames (tech: 18.47–18.53).** E10 now starts at src 93.10, 3 frames later and before "Bro" (93.16). REVEAL and the cam punch moved to E10+1.70, so they still fall on src 94.80 "Holy" (output 16.13).
- **Map tab bar sliced under the seam (tech: 18.6–24.77).** The game band gets a `zoom` of z 1.04 with fx 1.0 and fy 1.0 on C0, E10, E11 and FZ2. It trims about 50 output px off the top (the half "JASON & LUCIA … PROGRESS" bar) and keeps the right edge fixed, so the cops panel is not cut any further. The layout crop is unchanged.
- **Static map frames (rule-check freeze warnings, story "stall", tech: 21.23–21.47 and 21.97–22.23).** E10's game band now has a slow `push` at rate 0.012, anchored bottom-right, so the map keeps moving through both static stretches (now about 17.1 and 17.8) and through the bleep.
- **No music shift at the map opening, no hit on HOLY (story and tech).** epic_reveal used to start at REVEAL from 0 s, which is its soft tremolo, so it never hit. It now enters at E10+0.02 (14.45) with offset 6.76. Its tense swell plays under the map fade-in, and the full-orchestra hit (cue hit_s 8.44) lands exactly on HOLY at 16.13, together with the cam punch. An `impact` (0.4) is added on the map snap cut at 14.43, which lint accepts because it is a cut anchor.
- **No music shift at "evaded" (story: 11.0).** The chase cue still stops at E6 (8.70), but hype now enters at E6+0.6 (9.30), on EVADED, from a strong downbeat (offset 2.14). The cut into E6 gets a short music drop-out, so the relief reads.
- **Cold open 5 dB hot (tech: 0–0.8).** `seg_gain` C0 is ×0.6, boom 0.55 → 0.4 and whoosh 0.45 → 0.3.
- **Payoff the quietest stretch, with holes in HOLY (tech: 18.5–22.2).** `seg_gain` E10 is ×1.4 (+2.9 dB). The orchestra entering on HOLY also fills the hole that used to sit in the middle of the word.

## Not changed
- **2-word caption chunks for the radio lines (captions):** this contradicts PLAN.md ("one word on screen at a time"). IS and IN already hold 5 frames or more. The only short one, "I", is fixed by the drop.
- **Cold-open face is a "flat stare" (story):** this is a source limit. I checked cam frames at 94.85–96.00. Kai's open-mouth "Holy" at 94.78 is the strongest face in that window, and starting later cuts inside "Holy" (lint warns cut_mid_word). The better face is the lean-in at 104.86, but cold-opening on it would play "the whole county want me" early and spoil the punchline. C0 stays at 94.78; only the map reframe was added.
- **Map is "purple blobs" at phone size, cops panel runs off the right edge / under the right rail, only half the map width shown (story and tech):** this is a layout limit. The panel extends past the game crop's right edge (src x 1454), and a `zoom` can only crop inside the rect. The rule is one crop rect per source, and the brief says not to change it. The fx 1.0 anchor at least keeps the panel from being cut further. Zooming out to show the whole county is not possible.
- **"Holy" under the hook title at 0.00–0.44 with no caption (captions, minor):** captions must not sit under the title (hook_end 1.66 is a lint error rule). Left as is.
- **LRA of 2.0 / flat wall overall (tech):** this comes from the builder's compressor and normalisation, not the plan. The music drop-out at E6, the swell-to-hit at the reveal and the lift and gains above add the plan-level contrast.
- **The bleeped "fuck" at the end of E10:** kept. "Holy [bleep]" is part of the reaction, and the push now covers the static map under it. The slur at src 103.5–103.98 stays outside every segment (E10 ends at 96.76, E11 starts at 104.82).
