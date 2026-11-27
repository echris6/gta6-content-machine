"""Caption words from the source transcripts, mapped through the cuts, with the rules learned in review:
nothing under the title (hook_end), drop filler rather than shift a word off its sound (min_gap), each word holds `hold`
after its end but never past the next word, NPC/other-speaker words flagged (blue), hot keywords (gold), one payoff word.

plan["captions"]:
  hook_end, min_gap (0.13), hold (0.35), min_on (0.2), filler [..], hot [..], censor ["FUCK"],
  shift [{word, segs?, src_from?, src_to?, by}]   move a mis-timed word by `by` seconds (from the caption_sync rule)
  replace  [{segs, from, to}]                                  fix a mishear inside some segments
  drop     [{segs?, src?, src_from?, src_to?, speakers?, words?}] words not to caption (buried, collapsed timings, fragments)
  npc      [{segs?, src?, src_from?, src_to?, speakers?, word?}]  words spoken by someone other than the streamer
  off_caps [{seg, word?, max: <time expr>}]                    clear a word early (before a card, a hit, another voice)
  payoff   {seg, word, ignite (0.14)}                          the last word: the gold payoff that holds to the end"""
import re

DEF_FILLER = ["THE", "A", "OF", "ON", "TO", "AND", "OR"]


def _match(rule, s, w, txt=None):
    if "segs" in rule and s["id"] not in rule["segs"]: return False
    if "src" in rule and s["src"] != rule["src"]: return False
    if "src_from" in rule and w["start"] < rule["src_from"]: return False
    if "src_to" in rule and w["start"] >= rule["src_to"]: return False
    if "speakers" in rule and w.get("speaker_id") not in rule["speakers"]: return False
    if "word" in rule and (txt or "").rstrip(".,!?-") != rule["word"]: return False
    if "words" in rule and (txt or "").rstrip(".,!?-") not in rule["words"]: return False
    return True


# slurs: always bleeped in the mix and never captioned (not even starred), whatever the plan says
ALWAYS = ("NIGG", "NIGA", "FAGG", "RETARD")


def _slur(text):
    t = re.sub(r"[^A-Z]", "", text.upper())
    return any(t.startswith(x) for x in ALWAYS)


