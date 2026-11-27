# Brief template for a narrated long-form video

Write this **before the script**, save it as `BRIEF.md` in the film folder, and get the open decisions confirmed by the editor. The brief fixes the direction; the script, the voice and the edit only execute it. the reviewer's note on r13: the organisation problems "usually happen in the initial stages when giving the instructions for the video."

The brief is finished when a stranger could cut the film from it.

---

```markdown
# Brief · "<working title>" · <runtime budget> · 16:9

## 1. The thesis

One sentence, ≤ 20 words, the film's claim in plain words. It is the first sentence of the hook and the thing every takeaway ties back to.

> <thesis>

## 2. The hook (≤ 45 s, ≤ 115 words)

- 0:00 thesis (sentence 1)
- by 0:10 the proof line: <the one example a stranger gets at once>
- by 0:15 a named authority: <who, outlet>
- by 0:30 the count or the promise: <"fourteen systems" / "three things nobody mentions">
- first picture = the thesis: <split of the two parents, the subject takes the frame / the object itself>
- hook ASL 3–4 s

## 3. The segments

| # | Segment (card line) | Side tag | POINT (≤ 20 words, sentence 1) | TAKEAWAY (≤ 20 words, last sentence) | Facts (ids) | Target s |
|---|---|---|---|---|---|---|
| 1 | <X becomes Y> | <A's half / B's half / rebuilt> | <…> | <…> | <A01, A04> | 60–90 |
| … | | | | | | |

The ledger: how many segments land on each side, stated honestly at the turn and at the verdict. Never force a symmetric count.

## 4. The see plan (one line per sentence)

For every sentence of the planned script: what is on screen, where it comes from, the search queries that find it.

| Seg | Sentence (short) | SEE (the thing named, on screen) | Source tier | Queries | Clip sound? |
|---|---|---|---|---|---|
| 1 | "Take your car…" | GTA VI trunk, weapons laid out | official (library) | `search.py "trunk weapons"` | no |
| 8 | "…drove north to hunt" | Jason aiming a rifle at a deer | gameplay capture | `yt: "GTA 6 hunting deer gameplay"`, `x: "GTA 6 hunting filter:videos"`, `r/GTA6 "hunting"` | yes |

Source tiers, in order: official video/photo → own capture → raw gameplay capture by another player (credited; nothing of theirs in frame) → license-free still (Openverse cc0/by, Wikimedia Commons). Never another essayist's edited material. Never audible licensed music.

## 5. Footage rules for this film

- One clip, one use. Callbacks allowed: <0–3>, listed here with a reason: <…>
- Official footage ≥ 50 % of runtime; graphics are connective beats.
- Library expansion needed before the edit: <sources to download / ingest, with ids>
- Credits: `build/shotlist.md` is the credits list; it ships with the film.

## 6. Pace

- ASL ≥ 4 s body (4–6 s), 3–4 s hook; min hold 2.0 s except designed splits/wipes; no plain shot > 8 s without motion.
- Cuts within 0.1 s of the word that names the subject. Fill long slots with speed 0.75–1.0 (0.6–0.75 with interpolation) or a pushed still; never a sub-second insert.
- Breathers: one per segment, 2–4 s, on the segment's best clip, with clip sound where the clip has it.

## 7. Sound

- VO at the front: light chain (HP 80 Hz, 2.5:1), 140–155 wpm, voice <name/id>, settings <json>.
- Clip sound 8–12 dB under speech (raw gameplay captures only; trailers and narrated videos stay muted).
- Music 16–20 dB under speech while speaking, ≥ 12 dB under in gaps, never above the clip bus, no lift in breathers that carry clip sound (else ≤ ×1.33, ≤ −10 dB).
- SFX level with the bed, low-passed. Master −14 LUFS / −1.5 dBTP, `normalization_type: linear`.
- Cues: <one per act, where each starts, where the last one's ending lands>.

## 8. Runtime budget

<words> words at ~150 wpm ≈ <VO s>; + cards (<n> × 3 s) + breathers (<n> × 2–4 s) + tails ≈ <total>. the editor has approved <total>.

## 9. Voice and quota

Characters needed (script + audition + 15 % retakes): <n>. Quota left this month: <n>. Audition plan: 5 settings on one paragraph (< 2k chars), the editor picks.

## 10. Review plan

- Self-check (skill §3) before anyone sees it.
- Critic round: story / motion / tech / footage-match + judge, on `rounds/rNN/` with `shotlist.md`.
- Hand-off folder: film, BRIEF, marked SCRIPT, shotlist.md, WHAT-CHANGED.md (per-note table), gates/.

## 11. Open decisions for the editor

1. <runtime>
2. <sourcing scope>
3. <voice>
4. <…>
```
