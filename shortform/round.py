#!/usr/bin/env python3
"""Stage a critic round: EDIT/rounds/rNN/ with short.mp4, evidence/, BRIEF.md and rule-check.md.

usage: python3 shortform/round.py EDIT/plan.json NN
Needs a build with --evidence (EDIT/se/out.mp4 + EDIT/se/evidence)."""
import json, os, shutil, sys

plan_path, nn = sys.argv[1], int(sys.argv[2])
P = json.load(open(plan_path)); d = os.path.dirname(os.path.abspath(plan_path)); work = os.path.join(d, P.get("work", "se"))
r = os.path.join(d, "rounds", f"r{nn:02d}"); os.makedirs(r, exist_ok=True)
shutil.copyfile(os.path.join(d, P.get("out", "se/out.mp4")), os.path.join(r, "short.mp4"))
ev = os.path.join(work, "evidence")
if os.path.isdir(os.path.join(r, "evidence")): shutil.rmtree(os.path.join(r, "evidence"))
shutil.copytree(ev, os.path.join(r, "evidence"))
src = "\n".join(f"- `{os.path.relpath(os.path.join(d, v['file']), r)}` (transcript `{os.path.relpath(os.path.join(d, v['transcript']), r)}`)"
                for v in P["sources"].values())
open(os.path.join(r, "BRIEF.md"), "w").write(f"# {P['id']}\n\n{P.get('brief', 'A gaming-livestream clip edited into a Short.')}\n\nSources (context only):\n{src}\n")
rc = []
for f in ("lint_plan.md", "lint_out.md"):
    p = os.path.join(work, f)
    if os.path.isfile(p): rc.append(open(p).read().replace("# Rule check", "## " + ("Plan rules" if "plan" in f else "Output rules")))
open(os.path.join(r, "rule-check.md"), "w").write("# Rule check (mechanical)\n\n" + "\n".join(rc))
print(r)
