"""Pace gate: per chapter the slot count, ASL (mean footage-slot hold; a split is one slot; lineage/board slots are listed but
not averaged), median, min, slots under --min-hold (designed split wipes exempt), the longest plain-shot hold, under-filled
slots (the cut clip is shorter than its slot: the render freezes on its last frame), and film totals.
usage: python3 build/pace.py [--asl-min 4.0] [--min-hold 2.0] [--short-max 1] [--long-max 8.0] [--fill-min 0.9] [--hook-asl 3.0] [--plan build/plan.json]
Fails on: chapter ASL under --asl-min (ch00 under --hook-asl), more than --short-max short slots in a chapter, a plain shot
held over --long-max (stills, splits and boards exempt), any fill under --fill-min. Writes build/pace.txt."""
import os, sys, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plantime import load_plan, slots, HERE
args = sys.argv[1:]
def opt(name, default): return type(default)(args[args.index(name) + 1]) if name in args else default
ASL_MIN = opt("--asl-min", 4.0); MIN_HOLD = opt("--min-hold", 2.0); SHORT_MAX = opt("--short-max", 1); LONG_MAX = opt("--long-max", 8.0)
FILL_MIN = opt("--fill-min", 0.9); HOOK_ASL = opt("--hook-asl", 3.0); P = load_plan(opt("--plan", "") or None)
OV = 0.05   # every slot carries a 0.05 s overlap under the next shot; the designed hold is dur - 0.05
S = slots(P); out = []; fails = 0; all_holds = []; all_short = 0; all_long = 0; all_under = 0; nboards = 0
for C in P["chapters"]:
    ch = C["id"]; sl = [(k, v) for k, v in S.items() if k[0] == ch]
    boards = [s for s in P["shots"] if s["ch"] == ch and s["kind"] in ("lineage", "board")]; nboards += len(boards)
    holds = [round(v[0]["dur"] - OV, 3) for k, v in sl]; all_holds += holds
    if not holds: out.append(f"{ch}: no footage slots"); continue
    short = [(k, h) for (k, v), h in zip(sl, holds) if h < MIN_HOLD and v[0]["kind"] not in ("split2", "split3")]
    plain = [((k, v), h) for (k, v), h in zip(sl, holds) if v[0]["kind"] == "shot"]
    longest = max(plain, key=lambda x: x[1]) if plain else None
    too_long = [(k, h) for (k, v), h in plain if h > LONG_MAX]
    under = [(k, c) for k, v in sl for c in v if c.get("fill") is not None and c["fill"] < FILL_MIN]
    asl = statistics.mean(holds); med = statistics.median(holds); lim = HOOK_ASL if ch == P["chapters"][0]["id"] else ASL_MIN   # the first chapter is the hook
    why = []
    if asl < lim: why.append(f"ASL {asl:.2f} < {lim}")
    if len(short) > SHORT_MAX: why.append(f"{len(short)} slots under {MIN_HOLD} s (max {SHORT_MAX}): " + ", ".join(f"s{k[1]:02d} {h:.2f}" for k, h in short))
    if too_long: why.append(f"held over {LONG_MAX} s: " + ", ".join(f"s{k[1]:02d} {h:.1f}" for k, h in too_long))
    if under: why.append(f"underfilled (<{FILL_MIN}): " + ", ".join(f"s{k[1]:02d} {c['id']} {c['fill']:.2f}" for k, c in under))
    all_short += len(short); all_long += len(too_long); all_under += len(under); fails += bool(why)
    out.append(f"{ch}: slots {len(sl):2d}" + (f" (+{len(boards)} board)" if boards else "") + f"  ASL {asl:5.2f}  med {med:5.2f}  min {min(holds):5.2f}  short {len(short):2d}  longest" +
               (f" s{longest[0][0][1]:02d} {longest[1]:5.2f}" if longest else "   -   ") + f"  under {len(under)}  " + ("PASS" if not why else "FAIL: " + "; ".join(why)))
out.append(f"film: {len(S)} footage slots (+{nboards} board), ASL {statistics.mean(all_holds):.2f} s, median {statistics.median(all_holds):.2f} s, min {min(all_holds):.2f} s, {all_short} short, {all_long} over {LONG_MAX} s, {all_under} underfilled; {fails} of {len(P['chapters'])} chapters fail")
txt = "\n".join(out); print(txt); open(os.path.join(HERE, "build/pace.txt"), "w").write(txt + "\n")
sys.exit(1 if fails else 0)
