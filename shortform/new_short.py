#!/usr/bin/env python3
"""Turn one raw clip into a 9:16 Short: set up the edit folder, perceive, then (once a plan exists) build + lint +
evidence + stage the critic round. A thin wrapper over perceive.py, build.py and round.py; the LLM steps (director,
3 specialist critics, fixer, judge) are Claude Code agents run with the prompts in shortform/RUNBOOK.md.

usage:
  python3 shortform/new_short.py CLIP.mp4 [--id NAME] [--streamer HANDLE] [--layout auto|stacked|full] [--round N]
  python3 shortform/new_short.py --id NAME --build [--round N]      # after the director wrote plan.json

Stage 1 (no plan.json yet): copies CLIP to shortform/edits/<id>/src/clip.mp4, runs perceive.py (needs
ELEVENLABS_API_KEY for the Scribe transcript, numpy/opencv/scipy/pillow), and prints the director prompt.
Stage 2 (plan.json exists): build.py --lint-only (stops on errors), full build with the evidence pack, round.py,
then prints the critic-round prompts. Pass = judge score >= 8 with no hard defects (shortform/CRITIC.md).

--layout: `stacked` (facecam over gameplay, the only layout the builder renders today) is what `auto` picks.
`full` (gameplay only, no facecam band) is [planned]: the builder has no full-frame layout yet."""
import argparse, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PY = sys.executable


def sh(*cmd):
    print("$", " ".join(os.path.relpath(c, ROOT) if os.path.isabs(c) else c for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode: sys.exit(f"step failed ({r.returncode})")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n", 2)[2])
    ap.add_argument("clip", nargs="?", help="raw clip (e.g. shortform/inbox/x-....mp4)")
    ap.add_argument("--id", help="edit id (folder name under shortform/edits/); default: the clip's file name")
    ap.add_argument("--streamer", help="streamer handle: caches the facecam layout in shortform/layouts/<handle>.json")
    ap.add_argument("--layout", choices=["auto", "stacked", "full"], default="auto")
    ap.add_argument("--build", action="store_true", help="skip perceive; build the existing plan.json")
    ap.add_argument("--round", type=int, default=1, help="round number to stage (default 1)")
    a = ap.parse_args()
    if a.layout == "full": sys.exit("--layout full is [planned]: the builder renders the stacked layout only (see shortform/README.md)")
    if not a.clip and not a.id: ap.error("give a clip, or --id of an existing edit")
    eid = a.id or re.sub(r"[^a-z0-9-]+", "-", os.path.splitext(os.path.basename(a.clip))[0].lower()).strip("-")
    E = os.path.join(HERE, "edits", eid); plan = os.path.join(E, "plan.json")
    if not a.build and a.clip:
        os.makedirs(os.path.join(E, "src"), exist_ok=True)
        dst = os.path.join(E, "src", "clip.mp4")
        if not os.path.exists(dst): shutil.copyfile(a.clip, dst)
        dos = os.path.join(E, "dossier", "clip")
        if not os.path.isfile(os.path.join(dos, "dossier.json")):
            sh(PY, os.path.join(HERE, "perceive.py"), dst, dos, *(["--streamer", a.streamer] if a.streamer else []))
        # the plan's transcript path: perceive saves the Scribe response next to the dossier
        if os.path.isfile(os.path.join(dos, "scribe.json")) and not os.path.exists(os.path.join(E, "src", "clip.scribe.json")):
            shutil.copyfile(os.path.join(dos, "scribe.json"), os.path.join(E, "src", "clip.scribe.json"))
    rel = os.path.relpath(E, ROOT)
    if not os.path.isfile(plan):
        print(f"""
perceived. Next is the DIRECTOR (a Claude Code agent). Prompt:

  You are the director for a new Short. Read shortform/PLAN.md and follow it exactly. Edit folder: {rel}/.
  Sources: clip = {rel}/src/clip.mp4 (transcript {rel}/src/clip.scribe.json). Dossier: {rel}/dossier/clip/dossier.json
  and its contact sheets in {rel}/dossier/clip/sheets/ (look at them). The worked example is
  shortform/examples/speed-scooter/plan.r14.json. Write {rel}/plan.json, including `brief` and `dossiers`.
  Run `python3 shortform/build.py {rel}/plan.json --lint-only`, fix every error, and reply with the 5-line rationale.
  Don't read .env or any key file.

then: python3 shortform/new_short.py --id {eid} --build""")
        return
    sh(PY, os.path.join(HERE, "build.py"), plan, "--lint-only")
    if not open(os.path.join(E, "se", "lint_plan.md")).readline().startswith("# Rule check: 0 errors"):
        sys.exit(f"plan rule errors: fix {rel}/plan.json (see {rel}/se/lint_plan.md) and rerun")
    shutil.rmtree(os.path.join(E, "se", "evidence"), ignore_errors=True)
    sh(PY, os.path.join(HERE, "build.py"), plan, "--evidence", os.path.join(E, "se", "evidence"))
    sh(PY, os.path.join(HERE, "round.py"), plan, str(a.round))
    R = f"{rel}/rounds/r{a.round:02d}"
    print(f"""
built {rel}/se/out.mp4 and staged {R}/ (short.mp4, evidence/, BRIEF.md, rule-check.md).

CRITIC ROUND (Claude Code agents; prompts verbatim in shortform/RUNBOOK.md):
  1. three fresh specialists IN PARALLEL, roles story / captions / tech, each writes {R}/spec-<role>.md
  2. fixer agent edits {rel}/plan.json, writes {R}/CHANGES.md; then rebuild + stage the next round:
       python3 shortform/new_short.py --id {eid} --build --round {a.round + 1}
  3. judge agent on the new round writes verdict.json + critique.md
     verdict.json = {{"score", "subscores": {{hook, story_pacing, graphics, captions, layout_footage, audio}}, "defects": [{{t, what}}], "top_fixes", "pass"}}
     pass = score >= 8 and no defects. Stop after round 2 on taste-only failures; deliver se/out.mp4.""")


if __name__ == "__main__":
    main()
