#!/usr/bin/env python3
"""Fold chapter-group edit lists (build/<base>_<g>.py, one CH["chNN"] block each, written by parallel agents) into
build/<base>.py after the chapters it already holds (usually the hook).
usage: python3 build/merge_groups.py [--base edit] [a b c ...]   (default: every build/<base>_?.py, in name order)
Each group file's text after its header (the `CH = {}` line) is appended, in chapter order, under a `# ===== group g` line;
chapters already present in <base>.py are left alone (the merge refuses a duplicate `CH["chNN"]`). The pre-merge file is
kept as build/<base>.py.pre-merge. Then run the full dry build + the three gates (repeats.py across the whole film)."""
import glob, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
args = sys.argv[1:]
base = "edit"
if "--base" in args: i = args.index("--base"); base = args[i + 1]; del args[i:i + 2]
groups = args or sorted(re.search(rf"{base}_(\w+)\.py$", f).group(1) for f in glob.glob(f"build/{base}_?.py"))
main = open(f"build/{base}.py").read()
have = set(re.findall(r'CH\["(ch\d\d)"\]', main))
open(f"build/{base}.py.pre-merge", "w").write(main)
blocks = []
for g in groups:
    src = open(f"build/{base}_{g}.py").read()
    body = src.split("CH = {}", 1)[1] if "CH = {}" in src else src
    chs = re.findall(r'CH\["(ch\d\d)"\]', body)
    dup = [c for c in chs if c in have]
    if dup: raise SystemExit(f"group {g} redefines {dup}; resolve by hand")
    have |= set(chs); blocks.append((min(chs) if chs else g, g, body.strip("\n")))
blocks.sort()
def _n(b): return len(re.findall(r'CH\[', b))
out = main.rstrip("\n") + "\n\n" + "\n\n".join(f"# ===== group {g} ({_n(b)} chapters)\n{b}" for _, g, b in blocks) + "\n"
open(f"build/{base}.py", "w").write(out)
order = sorted(have)
print(f"merged {groups} -> build/{base}.py: {len(order)} chapters: {' '.join(order)}")
if order:
    last = int(order[-1][2:]); missing = [f"ch{i:02d}" for i in range(last + 1) if f"ch{i:02d}" not in have]
    if missing: print("MISSING:", " ".join(missing))
