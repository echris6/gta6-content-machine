"""The rule check: every rule here came from a review finding or a user note on a real edit (speed-scooter r04-r14).
Errors must be fixed before delivery; warnings go to the critics as known weak spots.

plan rules (before rendering)          output rules (after rendering)
  caption_flash  word on screen < 4 frames   loudness       -14 +-1 LUFS, true peak <= -1 dBTP
  caption_fragment lone number/filler word   flash_frame    single-frame luma spikes (evidence pack)
  under_title    a caption under the hook    music_level    music 10-18 dB under the speech per cue (13-15 ideal);
  cut_mid_word   a cut inside a spoken word                 inaudible (> 20 dB under) or loud (< 8 dB under) fails
  hit_sync       a jolt with no hit SFX within 0.1 s (and vice versa)
  cue_linger     a mood cue running > 0.6 s past a segment boundary
  length         18-60 s
  hook_frame0    the hook overlay not already showing on frame 0
  screen_effect  a game screen effect (dossier) in a used span with no `fix`"""
import json, os, re, subprocess

IMPACT_SFX = ("thud", "impact", "punch", "body", "crash", "hit", "boom", "drop")


def _words_in(plan, src, a, b):
    return [w for w in plan.transcript(src)["words"] if w.get("type", "word") == "word" and w["start"] < b and w["end"] > a]


