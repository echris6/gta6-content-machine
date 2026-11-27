# Shorts runbook: a raw clip to a reviewed Short (target 15 minutes; measured 42–69 minutes in calibration)

Tools (all `python3`, run from the repo root; `shortform/new_short.py` chains steps 1 and 3 for you):
- `shortform/perceive.py`: the clip reader (dossier).
- `shortform/build.py`: the builder, with its rule check.
- `shortform/round.py`: stages a critic round (`shortform/stage.sh ID NN` = build + evidence + stage).
- Docs: `shortform/PLAN.md` (director), `shortform/CRITIC.md` (critics).

LLM steps are Agent calls made from Claude Code. The Workflow tool is used only if the user has opted in.

| # | Step | Time |
|---|---|---|
| 0 | Source: `research/viral.py --window day|week|month`, then `--pick N` downloads the raw variant into `shortform/inbox/` | ~1 min |
| 1 | Read every source: `perceive.py shortform/edits/<id>/src/<name>.mp4 shortform/edits/<id>/dossier/<name> --streamer <handle>`, in parallel | ~1.5 min |
| 2 | Director agent writes `plan.json` | ~3 min |
| 3 | `build.py shortform/edits/<id>/plan.json --evidence shortform/edits/<id>/se/evidence` | ~1–1.5 min |
| 4 | `round.py shortform/edits/<id>/plan.json 1`, then 3 specialist agents in parallel | ~3–4 min |
| 5 | Fixer agent edits `plan.json`; rebuild (cached renders); `round.py ... 2` | ~2–3 min |
| 6 | Judge agent on round 2. Pass is 8+ with no defects; otherwise repeat 5–6 once | ~2–3 min |

## Prompts

**Director (step 2)**
> You are the director for a new Short. Read `shortform/PLAN.md` and follow it exactly. Edit folder: `shortform/edits/<id>/`. Sources: `<list>`. Dossiers: `shortform/edits/<id>/dossier/<name>/dossier.json` and their contact sheets (look at them). The worked example is `shortform/examples/speed-scooter/plan.r14.json`. Write `shortform/edits/<id>/plan.json`, including `brief` (one neutral sentence on what the clip is, for the critics) and `dossiers`. Run the `--lint-only` check, fix every error, and reply with the 5-line rationale. Don't read `.env` or any key file. Aim to finish in under 4 minutes.

**Specialists (step 4).** Three in parallel; role is story, captions or tech:
> You are a fresh, independent critic in SPECIALIST MODE, role: **<role>**. Follow `shortform/CRITIC.md` (read it first), including its do-not-read list. Round folder: `shortform/edits/<id>/rounds/rNN/` (short.mp4, evidence/, BRIEF.md, rule-check.md). Start from the evidence pack. Write `rounds/rNN/spec-<role>.md`. Aim to finish in under 4 minutes. Final reply: sub-scores, defects, top 3 findings with timestamps.

**Fixer (step 5)**
> You are the fixer. Read `shortform/PLAN.md`, then `shortform/edits/<id>/plan.json`, the three `rounds/rNN/spec-*.md` and `rounds/rNN/rule-check.md`.
> - Edit `plan.json` to fix every defect and the findings that make the story, captions or sound better.
> - Skip a finding when it is a source limit (e.g. the face leaves the source cam window) or contradicts PLAN.md, and say why.
> - Check source timings against the transcripts and dossiers before changing a cut.
> - Run `--lint-only` and fix every error.
> - Write `rounds/rNN/CHANGES.md`: what changed, with output timestamps, and what was not changed and why.
> - Reply with the change list. Aim to finish in under 3 minutes.

**Judge (step 6).** On the new round, with the previous round's specs and CHANGES.md copied in:
> You are a fresh, independent critic acting as the JUDGE. Follow `shortform/CRITIC.md` (Judge and Scoring sections). Round folder: `shortform/edits/<id>/rounds/rNN/`.
> - The spec files describe the previous round, and CHANGES.md lists what changed. Judge the changed spots yourself from this round's evidence; don't take CHANGES.md's word for it.
> - Spot-check at least two specialist claims.
> - Write verdict.json and critique.md. Final reply: the verdict JSON.

## Rules of thumb
- One fix round usually settles it. If round 2 still fails on taste rather than defects, deliver it with the judge's notes rather than looping.
- User feedback becomes a rule:
  - a mechanical one goes in `se/lint.py`;
  - a taste one goes in PLAN.md.
  - Never fix the same complaint twice.
