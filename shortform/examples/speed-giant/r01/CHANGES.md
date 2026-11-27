# r01 -> r02 changes (speed-giant)

Backup of the r01 plan: `rounds/r01/plan.r01.json`. Lint (`--lint-only`): 0 errors, 0 warnings. New length 22.27 s (was 23.43).
Output times below are r02 times. From E1 onward everything is 1.0 s earlier than r01, because E1 is 1.0 s shorter.

## Punchline (verified first)
- **"Best moment of my life" was not reliable, so it is gone.** Source 117.06-117.80 gets three different readings:
  - source Scribe: "Best moment of my life" (speaker_1);
  - Scribe on the Short: "Alright, you mind if I-";
  - whisper.cpp medium.en, on both the source and the Short: "I'm on my way".
  The dossier also marks those words "the streamer may be talking over this line" (mouth energy 1.5-3.1, between Speed's median of 7.3 and the NPC median of 1.8). The line is ambiguous, so it can't be the payoff.
- **New payoff: Speed's own "What the-"** at source 119.00-119.44. Speaker_0 with his mouth moving (6.1/5.2), and every transcript agrees on it.
  - E6 is now cam 118.80-119.50 with game_in 116.50, at output 21.07-21.77. The game shows Jason being slammed into the dirt.
  - Caption `WHAT THE-` (replace WHAT→"WHAT THE-", drop THE in E6). It shows at 21.27 on the "What" onset, as gold payoff, ignite 21.41. It is white/gold, Speed's colour: the "gold on a game line" issue is gone.
  - FZ2 freezes at cam 119.48 (mouth on "the-") with game_at 117.18 (him sprawled), from 21.77 to 22.27. The 6% punch and the scratch are unchanged.
- **Launch reaction (story: "cam blank through the launch").** E5's slow-mo cam now jump-cuts: cam_cuts [[115.94, 17], [118.30, 15]].
  - Output 20.00-20.57: the launch.
  - Output 20.57-21.07: Speed's frown, running continuously into "What the-".
  - This also cuts the whole ambiguous game line (117.06-117.80) out of the audio.
- **Ground-slam accent (tech #7):** a game-band jolt at E6+0.47 (21.54 out). That is the landing frame, src 116.967, checked frame by frame. A `body_fall` SFX sits on the same time, at 0.75.

## Time-skip card (honest number)
- I checked the stream clock: 20:12:54 at src 45.40 (the FZ hold) and 20:13:21 at src 72.22 (E3 in). That is **27 s**, which matches the plan's `to: 27`.
- The card still rendered "16 → 17". The fault is in the component: the tens drum could only carry once (`clamp(u - 9, 0, 1)`), so any count above 19 locked on 1x.
- Fix: in `tools/shortedit/components/timeskip/index.html` the tens drum now carries on every decade it crosses. Counts that end at 19 or less render exactly as before. The plan is unchanged at 0→27. The card plays at 10.33-11.43.

## Captions
- `DOWN.` no longer sits on the card: `off_caps` E2c DOWN max FZ. It clears at 10.33, after 0.65 s on screen.
- Fast run, checked in timeline.json against source onsets (E4 at 14.23). Every word is within 0.05 s:
  - I 14.29;
  - FEEL LIKE 14.42 (paired by the builder);
  - I 14.57;
  - GOTTA 14.70;
  - HUG 14.87;
  - HIM. 15.07.

## Story / hook
- **Hook face:** the E0 cold-open cam moved from 100.00 to 101.00. That is Speed's pained, open-mouthed grimace while the hug crushes him (groaning, no words, so no repeated caption). Game_in 99.85, the hug, is unchanged.
- **Giant missing after the hook:** E1 now starts at 7.80 (was 6.80), which removes 1.0 s of Jason running with the brute out of frame. "OH, SHIT." still clears the title at 1.68.
- **Jump cut at E3c→E4** (tech #4, 14.23): E4's game band now runs on from 95.22 (game_in), so the gameplay is continuous across the cut. The cam stays on true time for lip sync.
  - E3c's warm grade and push are now on the cam band only, so the game band has no grade or zoom jump at the join.
  - The HUG/DECLINE prompt now stays until Jason actually hugs.

## Music
- `emotional` +4 dB trim (was 18.3 dB under the speech, aim 13-15).
- `busted` -3.5 dB trim (was 9.9 dB under). It now ends at E6+0.02 with a 0.12 s fade. That leaves a real drop before Speed's "What the-": the reaction lands on game audio, the slam and the ding instead of a cue.
- These levels are estimates. Confirm them in the r02 output rule check.

## Not changed, and why
- **Softness of the hook and hug gameplay** (0.0-1.0, about 15.6-18.0 now), and the RGB split / red vignette on the squeeze (about 18.7-19.2). These come from the source: the game's hug-camera bloom and depth of field, plus its red hurt vignette and chromatic split. They are listed in `effects_ok`, and the hug is the premise, so it can't be cut around.
- **Giant small and fight distant** (5.77-10.33, tech #5 and the story's "two static shots"). This is a source limit: the game camera keeps the brute far behind Jason through 37-45 s, and the gameplay crop is per-source. A zoom would only soften the band further.
- **Burned-in game subtitles** ("Oh shit!", "you okay, buddy?") and the HUG/DECLINE prompt: these are source game UI.
- **Cam during the 1x run-up to the hit** (19.23-20.00): it must run on true time up to the hit. The reaction is now cut in during the slow-mo instead.
- **Audio dip at the E3c→E4 cut and the hard onset after the card** (tech #2 and #3). The builder's new 25 ms out / 12 ms in fades handle these. The louder emotional bed also fills the gap. Nothing to change in the plan.
- **Things the critics should still check on the render:**
  - Speed's frown at cam 118.30-118.80. I chose it from a 5 fps contact sheet only.
  - Whether the WHAT THE- ignite at 21.41 and the slam at 21.54 feel crowded.
