# r01 fixes (plan.json)

New length: 658 frames, 21.93 s (was 662 frames, 22.07 s). Lint: 0 errors, 1 warning (explained below).
New segment starts (output s): E0 0 · E1 1.0 · E1b 3.0 · E1c 4.83 · E2 8.4 · E3 12.37 · E3b 14.0 · E4a 15.2 · E4b 15.87 · **E5a 17.7 · E5b 18.3** · E6 19.03 · E8 19.9 · FZ 21.33–21.93.

## Changed
1. **Flash at 18.33 s: fixed.** It came from the source. Src 47.85 is a single dark frame (p50 108, between 189 and 249), and the cam band dips on it too, at the game's cut to the surface (47.883). E5 (47.20–48.98) is now split:
   - **E5a**, src 47.20–47.80, output 17.7–18.3: underwater, rising to the light. It ends 2 frames before the dark frame.
   - **E5b**, src 48.38–49.10, output 18.3–19.03: the surface shot under the bridge, with "Come on, Lucia." complete (48.40–48.94).

   The cut lands in the no-speech span 47.16–48.40, so no word is cut. The dark frame and the 0.5 s of near-white peak (p50 ~249, 47.88–48.37) are gone.
2. **Surfacing white-out (old 18.37–19.4): fixed.** 47.883 is removed from `effects_ok`. E5b now has `fix auto, effect 47.883`. It solves to contrast 1.26–1.36 and brightness −0.25…−0.29 on the first frames, easing to about 1.2/−0.12 by local 0.47 s. The auto table drops to identity at the dossier's "recovered" mark (48.883), but the shot is still bright there (p50 ~229), which would make a 10–20-level pop mid-shot at about 18.8 s. A hand `fix` ramp takes over at local 0.49 s (contrast +0.2, brightness −0.12, easing to 55% by the cut) to cover that. The warm grade stays on top, as the beat's one treatment.
3. **Hook, 0–1.0 s: the critic asked to open on a faceplant plus a scream.** The cold open moves from the grab (src 10.86, Kai's face neutral, his "Get up." inaudible under the stinger in the Short's transcript) to the faceplant: src 6.33–7.03. That covers the impact at 6.367, under the frame-0 boom, and Kai's biggest reaction in the clip, the "OH—" shout (6.50–6.80, mouth 4.4× his median). "fuck" at 7.08 stays outside. The "ESCAPE PLAN" title now sits over a faceplant. E0 gets `fix auto, effect 6.067` for the cyan cast. The rewind into E1 is unchanged.
4. **Punchline audio, 19.9–21.33: "at the time" was being cut off.** The Short's transcript stops at "idea." (src 63.99), because E8 ended at 64.01 and the silent freeze followed. E8's out moves to 64.20, into the measured gap: −30 to −32 dB at 64.17–64.24, before Kai's next line starts at 64.25. A lift (×1.41, E8+1.2 → E8.end) raises the quiet "at the time". Caption `drop` rules remove the mis-timed Scribe words "They put the storyline-" (64.0–64.12) and "AT"/"THE". Without them, "AT" fused into an "IDEA AT" pair. The line now reads IT · SEEMED · LIKE · GOOD · IDEA · TIME (payoff). The NPC range is extended to 64.2.
5. **Room for the laugh / hairline crop at the freeze.** The FZ freeze moves to src 64.19 and is now 18 frames (21.33–21.93, was 15). The cam zoom drops from 1.18 at fy 0.4 to 1.10 at fy 0.3, which stops the hairline crop the tech critic flagged at 21.57.
6. **Cutscene letterbox (old 20.33–22.07).** E8 and FZ get a game-band `zoom z 1.08, fy 0.9`. That crops about 66 source px off the top, which removes the black bar under the seam.
7. **Stream-overlay orbs at the bottom edge (0–15 s).** The game crop changes from [535,0,912,1062] to [563,0,856,996]. That keeps the 1080:1256 aspect (0.859), keeps the same centre, and drops the bottom 66 px where the blue/red orbs sit. It also removes the cutscene's bottom letterbox bar.
8. **Music drop before "You went swimming?"** epic_reveal now runs E5a → E6−0.05 with a 0.2 s fade, so the officer's line (19.03–19.9) plays with no music. goofy now starts at E8 (19.9) instead of E6+0.05. tension ends at E5a, and the riser leads E5a by 0.4 s. It peaks on the cut to the surface at 18.3.

## Not changed (and why)
- **5.07 s flash.** Already fixed in the builder (the auto `fix` now starts on the jump frames). E1c's cut is unchanged.
- **"Escape beat unclear", old 11.9–12.1 (src ~13.9–14.2): source limit.** The game itself cuts from the struggle on the bank to the officer at the water's edge (rank-1 camera jump at 14.25). No frame in the source shows the slip past him; that missing action is the bug the story is about. "WHAT THE F***?" is the reaction to it, and that stays.
- **RGB split / green cast, 5.1–9.5: source.** The fringing is baked into the stream's footage on the fall (see the 6.0–7.0 contact tiles). The cast is already handled by E1c's auto fix (and now E0's). The jolt is the one fall treatment and stays.
- **Underwater muffle 14–18 s: builder limit.** The plan's music has no filter option, and the library has no underwater SFX. The drop in item 8 adds the dynamics the critic asked for.
- **LRA 1.8 / squashed mix: builder mastering** (compressor and limiter). The silence under the officer's line is the plan-level fix.
- **Kai's first "Get up!" (src 0.68) uncaptioned.** It sits under the title. PLAN.md: no captions until the title clears (1.63 s).
- **Officer and Lucia both blue.** PLAN.md and the builder have one non-streamer colour. The on-screen game subtitle confirms both lines are game characters ("Yeah. It seemed like a good idea at the time…"), so blue is correct.
- **"TIME." blue → white → gold.** That is the builder's payoff animation (white 3D, then the gold ignite).
- **YOU (19.50) 0.12 s early and GOD 0.13 s late.** Both are under the 0.15 s limit. The builder now pairs "MY GOD" (fast speech), which removes the GOD lag.
- **Soft, upscaled webcam: source.**

## Remaining lint warning
- `cut_mid_word` at 21.33: "E8 out 64.2 cuts storyline- (64.12–64.78)". This is a false positive from collapsed Scribe timings: "put" and "the" have zero length, and "time." is listed at 63.90–63.96 although it is heard after "idea" ends at 63.99. The measured RMS has a −30 dB gap at 64.17–64.24, and Kai's "(they) put the storyline" starts at 64.25, so the cut at 64.20 sits in silence.