def plan_rules(plan, words, jobs, dossiers=None):
    E, W = [], []
    F = plan.fps
    # captions
    for i, w in enumerate(words):
        if w.get("pay"): continue
        n = round((w["off"] - w["t"]) * F)
        if n < 4: W.append({"rule": "caption_flash", "t": w["t"], "msg": f'"{w["w"]}" is on screen {n} frames (< 4): hold it longer or merge it'})
        prev_gap = w["t"] - (words[i - 1]["off"] if i else 0); next_gap = (words[i + 1]["t"] - w["off"]) if i + 1 < len(words) else 9
        bare = w["w"].rstrip(".,!?-")
        if prev_gap > 0.45 and next_gap > 0.45 and (re.fullmatch(r"[0-9,]+|ONE|TWO|THREE|FOUR|FIVE", bare) or len(bare) <= 2):
            W.append({"rule": "caption_fragment", "t": w["t"], "msg": f'"{w["w"]}" stands alone: drop it or caption its context'})
    hook = next((j for j in jobs if j["use"] == "hook"), None)
    if hook:
        tm = hook["se"].get("timing", {}); out = tm.get("out", 1.8); clear = out - hook["trim_start"] + 0.28
        early = [w for w in words if w["t"] < clear]
        if early: E.append({"rule": "under_title", "t": early[0]["t"], "msg": f'caption "{early[0]["w"]}" at {early[0]["t"]} s while the title is still up (clears ~{clear:.2f} s): raise captions.hook_end'})
        if hook["trim_start"] < 0.4: W.append({"rule": "hook_frame0", "t": 0, "msg": "hook trim_start < 0.4: frame 0 may not show the title yet"})
    else:
        W.append({"rule": "hook_frame0", "t": 0, "msg": "no hook title component"})
    # cuts inside words
    segs = plan.segs
    for qi, s in enumerate(segs):
        if s["_kind"] == "hold": continue
        prv = segs[qi - 1] if qi else None; nxt = segs[qi + 1] if qi + 1 < len(segs) else None
        cont_in = prv is not None and prv["_kind"] == "normal" and prv["src"] == s["src"] and abs(prv["out"] - s["in"]) < 0.02 and "game_in" not in prv
        cont_out = s["_kind"] == "normal" and nxt is not None and nxt["src"] == s["src"] and nxt["_kind"] != "hold" and abs(nxt["in"] - s["out"]) < 0.02
        ends = ([] if cont_in else [("in", s["in"])]) + ([("out", s["out"])] if s["_kind"] == "normal" and not cont_out else [])
        for side, x in ends:
            for w in _words_in(plan, s["src"], x - 0.001, x + 0.001):
                if w["start"] + 0.03 < x < w["end"] - 0.03:
                    W.append({"rule": "cut_mid_word", "t": round(plan.start[s["id"]] + (0 if side == "in" else s["_n"] / F), 3),
                              "msg": f'{s["id"]} {side} {x} cuts "{w["text"]}" ({w["start"]}-{w["end"]})'})
    # impact sync: every jolt has an impact SFX within 0.1 s, and every impact SFX lands on a jolt / hit / cut
    sfx = [(n, plan.t(t)) for n, t, _ in plan.p.get("audio", {}).get("sfx", [])]
    jolts = []
    for s in plan.segs:
        for d in s.get("fx", []):
            if d["do"] == "jolt": jolts.append((s["id"], plan.start[s["id"]] + d["at"]))
    for sid, t in jolts:
        if not any(abs(t - st) <= 0.1 for n, st in sfx if n.startswith(IMPACT_SFX)):
            W.append({"rule": "hit_sync", "t": round(t, 3), "msg": f"jolt in {sid} at {t:.2f} s has no impact SFX within 0.1 s"})
    anchors = [t for _, t in jolts] + ([plan.hit] if plan.hit else []) + [plan.start[s["id"]] for s in plan.segs]
    for n, st in sfx:
        if n.startswith(("thud", "punch", "body", "crash")) and not any(abs(st - a) <= 0.12 for a in anchors):
            W.append({"rule": "hit_sync", "t": round(st, 3), "msg": f'SFX "{n}" at {st:.2f} s lands on no visual hit (jolt/cut/slow-mo) within 0.12 s'})
    # music cues end with their beat
    bounds = sorted(set([plan.start[s["id"]] for s in plan.segs] + [plan.total] + [t for _, t in jolts] + ([plan.hit] if plan.hit else [])
                        + [plan.t(v) for v in plan.p.get("events", {}).values()]))   # a cue may end on a story event (the fall, the hit)
    for c in plan.p.get("audio", {}).get("music", []):
        e = plan.t(c["to"])
        lag = min((e - b for b in bounds if b <= e + 0.05), default=9)
        if lag > 0.6: W.append({"rule": "cue_linger", "t": round(e, 3), "msg": f'music "{c["cue"]}" ends {lag:.2f} s after the nearest segment boundary: end it with its beat'})
    # a look that changes in one frame across a cut that continues the same game shot reads as a "grade pop"
    def game_span(s):
        if s["_kind"] == "normal": a = s.get("game_in", s["in"]); return a, a + s["_n"] / F
        return None
    def looks(s):
        return sorted(json.dumps({k: v for k, v in d.items() if k not in ("at", "from", "to")}, sort_keys=True)
                      for d in s.get("fx", []) if d["do"] in ("grade", "fix") and d.get("band", "game") in ("game", "both"))
    for a_, b_ in zip(plan.segs, plan.segs[1:]):
        sa, sb = game_span(a_), game_span(b_)
        def ramps(s, into):   # a hand fix curve that eases over >= 0.2 s at this boundary
            dur = s["_n"] / F
            for d in s.get("fx", []):
                c = d.get("curve")
                if d["do"] != "fix" or not c or len(c) < 2: continue
                if into and c[-1][0] >= dur - 0.1 and c[-1][0] - c[0][0] >= 0.2: return True
                if not into and c[0][0] <= 0.1 and c[-1][0] - c[0][0] >= 0.2: return True
            return False
        if sa and sb and a_["src"] == b_["src"] and abs(sa[1] - sb[0]) < 0.1 and looks(a_) != looks(b_) and not ramps(a_, True) and not ramps(b_, False):
            W.append({"rule": "grade_pop", "t": round(plan.start[b_["id"]], 3), "msg": f'{a_["id"]} -> {b_["id"]} continues the same game shot but the grade/fix changes in one frame: ease it (a fix curve ramp) or match the looks'})
    if not 18 <= plan.total <= 60: W.append({"rule": "length", "t": 0, "msg": f"length {plan.total:.1f} s (Shorts sweet spot 18-60 s)"})
    # game screen effects left uncorrected: checked on the span the GAMEPLAY band shows (game_in moves it off the cam's time).
    # A luma jump (white-out / flash) is an error; a colour-only cast is a warning; a "cast" longer than 8 s is scene lighting.
    for src, dos in (dossiers or {}).items():
        ok = plan.p.get("effects_ok", {}).get(src, [])   # [[src_t, "why"], ...]: effects the director judged part of the scene
        for ev in dos.get("events", {}).get("screen_effects", []):
            if ev["end"] - ev["start"] > 8 and "luma" not in ev.get("kind", ""): continue
            if any(abs(ev["start"] - (o[0] if isinstance(o, list) else o)) < 0.2 for o in ok): continue
            for s in plan.segs:
                if s["src"] != src or s["_kind"] == "hold": continue
                if s["_kind"] == "hit": a, b = s["in"], s["hit"] + s["slow_frames"] / 60
                elif s["_kind"] == "cold": a = s.get("game_in", s["in"]); b = a + s["frames"] / F
                else: a = s.get("game_in", s["in"]); b = a + s["_n"] / F
                if not (ev["start"] < b and ev["end"] > a): continue
                if any(d["do"] == "fix" for d in s.get("fx", [])): continue
                hard = "luma" in ev.get("kind", "") and ev.get("conf", 1) >= 0.8
                (E if hard else W).append({"rule": "screen_effect", "t": round(plan.start[s["id"]] + max(0, ev["start"] - a), 3),
                    "msg": f'{s["id"]} shows {src} {ev["start"]}-{ev["end"]} ({ev.get("kind", "screen effect")}, conf {ev.get("conf", 1)}) with no `fix`: '
                           + ('add {"do": "fix", "band": "game", "auto": true}' if hard else 'look at it; add an auto fix if it reads as a raw game tint')})
    return E, W