def build_words(plan, streamer_flags=None):
    """-> list of caption words {w, t, off?, hot?, npc?, pay?, ignite?} on the output timeline."""
    C = plan.p.get("captions", {}); S = plan.start
    filler = set(C.get("filler", DEF_FILLER)); hot = set(C.get("hot", []))
    gap = C.get("min_gap", 0.13); hold = C.get("hold", 0.35); min_on = C.get("min_on", 0.2)
    censor = C.get("censor", ["FUCK"])
    words = []
    for s in plan.segs:
        if s["_kind"] in ("hold", "cold") or s.get("no_captions"): continue
        lo = s["in"]; hi = s["hit"] - 0.05 if s["_kind"] == "hit" else s["out"] - 0.1
        for w in plan.transcript(s["src"])["words"]:
            if w.get("type", "word") != "word" or not (lo - 0.05 <= w["start"] < hi): continue
            txt = re.sub(r"[^A-Z0-9'.,!?\-*]", "", w["text"].upper().replace("’", "'"))
            if not re.sub(r"[^A-Z0-9]", "", txt) or _slur(txt): continue
            for bad in censor:
                if txt.startswith(bad): txt = bad[0] + "*" * (len(bad) - 1) + txt[len(bad):]
            for r in C.get("replace", []):
                if "segs" in r and s["id"] not in r["segs"]: continue
                if txt.rstrip(".,!?-") == r["from"]: txt = r["to"] + txt[len(r["from"]):]
            if any(_match(r, s, w, txt) for r in C.get("drop", [])): continue
            npc = any(_match(r, s, w, txt) for r in C.get("npc", []))
            if streamer_flags is not None and not C.get("npc"):
                npc = not streamer_flags.get((s["src"], round(w["start"], 3)), True)
            dt = sum(r["by"] for r in C.get("shift", []) if _match(r, s, w, txt))   # retime a word Scribe mis-timed (caption_sync)
            words.append({"w": txt, "t": round(S[s["id"]] + w["start"] + dt - s["in"], 3), "e": round(S[s["id"]] + min(w["end"] + dt, hi) - s["in"], 3),
                          "seg": s["id"], **({"npc": 1} if npc else {})})
    words.sort(key=lambda x: x["t"])
    words = [w for w in words if w["t"] >= C.get("hook_end", 0)]
    out = []
    for w in words:   # too close to the previous word: drop a filler word rather than shifting a word off its sound
        if out and w["t"] - out[-1]["t"] < gap:
            if w["w"].rstrip(".,!?-") in filler: continue
            if out[-1]["w"].rstrip(".,!?-") in filler and (len(out) < 2 or w["t"] - out[-2]["t"] >= gap): out.pop()
            elif (out[-1]["t"] + gap - w["t"] > 0.06 and out[-1].get("npc") == w.get("npc") and len(out[-1]["w"]) + len(w["w"]) <= 11
                  and not out[-1]["w"].endswith((".", "!", "?"))):
                out[-1]["w"] += " " + w["w"]; out[-1]["e"] = w["e"]; continue   # fast speech: pair the words rather than drift late
            else: w["t"] = round(out[-1]["t"] + gap, 3)
        out.append(w)
    for i, w in enumerate(out):
        nxt = out[i + 1]["t"] if i + 1 < len(out) else plan.total
        w["off"] = round(min(nxt, max(w["e"] + hold, w["t"] + min_on)), 3)
        for cap in C.get("off_caps", []):
            if w["seg"] == cap["seg"] and ("word" not in cap or w["w"].startswith(cap["word"])):
                w["off"] = round(min(w["off"], plan.t(cap["max"])), 3)
        if any(x.rstrip(".,!?-") in hot for x in w["w"].split()): w["hot"] = 1
    pay_spec = C.get("payoff")
    if pay_spec:
        cands = [w for w in out if w["seg"] == pay_spec["seg"] and w["w"].startswith(pay_spec["word"])]
        pay = cands[-1]
        pay["pay"] = 1; pay["ignite"] = round(pay["t"] + pay_spec.get("ignite", 0.14), 3); pay.pop("hot", None); pay.pop("off", None)
        out = out[:out.index(pay) + 1]
    cap = [{k: v for k, v in w.items() if k in ("w", "t", "hot", "pay", "ignite", "off", "npc")} for w in out]
    bad = [w for w in cap if not w.get("pay") and w["off"] <= w["t"]]
    assert not bad, f"caption words with off <= t: {bad}"
    return cap


def bleeps(plan):
    """Spans (output seconds) of censored words heard in the mix: at 1x, and in the real reaction under each slow-mo hit."""
    C = plan.p.get("captions", {}); censor = [c.lower() for c in C.get("censor", ["FUCK"])]
    def bad(w): return w.get("type", "word") == "word" and (any(w["text"].lower().strip(".,!?").startswith(c) for c in censor) or _slur(w["text"]))
    out = []
    for s in plan.segs:
        if s["_kind"] == "hold": continue
        n1 = s["_n1"] if s["_kind"] == "hit" else (s["frames"] if s["_kind"] == "cold" else s["_n"])
        spans = [(s["in"], s["in"] + n1 / plan.fps, plan.start[s["id"]])]
        if s["_kind"] == "hit":   # the reaction audio rides from the hit onward
            t = (s["_f0"] + s["_n1"]) / plan.fps
            for ci, nf in (s.get("cam_cuts") or [[s["hit"], s["slow_frames"]]]):
                spans.append((ci, ci + nf / plan.fps, t)); t += nf / plan.fps
        for lo, hi, at in spans:
            for w in plan.transcript(s["src"])["words"]:
                if bad(w) and w["end"] > lo and w["start"] < hi:
                    a = at + max(w["start"], lo) - lo; b = at + min(max(w["end"], w["start"] + 0.16), hi) - lo
                    out.append((round(a - 0.02, 3), round(b + 0.03, 3)))
    return sorted(out)
