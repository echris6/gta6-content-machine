"""Repeat gate: no library shot is used twice in the film unless the reuse is a marked callback.
usage: python3 build/repeats.py [--allow-callback] [--top 15] [--plan build/plan.json]
Reads plan.json "shots" (build.py [--dry]). A clip's key is its library id regardless of `off`; the chunks of one long take
(index.json chunk_of_long_take, consecutive in the same source) collapse to one key; stills are keyed by image path. Two slots
whose source spans overlap in the same file are a hidden repeat (a slot that ran on into the next trailer shot has shown it).
Exit 1 on any key used twice or more (with --allow-callback, extra uses marked callback: True are exempt) and on any
overlap that is not exempt. Writes build/repeats.txt."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plantime import load_plan, footage, label, library_index, HERE, ROOT
args = sys.argv[1:]
ALLOW = "--allow-callback" in args
def opt(name, default): return args[args.index(name) + 1] if name in args else default
TOP = int(opt("--top", 15)); P = load_plan(opt("--plan", None))
idx = library_index()
# long takes: consecutive chunks of one source take share a key
take_of = {}
by_file = {}
for r in idx: by_file.setdefault(r["src"]["file"], []).append(r)
def is_chunk(r): return bool(r.get("chunk_of_long_take") or (r.get("flags") or {}).get("chunk_of_long_take"))
for fl, rs in by_file.items():
    rs.sort(key=lambda r: r["in"]); head = None
    for a, b in zip(rs, rs[1:]):
        if is_chunk(a) and is_chunk(b) and abs(a["out"] - b["in"]) <= 0.02:
            head = head or a["id"]; take_of[a["id"]] = head; take_of[b["id"]] = head
        else: head = None
def key(s):
    if s["kind"] == "still": return "still:" + (os.path.relpath(s["file"], ROOT) if str(s["file"]).startswith(ROOT) else str(s["file"]))
    return take_of.get(s["id"], s["id"])
shots = sorted(footage(P), key=lambda s: s["at"])
uses = {}
for s in shots: uses.setdefault(key(s), []).append(s)
games = {}
for s in shots:
    g = s.get("game") or ("still" if s["kind"] == "still" else "local"); games.setdefault(g, {"refs": 0, "keys": set()})
    games[g]["refs"] += 1; games[g]["keys"].add(key(s))
rep = {k: v for k, v in uses.items() if len(v) >= 2}
def exempt(s): return ALLOW and s.get("callback")
bad_rep = {k: v for k, v in rep.items() if not all(exempt(s) for s in v[1:])}
callbacks = [s for s in shots if s.get("callback")]
# hidden repeats: overlapping source spans in one file under different keys
over = []
per_file = {}
for s in shots:
    if s["kind"] != "still": per_file.setdefault(s["file"], []).append(s)
for fl, ss in per_file.items():
    ss.sort(key=lambda s: s["span"][0])
    for i, a in enumerate(ss):
        for b in ss[i + 1:]:
            if b["span"][0] >= a["span"][1] - 0.02: break
            if (a["ch"], a["k"]) == (b["ch"], b["k"]) or key(a) == key(b): continue
            ov = min(a["span"][1], b["span"][1]) - max(a["span"][0], b["span"][0])
            if ov > 0.02: over.append((a, b, ov))
bad_over = [(a, b, ov) for a, b, ov in over if not exempt(b if b["at"] > a["at"] else a)]
out = []
out.append(f"repeats: {len(shots)} footage refs, {len(uses)} distinct keys ({len(rep)} used twice or more, {sum(len(v) - 1 for v in rep.values())} extra uses); {len(callbacks)} marked callback" + ("" if ALLOW else " (not exempt: pass --allow-callback)"))
out.append("per game: " + "  ".join(f"{g} {d['refs']} refs / {len(d['keys'])} distinct" for g, d in sorted(games.items())))
out.append(f"top {TOP} offenders:")
for k, v in sorted(rep.items(), key=lambda kv: (-len(kv[1]), kv[1][0]["at"]))[:TOP]:
    out.append(f"  {k} {len(v)}x: " + ", ".join(label(s) + ("*" if s.get("callback") else "") for s in v))
if callbacks: out.append("callbacks: " + ", ".join(f"{label(s)} {key(s)}" for s in callbacks))
full = list(out); shown = list(out)
if over:
    lines = [f"  {label(a)} {a['id']} [{a['span'][0]:.2f}-{a['span'][1]:.2f}] x {label(b)} {b['id']} [{b['span'][0]:.2f}-{b['span'][1]:.2f}] overlap {ov:.2f} s in {os.path.basename(a['file'])}"
             for a, b, ov in sorted(over, key=lambda x: -x[2])]
    full += [f"span overlaps under different keys ({len(over)}, largest first):"] + lines
    shown += [f"span overlaps under different keys ({len(over)}, largest first; top {TOP} here, all in build/repeats.txt):"] + lines[:TOP]
ok = not bad_rep and not bad_over
verdict = ("PASS" if ok else "FAIL") + f": {len(bad_rep)} repeated keys ({sum(len(v) - 1 for v in bad_rep.values())} extra uses), {len(bad_over)} span overlaps" + ("" if ok else " not exempt")
print("\n".join(shown + [verdict])); open(os.path.join(HERE, "build/repeats.txt"), "w").write("\n".join(full + [verdict]) + "\n")
sys.exit(0 if ok else 1)
