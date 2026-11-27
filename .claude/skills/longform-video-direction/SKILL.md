---
name: longform-video-direction
description: Creative direction for any narrated long-form video (video essay, YouTube documentary, comparison film, "the next video") from the first brief through script, voice, footage plan, sourcing, edit, mix, gates and review. Use whenever you are asked for a brief, outline, script, hook, voice-over, shot list, edit, mix or review round of a narrated video longer than about two minutes, or says "the next video". Encodes the reviewer's direction on the GTA6 x RDR2 film (2026-11-26) as rules with numbers and the checks that enforce them, plus a dated cut list that grows with every review. Do NOT use for Shorts or vertical clips (tools/shortedit and its PLAN.md own those) or for unnarrated motion graphics (/motion-graphics).
---

# Long-form video direction

The direction for a narrated video is set in the brief, before a word of script exists. the reviewer, reviewing round 13 of the GTA6 x RDR2 film: "I don't think the scripting necessarily needs to be refined. It's the skill of organizing the video and receiving the creative direction for the video", and that "usually happens in the initial stages when giving the instructions for the video."

So: **no script, voice-over or edit list starts until `BRIEF.md` exists** (from `references/brief-template.md`) with a thesis sentence, a hook spec, a segment table with point and takeaway lines, a per-sentence see plan, and the pace and sound targets. The brief is finished when a stranger could cut the film from it.

Supporting files:

| File | Use it for |
|---|---|
| `references/brief-template.md` | The direction document. Write it first, every time. |
| `references/segment-template.md` | Point → breakdown → takeaway, with side tags. |
| `references/phrasing.md` | Conversational VO rules and TTS spellings. |

Rule stores this skill points at (read them, do not copy them): `the repo's longform/README.md (failure modes) and gauntlet/README.md` (§0 ten rules, §1 rejected→rule table, §4 design, §5 audio, §6 critics); the playbook `<local path> Video Playbook - GTA6 Map Cold Open/00_CONTEXT - Long-Form Video Playbook.md` §3 and §6; the film's `HANDOFF.md` §3 and `CRITIC.md`; the memory `feedback-*.md` files. Section 6 below says where this skill overrides them.

---

## 1. The seven rules

Each rule: what it is, the reviewer's words, the numbers, where in the pipeline it is applied, and the check that proves it.

### R1 · Every segment opens on its point and closes on its takeaway

the reviewer: "each segment starts with the point and then gets broken down until there's some sort of takeaway or conclusion."

