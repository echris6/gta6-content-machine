# Turning the research aggregate into idea cards (the agent step)

`research/ideas.py` does the deterministic part: it collects YouTube / X / Reddit / official uploads, computes outlier ratios, n-grams, questions and comparisons, clusters them by format, and writes **draft** cards (`status: "draft"`). This file is the creative part. Claude Code (or any agent) follows it on that output file.

## Inputs
- `research/out/ideas-<date>.json`: read `aggregate` (top_outliers, top_ngrams, questions, comparisons, clusters, official) and the draft `ideas`.
- `.claude/skills/longform-video-direction/SKILL.md` §1 (R1–R7): an idea that cannot satisfy R4 (footage shows the words) or R7 (thesis in one sentence) is not an idea yet.

## Do
1. Keep 5–8 cards. Merge drafts that are the same argument; split a cluster that holds two arguments.
2. For each card write:
   - `title`: the YouTube title you would ship (≤ 60 characters, no clickbait the film can't pay off).
   - `hook_line`: the thesis in ONE sentence, ≤ 20 words, something a viewer can repeat ("GTA 6 is half Red Dead 2 and half GTA 5"). It is sentence 1 of the hook.
   - `angle`: why this take and not the obvious one; what the viewer gets that the top videos didn't give them.
   - `format`: essay / comparison / map guide / real-vs-game / timeline.
   - `evidence`: keep the 2–4 items that prove demand (views, outlier ratio, likes, score). Never invent numbers; only items present in the aggregate.
   - `footage_plan`: official footage available (which uploads), captures needed (what the library lacks), stills needed. Official ≥ 50 % of runtime must be plausible.
   - `facts_to_source`: the 5–10 claims the film rests on, each with where it will be checked (Rockstar Newswire / official site first, then named outlets).
   - `est_runtime`: from the segment count (60–90 s per segment + a ≤ 45 s hook).
   - `risk`: the honest weak point (crowded topic, unsourceable claim, footage that does not exist yet, Rockstar's intent stated as fact).
   - `status`: "final".
3. Rank by: demand (outlier ratio and views) × footage availability × how sharp the thesis is. Put the rank order in the file.
4. Rewrite the same JSON file in place. Show the user the cards as a short table (id, title, hook line, format, top evidence, runtime, risk) and ask which one to make. Then `python3 longform/new_film.py <idea-id> --ideas <file> --name <slug>`.

## Do not
- Claim intent ("Rockstar copied Miami"); frame it as a check ("everyone says… so I checked").
- Propose an idea whose proof is other creators' edited footage.
- Pad to 8 cards; 5 strong ones beat 8.
