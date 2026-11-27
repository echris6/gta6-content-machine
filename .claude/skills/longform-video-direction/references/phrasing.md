# Phrasing for a conversational VO

the reviewer on r13: "It can just be at a more casual pace and doesn't need to be so quick. You can speak more casually, more conversationally… make the voiceover feel a little bit more prominent so that we're really in this video and we're able to clearly hear the voiceover as it leads us through the different points."

## Writing for the ear

- **Second person.** "Take your car." "You'll notice this in your first hour." The viewer is in the sentence.
- **Contractions.** "That's", "it's", "they're", "won't". Written-English forms read as narration, not talk.
- **One idea per sentence, ≤ 22 words.** If a sentence needs a semicolon, it is two sentences.
- **Subject before fact.** Name the thing, then the attribution and the number: "Take your car. Three different reviewers wrote the same line…", not "Three different reviewers wrote that your car…".
- **A signpost at every join.** "So", "here's why", "next", "but", "and that's the point". The VO leads; the viewer never has to work out why the subject changed.
- **Hedge exactly as the source hedges.** "Edge reports", "Rockstar says", "Kotaku's reviewer found". Never upgrade a report into a fact.
- **Nothing the screen repeats word for word.** Quote tickets show the source's exact words; the VO paraphrases.
- **No fragment-and-pause rhythm.** "Red Dead. Rebuilt. For cars." reads as AI (the editor, 2026-11-20). Flowing spoken paragraphs.
- **Spoken numbers in the TTS text.** "twenty eighteen", "a hundred and seventy", "ninety-seven". Game names as the voice should say them: "GTA Six", "GTA Five", "Red Dead Two".
- **Point and takeaway get their own paragraph** so the TTS gives them air (≈ 0.4 s).

## Pace and delivery

- Target 140–155 words per minute delivered (measure from the `.words.json` table: words ÷ minutes of speech).
- ElevenLabs `voice_settings` on the approved voice: `speed` 0.90–0.92 (documented range 0.7–1.2; verify the first call accepts it and the measured wpm drops), stability a touch higher than the energetic read (0.5 vs 0.4) so a long read stays even, `style` low (≤ 0.10) so it reads as talk, not performance, `use_speaker_boost` on.
- Audition as ~5 curated settings on one paragraph (< 2k characters) before voicing the film. Deliver the five as numbered files with the measured wpm; the editor picks.
- Voice the hook first, then the rest in film order, so a quota shortfall lands at the end, not in the hook.

## Lint before sending text to the voice

- Any sentence over 22 words → split it (the hook's single long causal sentence is the only tolerated exception, and only if the read stays under 45 s).
- Any digit in the text → spell it.
- Any segment missing a POINT first sentence or a TAKEAWAY last sentence → fix the structure, not the voice.
- Estimated runtime = words ÷ 150 × 60 s; compare with the brief's runtime budget before spending quota.
