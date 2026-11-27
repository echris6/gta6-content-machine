# Operating the GTA 6 Content Machine (for Claude Code and other coding agents)

You are the operator. The deterministic parts are scripts; the creative parts (picking, writing, directing, critiquing) are yours, guided by the docs named below. Read `docs/CONTEXT.md` once per session before running either flow.

## Ground rules
- Keys live in `.env` (see `.env.example`). Load them with `lib/keys.py` / `lib/env.sh`. Never read `.env` into your context, print a key, or put one in a URL. Run `./machine doctor` first.
- **Never run yt-dlp (or any direct downloader) against YouTube.** YouTube media comes through Apify only (`research/scrapers/yt_download.py`). X and TikTok media come from the URLs the Apify scrapers return.
- **Sourcing:** official Rockstar footage first; raw third-party gameplay captures only with the creator credited and nothing of theirs in frame (captions, watermark, face-cam, music); never another creator's edited video; real-world stills only from Openverse/Wikimedia with licence + credit recorded.
- **Facts:** every claim in a script comes from `FACTS.md` with a source; opinions are attributed ("IGN's reviewer wrote…"). Say "I checked" evidence, never a claim about Rockstar's intent you can't source.
- **Nothing ships without the gauntlet** (`gauntlet/README.md`): evidence pack → specialist critics → judge → `verdict.json`; pass = score ≥ 8 and no hard defects. Measure before you critique (loudness, flash frames, pace, repeats) — the gates are scripts.
- Ask the person to choose at the two decision points: which viral clip (short form) and which idea (long form). Show ~5 strong options, never a long dump.

## Short form — `/short`
1. `./machine short --window day|week|month` → ranked viral clips (`research/viral.py`, README in `research/`).
2. Show the top 5 with views, age, account, why it's viral; the person picks → `./machine short --window … --pick N`.
3. `./machine short make shortform/inbox/<clip>.mp4` → follow `shortform/README.md` (story first: the clip's own payoff carries it; add a component only when it tells the story).
4. Run the gauntlet round; fix; re-round until it passes; hand over the mp4 path.

## Long form — `/long`
1. `./machine long ideas` → aggregated research + idea cards (`research/IDEAS-PROMPT.md` tells you how to write the cards from the aggregate).
2. Show the cards; the person picks → `./machine long pick <idea-id>` scaffolds `films/<slug>/`.
3. Follow `longform/README.md` stage by stage and the skill `.claude/skills/longform-video-direction/` (thesis-first hook, point → breakdown → takeaway, ASL 4–6 s, one clip one use, footage shows the words, VO > clip sound > music, 140–155 wpm).
4. `./machine long status <slug>` shows which stages are done.

## Components
`components/` is the git submodule github.com/echris6/gta-components (126 components; index in `components/components.json`, how-to in `components/README.md`). Search with `./machine components <words>`, prepare one with `./machine components setup <dir>`, render transparent overlays with `--variables {"bg":"none"}`.

## Where things are
See the repo map in `README.md`. Every folder has its own README with commands, inputs/outputs, costs and failure modes. Lessons that became rules: `docs/LEARNINGS.md`.
