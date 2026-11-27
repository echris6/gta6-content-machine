# shortform/examples/

The five Shorts that passed the gauntlet at 8/10, as text only (no video, no audio, no source transcripts):
- `<id>/plan.json`: the final edit plan (`speed-scooter/plan.r14.json` is the worked example `PLAN.md` points to).
- `<id>/rNN/`: per round `BRIEF.md`, `rule-check.md`, `spec-{story,captions,tech}.md`, `CHANGES.md`, `verdict.json`, `critique.md`, plan snapshots.
- `<id>/timing.log`: wall-clock times of each step (director, build, specialists, fixer, judge).
- `speed-scooter/CRITIC.original.md`: the single-critic brief used before the 3-specialist split.

These plans cannot be rebuilt from the repo (the source clips and their transcripts are not shipped). They are reference material for the director and fixer agents.

`synthetic/` is a made-up plan + made-up Scribe-shaped transcript for an offline lint test:
`python3 shortform/build.py shortform/examples/synthetic/plan.json --lint-only` → 0 errors, 2 `cut_mid_word` warnings (by design). It writes `synthetic/se/`; delete it afterwards.