- **Point** = sentence 1, ≤ 20 words. Names the thing and which parent or source it comes from.
- **Breakdown** = 3–6 sourced facts, wording as in the facts file, ordered origin → now → what changed.
- **Takeaway** = last sentence, ≤ 20 words, ties back to the thesis with a side tag (for the GTA film: "that's Red Dead's half" / "that's GTA 5's half" / "rebuilt for Leonida"). No bridge sentence after it; the chapter card turns the page.
- 60–90 s per segment. The ledger (how many segments land on each side) is stated honestly at the turn and the verdict; never force a symmetric count.
- Stages: brief (segment table carries the point and takeaway lines before the script exists) → script (`references/segment-template.md`) → VO (a 0.4 s pause after the point and before the takeaway) → edit (point on the segment's clearest shot; takeaway on a 4–6 s hold, then the breather).
- Check: in the TTS text each segment has `point`, `breakdown`, `takeaway`; `build/shotlist.py` warns when one is missing.

### R2 · Longer clips, fewer cuts, each cut on the word

the reviewer: "cut a little bit too fast… allow clips to be shown for longer, with less cutting… slow down images or videos to match the beat of the voiceover so the cuts are very timely."

- Average shot length ≥ 4 s in the body (4–6 s), 3–4 s in the hook. Minimum hold 2.0 s except a designed split or wipe. No plain shot over 8 s unless the frame is moving (a still's push, a long tracking shot, ≤ 10 s).
- A cut lands within 0.1 s of the start of the word or clause that names its subject, never mid-word, read from the `.words.json` table.
- A slot longer than its clip is filled by slowing the clip (0.75–1.0×; 0.6–0.75× only with motion interpolation) or by a still with a slow push (1.06–1.10 over 4–6 s), never by a 0.3–0.9 s insert. Nothing static: stills drift ≥ 1 % of frame width per second. Splits held 4–8 s.
- Stages: brief (pace targets) → footage plan (one see entry per sentence, not per clause) → edit → gate.
- Check: `build/pace.py --asl-min 4.0 --min-hold 2.0 --long-max 8 --fill-min 0.9` exits 0.

### R3 · One clip, one use

the reviewer: "it's repeating a lot of clips. We generally only want to use one clip one time in the video. If you have to revisit a clip, that should be the last resort."

- Zero repeats across the whole film. Same source take at any in/out point counts as the same clip; a slot that runs on into the source's next shot has shown that shot too.
- A callback is a listed exception with a reason: ≤ 3 per film, never within 5 minutes of the first use, flagged `callback: True` in the edit list.
- When the plan needs more shots than the library has, source more (R4). Never reuse to fill.
- Check: `build/repeats.py` exits 0 with the callbacks listed.

### R4 · The footage shows the words

the reviewer: "showing what is being said… find stuff that actually represents what's being said… research keywords or Google searches that pull up those videos… copyright-free or license-free sites that have images… official trailer footage or photos."

- ≥ 90 % of sentences have a literal match: the thing the sentence names is on screen. The rest are declared mood shots.
- Every footage slot carries `see: "<the VO words it shows>"`. The search queries come from the sentence's own nouns and verbs plus the game name.
- Source order: official video and press photos → own capture → raw gameplay captures by other players (YouTube, X, Reddit; credited with creator and URL; nothing of theirs in frame: no captions, watermarks, face-cams, graphics) → license-free stills (Openverse, Wikimedia Commons) for real-world references. Never other essayists' edited material. Never a clip with audible licensed music.
- Tools, in order: `footage/search.py "<words>" --unused <edit list>` over the library; `research/scrapers/yt_search.py` + `yt_download.py` (Apify); `research/scrapers/x_search.py` + `research/x-ref/fetch_tweet.py`; Reddit search JSON + `yt-dlp` on v.redd.it; `footage/stills.py`; new material enters the library through `footage/ingest.py` so repeats and search see it.
- Check: `build/shotlist.py` exits 0 (every slot has `see`, every row has a source and license tier, no TBD). The shot list is also what the reviewer gets.

### R5 · Voice first, clip sound second, music in the background

the reviewer: "the music is a little bit too loud… the voiceover at the forefront; the clips, if they're going to have stuff that you can hear in them; the music, which needs to be in the background."

- The VO is the reference. Clip sound 8–12 dB under speech. Music 16–20 dB under while speaking, ≥ 12 dB under (relative to that chapter's speech) in gaps, never above the clip-sound bus. The hook bed sits where the rest of the film's bed sits.
- Breathers carry the clip's own game sound when the clip has it; the music does not lift there. Where no clip sound exists, the lift is ≤ ×1.33 and stays ≤ −10 dB relative to speech.
- Clip sound only from raw gameplay captures (tagged `audio: game`); trailers carry licensed songs and the official gameplay videos carry a narrator, so they stay muted.
- SFX about level with the bed, low-passed, no bright instant-attack hits. Master −14 LUFS / −1.5 dBTP, and the loudnorm pass must report `normalization_type: linear` (dynamic means the VO was limited).
- A light VO chain (high-pass 80 Hz, 2.5:1 compression, a safety limiter) before the mix keeps the VO dense enough that the master never squashes it.
- Stages: brief (sound targets) → sourcing (prefer clips with usable game audio for breathers) → mix (VO, clip, music, SFX buses; `--stems`) → gate.
- Check: `build/levels.py --speak 16,20 --gap 12 --breather -10 --nat 8,12 --hook-same 2` exits 0; `round.py` prints linear.

### R6 · Conversational VO that leads

the reviewer: "fix the pacing of the information. It can just be at a more casual pace… speak more casually, more conversationally… make the voiceover feel a little bit more prominent so that we're really in this video."

- 140–155 words per minute delivered. Second person. Contractions. One idea per sentence, ≤ 22 words. Numbers spelled as spoken. A signpost at every join ("so", "here's why", "next"). The VO names the subject before the picture explains it. No fragment-and-pause rhythm (the editor, 2026-11-20: "feels AI-like").
- Voice: the approved voice at a slower setting (ElevenLabs `speed` 0.90–0.92), stability a touch higher for an even long read, style low. Audition settings as ~5 curated picks on one paragraph before spending the quota on the whole film.
- Check: measured wpm per chapter from `.words.json`; a sentence-length lint on the TTS text.

### R7 · The hook states the thesis

the reviewer: "the hook is pretty weak. It doesn't really get to the point… communicate the idea that GTA VI is half Red Dead II and half GTA V… make that hook a little bit more simple and attention-getting."

- Thesis in sentence 1, ≤ 20 words. One proof line by 0:10. A named authority by 0:15. The count or the promise by 0:30. Hook ≤ 45 s of VO and ≤ 115 words.
- The first picture is the thesis (for a comparison: a split of the two parents, the subject taking the frame). Hook ASL 3–4 s.
- Check: hook word count; the word-time of the count in `ch00.words.json` under 30 s.

---

## 2. Templates

- `references/brief-template.md`: thesis, hook spec, segment table (point and takeaway per segment), per-sentence see plan with search queries, sourcing policy, pace targets, sound targets, one-clip rule, runtime budget, review plan.
- `references/segment-template.md`: the point → breakdown → takeaway block, with the see and source line per fact.
- `references/phrasing.md`: how the VO is written for the ear, and the TTS spellings.

---

## 3. The cut list

What a reviewer rejected, in their words, and what replaced it. Dated and numbered. Add to it; never delete from it.

**Added after the reviewer's review of r13 of the GTA6 x RDR2 film, 2026-11-26**

1. No segment that opens on a fact. "In 2018, Rockstar said Red Dead 2 had around two hundred animal species…" opened system 8. Open on the point, then the facts.
2. No segment that ends on a bridge or a stray fact ("Even fishing kept its rule…", "You've used it before."). End on the takeaway and its side tag.
3. No body average shot length under 4 s. r13 ran a 2.3 s median and 50 slots under 1.5 s: "cut a little bit too fast".
4. No clip used twice. r13 made 368 clip references from 198 shots; one shot appeared nine times.
5. No mood shot where the VO names a thing. Hunting, fishing, storms and greet/antagonize played on unrelated trailer footage because the official library had no shot of them. Source the shot.
6. No music that rises to the voice. r13's bed sat only 7–12 dB under in the gaps and the breathers lifted it to speech level: "the music is a little bit too loud".
7. No hook that opens on the proof and buries the thesis. "In GTA 6, your car is your horse" came first; "fourteen systems" came at 1:03; "half Red Dead 2, half GTA 5" was never said.
8. No 165 wpm read. Conversational is 140–155.
9. No direction given after the script. Thesis, segment structure and the see plan live in the brief, before scripting.

### Self-check before showing the editor or the reviewer

Run in order; paste the outputs into the round folder.

1. Script lint: each segment has point / breakdown / takeaway; hook ≤ 115 words; sentences ≤ 22 words; digits spelled out.
2. `build/shotlist.py` → `build/shotlist.md` complete: every slot has `see`, every row a source and license tier, no TBD.
3. `build/repeats.py` = 0, callbacks listed with reasons.
4. `build/pace.py` within targets (ASL, minimum hold, longest hold, under-filled slots).
5. `build/clipcheck.py` and `build/flashscan.py` clean.
6. `build/levels.py` within targets; `round.py` master −14 / −1.5 with `normalization_type: linear`.
7. `motion_curve.py` on the hook (cut steps ≤ 2×, no stalls).
8. Watch the hook and two segments at phone size yourself.
9. Write the one-page "what changed per note" table before sending anything.

---

## 4. When a review comes in

1. Save the notes verbatim to `films/<film>/rounds/rNN/review-<reviewer>.md` with the date.
2. For each note decide: did an existing rule fail (a process miss) or is this new direction (a new rule or a changed number)?
3. Append a numbered, dated entry to the cut list above, in the reviewer's words, with what replaced it.
4. Add a row to `LEARNINGS.md` §1 (date, what was shown, their words, rule).
5. If a number changed: edit the rule in §1 here, the supersedes list in §6, and the film's `CRITIC.md`, so blind critics judge by the new numbers.
6. Add or extend a gate or a brief field so the note cannot recur. Never fix the same note twice by hand.
7. Reply with the per-note table: note → what changed → where (timestamps) → how it is checked now.

---

## 5. Working with the editor and a reviewer

- Give ~5 curated options when a judgement needs an ear or an eye (voice settings, music, prototype stills). Never a batch.
- Show the hook and one segment early (r01/r02). The biggest changes come from the director, not from critics at r04.
- Measure before you critique: repeats, pace, levels and flash frames are numbers, not opinions.
- Hand over a folder, not a file: the film, the brief, the marked script, the shot list, the per-note table, and the gate outputs.

---

## 6. Where this skill supersedes the older rules

- `LEARNINGS.md` §4.2 / §4.4, the film's `HANDOFF.md` §3 and `CRITIC.md` motion role: "ASL 2–3 s, never 7 s+ without a visual change; splits 3–6 s" → R2 (ASL 4–6 s body, 3–4 s hook, ≤ 8 s plain / ≤ 10 s with motion, splits 4–8 s).
- `HANDOFF.md` §3 "Only Rockstar-channel footage… Never third-party captures", `CRITIC.md` hard defect "third-party footage", playbook §6.4 → R4 (raw gameplay captures allowed when the words need them, credited, nothing of the creator's in frame; the defect is now unlicensed music audible or another creator's edited material in frame).
- `LEARNINGS.md` §0.9 and §5 "music 13–15 dB under speech, lifting in gaps; breathers are music swells, never footage sound" → R5.
- The 30-second contract keeps "named authority by 0:15, the count by 0:30" and adds "thesis by 0:05" (R7).
- Playbook §6.1 "3–5 distinct beats in 20 s" is for a 19-second cold open; a long-form hook has three beats in 30 s.
- Everything else stands: facts only from the facts file's "Say" list, every opinion attributed, Oswald, one accent per game, no stat cards, no abstract metaphor objects, official footage ≥ 50 % of runtime, measure before critique, ~5 curated options.