def _lufs_window(path, a, b):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-ss", f"{a:.3f}", "-t", f"{max(b - a, 0.4):.3f}", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"I:\s+(-?[0-9.inf]+) LUFS", r[r.rindex("Summary:"):]) if "Summary:" in r else None
    try: return float(m.group(1))
    except Exception: return -70.0


def _source_still(plan, a, b):
    """If output span a-b maps to source gameplay the dossier measured as static, describe it; else None."""
    F = plan.fps
    for s in plan.segs:
        if s["_kind"] != "normal" or not (plan.start[s["id"]] <= a < plan.start[s["id"]] + s["_n"] / F): continue
        dos = plan.dossier(s["src"])
        if not dos: return None
        import csv
        s0 = s.get("game_in", s["in"]) + a - plan.start[s["id"]]; s1 = s0 + (b - a)
        rows = [r for r in csv.DictReader(open(os.path.join(dos["_dir"], dos.get("files", {}).get("curves", "curves.csv")))) if s0 <= float(r["t"]) <= s1]
        diffs = [float(r["gameplay_diff"] or 0) for r in rows]
        if diffs and sum(d < 1.0 for d in diffs) >= 0.8 * len(diffs): return f"src {s0:.2f}-{s1:.2f}: {sum(d < 1.0 for d in diffs)}/{len(diffs)} source frames unchanged"
        return None
    return None


NUM = {"ZERO": "0", "ONE": "1", "TWO": "2", "THREE": "3", "FOUR": "4", "FIVE": "5", "SIX": "6", "VI": "6", "SEVEN": "7", "EIGHT": "8", "NINE": "9", "TEN": "10"}


def _norm(x):
    x = re.sub(r"[^A-Z0-9']", "", x.upper().replace("’", "'"))
    return NUM.get(x, x)


def caption_sync(plan, evidence_dir):
    """Each caption word against a fresh transcript of the Short's own audio: the same word heard within 0.6 s.
    Off by > 0.15 s is a defect (the critics' limit); 0.10-0.15 s is a warning (Scribe's own timing noise is ~0.05 s)."""
    E, W = [], []
    tp = os.path.join(evidence_dir, "audio", "transcript_of_short.json"); tl = plan.w("timeline.json")
    if not (os.path.isfile(tp) and os.path.isfile(tl)): return E, W
    heard = [(_norm(h["w"]), h["t"]) for h in json.load(open(tp)) if _norm(h["w"])]
    for c in json.load(open(tl))["words"]:
        tok = _norm(c["w"].split()[0])
        if not tok or "*" in c["w"]: continue
        near = [t for x, t in heard if x == tok and abs(t - c["t"]) < 0.6]
        if not near: continue
        h = min(near, key=lambda t: abs(t - c["t"])); d = round(c["t"] - h, 3)
        if abs(d) > 0.15:
            E.append({"rule": "caption_sync", "t": c["t"], "msg": f'"{c["w"]}" is on screen at {c["t"]} but heard at {h} ({"early" if d < 0 else "late"} by {abs(d):.2f} s): add captions.shift {{"word": "{c["w"].split()[0].rstrip(".,!?-")}", "by": {-d:.2f}}} (check the neighbours too)'})
        elif abs(d) > 0.10:
            W.append({"rule": "caption_sync", "t": c["t"], "msg": f'"{c["w"]}" {abs(d):.2f} s {"early" if d < 0 else "late"} vs the Short\'s own audio'})
    return E, W


