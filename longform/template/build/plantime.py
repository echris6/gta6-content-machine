"""VO time -> film time, read from build/plan.json with the same mapping build.py uses (chapter start + vo_off + t + every
breather insert placed before t), plus the words.json loaders the gates share (repeats.py, pace.py, shotlist.py)."""
import json, os, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # film project
ROOT = os.path.dirname(os.path.dirname(HERE))                                # repo root
LIBDIR = os.environ.get("FOOTAGE_LIB") or "footage/library"                     # the footage library (index.json, thumbs/)
LIBDIR = LIBDIR if os.path.isabs(LIBDIR) else os.path.join(ROOT, LIBDIR)

def library_index():
    """The footage library's shot records (footage/library/index.json, or $FOOTAGE_LIB/index.json)."""
    p = os.path.join(LIBDIR, "index.json")
    if not os.path.exists(p): raise SystemExit(f"no footage index at {p}: build the library (footage/README.md) or set FOOTAGE_LIB")
    return json.load(open(p))["shots"]

def resolve(path, default):
    """A CLI path: as given if it exists, else relative to the film folder."""
    p = path or default
    return p if os.path.exists(p) else os.path.join(HERE, p)

def load_plan(path=None):
    P = json.load(open(resolve(path, "build/plan.json")))
    if "words" not in P or "shots" not in P: raise SystemExit("plan.json has no shots/words: run build/build.py --dry first")
    P["_words"] = {w["ch"]: w for w in P["words"]}
    _PLAN_WORDS.update({w["ch"]: w["words"] for w in P["words"] if w.get("words")})   # the gates read the voice the plan was built on
    return P

def vo_to_film(P, ch, t, strict=True):
    """VO seconds of chapter `ch` -> film seconds (build.py's L(t) plus the chapter start)."""
    w = P["_words"][ch]
    return w["start"] + w["vo_off"] + t + sum(d for (it, d) in w["inserts"] if (t > it if strict else t >= it))

_PLAN_WORDS = {}   # ch -> words.json path recorded in plan.json (set by load_plan); else VO_DIR, else assets/vo

def words(ch):
    p = os.path.join(HERE, _PLAN_WORDS.get(ch) or os.path.join(os.environ.get("VO_DIR", "assets/vo"), f"{ch}.words.json"))
    return json.load(open(p)) if os.path.exists(p) else []

def sentences(ch):
    """[{"text", "t", "e", "n"}]: the chapter's VO split on tokens ending in . ? ! (t/e in VO seconds)."""
    out = []; cur = []
    for w in words(ch):
        cur.append(w)
        if re.search(r"[.?!]['\"”’)]*$", w["w"]):
            out.append({"text": " ".join(x["w"] for x in cur), "t": cur[0]["t"], "e": cur[-1]["e"], "n": len(cur)}); cur = []
    if cur: out.append({"text": " ".join(x["w"] for x in cur), "t": cur[0]["t"], "e": cur[-1]["e"], "n": len(cur)})
    return out

def sentence_at(sents, t):
    """Index of the sentence containing VO time t (before the first: 0; after the last: the last)."""
    if not sents: return -1
    for i, s in enumerate(sents):
        nxt = sents[i + 1]["t"] if i + 1 < len(sents) else 1e9
        if t < nxt - 0.1: return i      # a cut keyed to a word start may sit a few ms before the (scaled) word time
    return len(sents) - 1

def footage(P):
    """plan["shots"] without the lineage/board slots."""
    return [s for s in P["shots"] if s["kind"] in ("shot", "split3", "split2", "still")]

def slots(P):
    """Footage slots grouped (ch, k) -> [clips] in film order (a split is one slot with 2-3 clips)."""
    g = {}
    for s in footage(P): g.setdefault((s["ch"], s["k"]), []).append(s)
    return dict(sorted(g.items(), key=lambda kv: kv[1][0]["at"]))

def label(s): return f"{s['ch']} s{s['k']:02d}"
