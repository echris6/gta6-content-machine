#!/usr/bin/env python3
"""shortedit builder: an edit plan (JSON) -> a finished 9:16 Short.

usage: python3 shortform/build.py EDIT/plan.json [--out PATH] [--workers N] [--lint-only] [--evidence DIR]

Order (parallel where nothing depends): captions words -> {captions + hook renders, the mix} start at once; the base layout;
replace components in dependency waves (each wave's plates cut from the composite so far); finish + overlays + mix."""
import argparse, json, os, sys, time
import concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from se.plan import Plan
from se import video, captions, audio, comps, assemble, lint


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("--out"); ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--lint-only", action="store_true", help="run the plan rules and stop")
    ap.add_argument("--evidence", help="also build the critic evidence pack into this dir (shortform/critic/evidence.py)")
    a = ap.parse_args()
    t0 = time.time()
    def log(m): print(f"[{time.time() - t0:6.1f}s] {m}", flush=True)
    plan = Plan(a.plan)
    flags = {}   # the clip reader's streamer/NPC call per word (mouth motion + diarisation); captions.npc rules override it
    for src in plan.p["sources"]:
        dos = plan.dossier(src)
        for w in ((dos or {}).get("speakers") or {}).get("words", []):
            if w.get("is_streamer") is False: flags[(src, round(w["t"], 3))] = False
    words = captions.build_words(plan, flags or None)
    bl = captions.bleeps(plan)
    pay = [w for w in words if w.get("pay")]
    if pay: plan.anchors["payoff"] = pay[0]["ignite"]
    json.dump({**plan.summary(), "words": words, "bleeps": bl}, open(plan.w("timeline.json"), "w"), indent=1)
    log(f"plan: {plan.total_frames} frames ({plan.total:.3f} s), {len(words)} caption words, {len(bl)} bleeps")
    jobs = comps.resolve(plan, {"words": words})
    dossiers = {k: plan.dossier(k) for k in plan.p.get("dossiers", {}) if plan.dossier(k)}
    E, W = lint.plan_rules(plan, words, jobs, dossiers)
    lint.report(plan.w("lint_plan"), E, W)
    log(f"plan rules: {len(E)} errors, {len(W)} warnings (se/lint_plan.md)")
    if a.lint_only:
        print(open(plan.w("lint_plan.md")).read()); return
    ex = cf.ThreadPoolExecutor(8)
    renders = {}
    # overlays + mix don't depend on the picture: start them now
    futs = {}
    for j in jobs:
        if j["kind"] == "overlay":
            d, key = comps.prepare(plan, j)
            futs[j["name"]] = ex.submit(comps.render, plan, j, d, key, a.workers + (1 if j["use"] == "captions" else 0), log)
    fmix = ex.submit(audio.build_mix, plan, bl, log)
    video.build_base(plan, log)
    composite = plan.w("layout0.mp4")
    for wi, wave in enumerate(comps.waves(jobs)):
        prepared = [(j, *comps.prepare(plan, j, composite)) for j in wave]
        rf = {j["name"]: ex.submit(comps.render, plan, j, d, key, a.workers, log) for j, d, key in prepared}
        for n, f in rf.items(): renders[n] = f.result()
        composite = assemble.splice(plan, composite, wave, renders, plan.w(f"layout{wi + 1}.mp4"))
        log(f"wave {wi + 1}: {', '.join(j['name'] for j in wave)} spliced")
    overlays = []
    for j in jobs:
        if j["kind"] == "overlay":
            overlays.append({"file": futs[j["name"]].result(), "at": j.get("at", 0), "trim_start": j.get("trim_start", 0)})
    mix = fmix.result()
    out = a.out or plan.path_of(plan.p.get("out", os.path.join(plan.p.get("work", "se"), "out.mp4")))
    assemble.finish(plan, composite, overlays, mix, out)
    ev = None
    if a.evidence:
        import subprocess
        ev = os.path.abspath(a.evidence)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "critic", "evidence.py"), out, ev], check=True)
        log(f"evidence pack: {ev}")
    E2, W2 = lint.output_rules(plan, out, ev)
    lint.report(plan.w("lint_out"), E2, W2)
    log(f"output rules: {len(E2)} errors, {len(W2)} warnings (se/lint_out.md)")
    log(f"done: {out}")


if __name__ == "__main__":
    main()
