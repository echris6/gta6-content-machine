# GTA 6 Content Machine

An agent-operated system that **researches what is working in the GTA niche and turns it into videos**: viral clips into Shorts on a daily, weekly or monthly cadence, and researched ideas into 15–20 minute narrated films. Every video goes through a panel of AI critics and does not ship until it passes.

It is built to be run by a coding agent (Claude Code) with you making the two calls that matter: **which clip** and **which idea**. The scripts do the measurable work (scraping, ranking, cutting, timing, mixing, loudness, gates); the agent does the creative work (picking, writing, directing, critiquing) following the rules in this repo.

```
                      ┌──────────────── RESEARCH (Apify + free sources) ────────────────┐
 X  ·  TikTok  ·  YouTube  ·  Reddit  ·  Rockstar Newswire  ·  Wikimedia / Openverse stills
                      └───────────────┬─────────────────────────────────┬───────────────┘
                                      │                                 │
        SHORT FORM  ./machine short   ▼                                 ▼   ./machine long  LONG FORM
  viral clips in the window, ranked → YOU PICK          niche research → idea cards → YOU PICK
  → perceive → director plan → build 9:16               → brief → facts → script → voice (ElevenLabs)
  → lint → GAUNTLET → Short                             → footage sourcing → edit list → gates
                                                        → render → stems mix → master → GAUNTLET
                      └──────── shared: 126 components · evidence pack · critics ────────┘
```

## What you need

| | Why | Cost seen |
|---|---|---|
| **Apify token** (required) | X search, TikTok search, YouTube media downloads (YouTube blocks direct downloaders; this repo never uses yt-dlp on YouTube) | a few cents per search; $0.05–0.30 per downloaded clip; ≈ $10–15 to source a 20-minute film |
| **ElevenLabs key** (required) | voice-over, Scribe word-level transcripts (captions and VO timing), sound effects and music | ≈ 16k characters for a 20-minute voice-over |
| macOS or Linux, Python 3.9+, ffmpeg 6+ (with `minterpolate`, `zoompan`, `ebur128`, `sidechaincompress`), Node 18+ | rendering and audio | free |
| Claude Code (recommended) | runs the flows end to end with `/short` and `/long` | your plan |

## Quick start

```bash
git clone --recursive https://github.com/echris6/gta6-content-machine
cd gta6-content-machine
pip install -r requirements.txt
./machine setup      # asks for your keys with hidden input, saves them to .env (gitignored), checks they work
./machine doctor     # checks python, ffmpeg filters, node, modules, keys, entry points
```

Then, in Claude Code from the repo folder: **`/short week`** or **`/long`**. Or run the steps yourself:

### Short form: find what's viral, make the Short

```bash
./machine short --window day          # or week / month: viral GTA 6 clips posted in that window, ranked
./machine short --window week --pick 3   # download clip #3 into shortform/inbox/
./machine short make shortform/inbox/<clip>.mp4   # perceive → plan → build 9:16 → lint → evidence pack
```

Ranking uses views per hour since posting, engagement rate, the outlier ratio against the account's normal reach, and how raw the upload is (a clean 16:9 original beats a repost with caption bars). The same clip found on several platforms is merged. Cadence: `day` for a daily Short from the last 24 h, `week` for the best of the week, `month` for a "best of" compilation. Details: [`shortform/README.md`](shortform/README.md), [`research/README.md`](research/README.md).

### Long form: research → pick an idea → build the film

```bash
./machine long ideas                  # YouTube outliers, X arguments, Reddit top posts, official news → idea cards
./machine long pick <idea-id>         # scaffolds films/<slug>/ with the brief filled from the idea
./machine long status <slug>          # which of the 12 stages are done
```

Each idea card has a title, a one-sentence thesis hook, the angle and format, the **evidence** that the topic pulls views (the top videos and posts with numbers), a footage plan, the facts to source, a runtime estimate and the risk. After you pick, the film is built in code stage by stage: brief → facts → script → voice → footage library and sentence-by-sentence sourcing → edit list → dry gates → render → stems mix → master → gauntlet. Details: [`longform/README.md`](longform/README.md).

### Components