def output_rules(plan, out, evidence_dir=None):
    E, W = [], []
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = r[r.rindex("Summary:"):]
    I = float(re.search(r"I:\s+(-?[0-9.]+) LUFS", summ).group(1)); TP = float(re.search(r"Peak:\s+(-?[0-9.inf]+) dBFS", summ).group(1))
    if abs(I + 14) > 1: E.append({"rule": "loudness", "t": 0, "msg": f"integrated {I} LUFS (target -14 +-1)"})
    du = {}
    for line in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split():
        k, v = line.split(","); du[k] = float(v)
    if "video" in du and "audio" in du and abs(du["video"] - du["audio"]) > 1.5 / plan.fps:
        E.append({"rule": "length", "t": round(min(du.values()), 3), "msg": f'video {du["video"]:.3f} s vs audio {du["audio"]:.3f} s: a track is short (missing frames?)'})
    if TP > -1.0: E.append({"rule": "loudness", "t": 0, "msg": f"true peak {TP} dBTP (> -1)"})
    if evidence_dir and os.path.isfile(os.path.join(evidence_dir, "stats.json")):
        st = json.load(open(os.path.join(evidence_dir, "stats.json")))
        for f in st.get("flagged_frames", []): E.append({"rule": "flash_frame", "t": f["t"], "msg": f["what"]})
        if st.get("audio", {}).get("clipped_samples"): E.append({"rule": "loudness", "t": 0, "msg": f'{st["audio"]["clipped_samples"]} clipped samples'})
        for z in st.get("frozen_spans_6plus_frames", []):
            ts = z.get("from", z.get("t", z.get("start", 0)))
            if any(s["_kind"] == "hold" and plan.start[s["id"]] - 0.1 <= ts <= plan.start[s["id"]] + s["_n"] / plan.fps for s in plan.segs): continue
            still = _source_still(plan, ts, z.get("to", ts + 0.2))
            if still: W.append({"rule": "freeze", "t": ts, "msg": f"{z.get('frames')} frames look frozen at {ts}-{z.get('to')} s: the source gameplay itself is still there ({still}); cut it if it reads as a stall"})
            else: E.append({"rule": "freeze", "t": ts, "msg": f"frozen span not planned as a hold (the source moves there): {z}"})
    if evidence_dir:
        e2, w2 = caption_sync(plan, evidence_dir); E += e2; W += w2
    dlg, mus = plan.w("stem_dialogue.wav"), plan.w("stem_music.wav")
    if os.path.isfile(dlg) and os.path.isfile(mus):
        for c in plan.p.get("audio", {}).get("music", []):
            a, b = plan.t(c["from"]), plan.t(c["to"])
            if b - a < 0.6: continue
            d, m = _lufs_window(dlg, a, b), _lufs_window(mus, a, b)
            if d < -60: continue   # no speech under this cue: nothing to sit under
            gap = d - m
            if gap > 20: E.append({"rule": "music_level", "t": round(a, 2), "msg": f'music "{c["cue"]}" {gap:.1f} dB under the speech: inaudible (aim 13-15)'})
            elif gap < 8: E.append({"rule": "music_level", "t": round(a, 2), "msg": f'music "{c["cue"]}" only {gap:.1f} dB under the speech: too loud (aim 13-15)'})
            elif not 10 <= gap <= 18: W.append({"rule": "music_level", "t": round(a, 2), "msg": f'music "{c["cue"]}" {gap:.1f} dB under the speech (aim 13-15)'})
    return E, W


def report(path, E, W):
    json.dump({"errors": E, "warnings": W}, open(path + ".json", "w"), indent=1)
    lines = [f"# Rule check: {len(E)} errors, {len(W)} warnings", ""]
    for kind, L in (("ERROR", E), ("warn", W)):
        for x in sorted(L, key=lambda x: x["t"]): lines.append(f"- {kind} [{x['rule']}] {x['t']:.2f}s: {x['msg']}")
    open(path + ".md", "w").write("\n".join(lines) + "\n")
    return "\n".join(lines)
