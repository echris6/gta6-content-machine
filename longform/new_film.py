#!/usr/bin/env python3
"""Scaffold films/<slug>/ from longform/template/ for a picked idea card.
usage: python3 longform/new_film.py <idea-id> --ideas research/out/ideas-<date>.json [--name <slug>] [--dest films]
Copies the template (build tools, kit, ported objects, CRITIC.md, templates/), writes IDEA.json (the card), meta.json,
package.json, and BRIEF.md prefilled with the card (thesis = hook_line) as a DRAFT: the agent finishes it from
templates/BRIEF.md + the skill before any script. Refuses to overwrite an existing folder."""
import argparse, json, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; T = ROOT / "longform/template"
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("idea"); ap.add_argument("--ideas", required=True); ap.add_argument("--name"); ap.add_argument("--dest", default="films")
a = ap.parse_args()
D = json.load(open(a.ideas)); card = next((c for c in D["ideas"] if c["id"] == a.idea), None)
if not card: sys.exit(f"{a.idea} not in {a.ideas}: " + ", ".join(c["id"] for c in D["ideas"]))
slug = a.name or re.sub(r"[^a-z0-9]+", "-", card["title"].lower().replace("draft:", "")).strip("-")[:48]
dest = Path(a.dest); dest = (dest if dest.is_absolute() else ROOT / dest) / slug
if dest.exists(): sys.exit(f"{dest} exists")
shutil.copytree(T, dest, ignore=shutil.ignore_patterns("__pycache__", "plan_sample.json", "shotlist_sample.md", "levels_sample.md", "mix_sample.wav", "stems_sample", "*.mp3", "*.wav", "footage", "repeats.txt", "pace.txt"))
for sub in ("assets/footage", "assets/vo", "assets/music", "assets/sfx", "assets/stills", "renders", "rounds"): (dest / sub).mkdir(parents=True, exist_ok=True)
(dest / "IDEA.json").write_text(json.dumps(card, indent=1))
(dest / "meta.json").write_text(json.dumps({"id": slug, "name": slug, "createdAt": D.get("generated", "")}, indent=1))
pk = json.loads((T / "package.json").read_text()); pk["name"] = slug; (dest / "package.json").write_text(json.dumps(pk, indent=2))
ev = "\n".join(f"- {e.get('src', '')}: {e.get('title')} ({e.get('views') or e.get('score')} {'views' if e.get('views') else 'score'}) {e.get('url', '')}" for e in card.get("evidence", []))
brief = (T / "templates/BRIEF.md").read_text()
brief = brief.replace("{{TITLE}}", card["title"]).replace("{{THESIS}}", card["hook_line"]).replace("{{ANGLE}}", card.get("angle", "")) \
             .replace("{{FORMAT}}", card.get("format", "")).replace("{{RUNTIME}}", card.get("est_runtime", "")).replace("{{EVIDENCE}}", ev) \
             .replace("{{FOOTAGE}}", json.dumps(card.get("footage_plan", {}))).replace("{{FACTS}}", "\n".join(f"- {f}" for f in card.get("facts_to_source", []))).replace("{{RISK}}", card.get("risk", ""))
(dest / "BRIEF.md").write_text(brief)
c = (dest / "CRITIC.md").read_text().replace("{{TITLE}}", card["title"]).replace("{{THESIS}}", card["hook_line"]).replace("{{RUNTIME}}", card.get("est_runtime", "")).replace("{{REFERENCES}}", "the evidence videos in BRIEF.md")
(dest / "CRITIC.md").write_text(c)
print(f"scaffolded {dest.relative_to(ROOT) if str(dest).startswith(str(ROOT)) else dest}  (idea {card['id']}: {card['title']})")
print("next: finish BRIEF.md (templates/BRIEF.md + .claude/skills/longform-video-direction), then FACTS.md, SCRIPT.md: see longform/README.md")