```bash
./machine components wheel            # search the 126 components
./machine components setup components/38-spin-wheel/long-form
cd components/components/38-spin-wheel/long-form && npx --yes hyperframes@0.9.72 render . -o out.mp4
```

`components/` is the [gta-components](https://github.com/echris6/gta-components) library as a submodule: 76 long-form components (each 16:9 and 9:16) plus 50 Shorts-only ones, rebuilt from what the top GTA channels put on screen. The short-form builder also ships its own 5 presets (hook, captions, police, timeskip, banner) in `shortform/components/`. Each is one HTML file (HyperFrames + GSAP, Three.js where it helps), so the agent can change the words, numbers, colours, timing and footage.

## The gauntlet (why the output is good)

Nothing ships on the builder's word. Each round:

1. **Evidence pack** (script, no opinions): frames every 0.5 s, flip sheets, cut list, word-level transcript, loudness curve, flash/black-frame scan, pace and repeat stats.
2. **Specialist critics** read the evidence and the video independently: story, motion/craft, tech/audio (long form adds **footage match**: does the picture show what the voice says, within ±0.25 s).
3. **A judge** merges them into `verdict.json`: a score out of 10, sub-scores, **hard defects** (any one caps the score at 6) and the top fixes with timestamps.
4. The builder fixes exactly those, renders the next round, repeat. **Pass = score ≥ 8 with no hard defects.**

Mechanical gates run before any critic: one clip one use (`repeats.py`), cut pace (`pace.py`: average shot 4–6 s, nothing under 2 s), every shot has the words it shows (`shotlist.py`), loudness per bus (`levels.py`: music 16–20 dB under the voice), orphan frames (`clipcheck.py`, `flashscan.py`). Details: [`gauntlet/README.md`](gauntlet/README.md).

## Repo map

| Path | What it is |
|---|---|
| `machine` | the CLI for both flows |
| `CLAUDE.md`, `.claude/commands/` | how a coding agent operates the machine; `/short`, `/long`, `/setup` |
| `.claude/skills/longform-video-direction/` | the long-form direction skill: seven rules with numbers, templates, self-check, a cut list that grows with every review |
| `research/` | scrapers (X, TikTok, YouTube, Reddit, stills), the viral finder, the idea generator, query lists, synthetic samples |
| `shortform/` | clip → Short pipeline: perception, director plan, build, lint, audio, examples |
| `longform/` | the film-in-code template, `new_film.py`, the build/gate/mix/master toolchain, worked examples |
| `footage/` | the footage library: split, tag, merge, search, ingest credited captures, licence-free stills |
| `gauntlet/` | the critic loop: evidence pack, critic and judge prompts, verdict schema, worked round histories |
| `components/` | submodule: [gta-components](https://github.com/echris6/gta-components), 126 components |
| `shortform/examples/`, `longform/examples/` | worked examples (text only: plans, verdicts, a real 20-minute film's edit list) |
| `docs/` | [`CONTEXT.md`](docs/CONTEXT.md) (the whole system in one file), [`LEARNINGS.md`](docs/LEARNINGS.md) |
| `lib/` | key loading (`keys.py`, `env.sh`) |

## Rules the machine follows

- **Keys** stay in your `.env`, are sent only as HTTP headers and are never printed or committed.
- **Footage:** official Rockstar footage first; raw gameplay captures by other players only credited and with nothing of theirs in frame (captions, watermark, face-cam, music); never another creator's edited video. No footage, trailer frames or licensed music are in this repo; you download your own.
- **Facts:** every claim in a script has a source in `FACTS.md`; opinions are attributed.
- **Sound:** voice first, game sound 8–12 dB under it, music 16–20 dB under while speaking; masters at −14 LUFS / −1.5 dBTP.

## Status

Honest labels are used in every README: **[built]** runs today, **[partial]** runs with known gaps, **[planned]** designed but not built. The short-form pipeline has produced Shorts that passed the gauntlet at 8/10; the long-form toolchain built a 20-minute three-game comparison film and a 15-second real-vs-game cold open. The cadence scheduler (posting on a timer) and a UI are planned.

Unofficial fan tooling. Grand Theft Auto and Rockstar Games are trademarks of Take-Two Interactive; this project is not affiliated with them. MIT licence.
