"""Edit plan: load, validate, resolve the timeline, and evaluate time expressions.

A time expression is a string like "E6+2.75", "hit-0.04", "FZ2-0.05", "FALL-0.02", "end-0.25", "E4F+47f" or a plain number.
Anchors: a segment id (its start on the output timeline), "<id>.end" (its end), "hit" (the slow-mo hit of the first hit
segment), "end" (the total), and any name in plan["events"] (itself an expression). A trailing "f" makes a number frames."""
import json, os, re

FPS_DEFAULT = 30


class Plan:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.p = json.load(open(path))
        self.fps = self.p.get("fps", FPS_DEFAULT)
        self.work = os.path.join(self.dir, self.p.get("work", "se"))
        os.makedirs(self.work, exist_ok=True)
        self.segs = self.p["segments"]
        self.anchors = {}   # filled during the build, e.g. "payoff" (the payoff word's ignite time)
        self._timeline()

    # ---------- paths ----------
    def path_of(self, rel):
        return rel if os.path.isabs(rel) else os.path.join(self.dir, rel)

    def w(self, *parts):
        return os.path.join(self.work, *parts)

    def src(self, name):
        return self.path_of(self.p["sources"][name]["file"])

    def src_index(self):
        return {name: i for i, name in enumerate(self.p["sources"])}

    def transcript(self, name):
        if not hasattr(self, "_tr"): self._tr = {}
        if name not in self._tr:
            self._tr[name] = json.load(open(self.path_of(self.p["sources"][name]["transcript"])))
        return self._tr[name]

    def src_fps(self, name):
        """A source's frame rate (dossier probe, else ffprobe)."""
        d = self.dossier(name)
        if d and d.get("probe", {}).get("fps"): return d["probe"]["fps"]
        import subprocess
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", self.src(name)],
                           capture_output=True, text=True).stdout.strip()
        n, dd = r.split("/"); return int(n) / int(dd)

    def dossier(self, name):
        """The clip reader's dossier for a source (plan["dossiers"][name]), or None."""
        if not hasattr(self, "_dos"): self._dos = {}
        if name not in self._dos:
            p = self.p.get("dossiers", {}).get(name)
            self._dos[name] = json.load(open(self.path_of(p))) if p and os.path.isfile(self.path_of(p)) else None
            if self._dos[name] is not None: self._dos[name]["_dir"] = os.path.dirname(self.path_of(p))
        return self._dos[name]

    # ---------- timeline ----------
    def _timeline(self):
        F = self.fps; t = 0
        for s in self.segs:
            k = s.get("kind", "normal")
            if k == "normal":
                n = round((s["out"] - s["in"]) * F)
            elif k == "hold":
                n = s["frames"]
            elif k == "cold":
                n = s["frames"] + s.get("rewind_frames", 0)
            elif k == "hit":
                s["_n1"] = round((s["hit"] - s["in"]) * F)
                n = s["_n1"] + s["slow_frames"]
                if s.get("cam_cuts"): assert sum(nf for _, nf in s["cam_cuts"]) == s["slow_frames"], s["id"]
            else:
                raise ValueError(f"unknown segment kind {k}")
            s["_kind"] = k; s["_f0"] = t; s["_n"] = n; t += n
        self.total_frames = t
        self.total = t / F
        self.start = {s["id"]: s["_f0"] / F for s in self.segs}
        self.frames = {s["id"]: (s["_f0"], s["_n"]) for s in self.segs}
        hits = [s for s in self.segs if s["_kind"] == "hit"]
        self.hit = (hits[0]["_f0"] + hits[0]["_n1"]) / F if hits else None

    def seg(self, sid):
        return next(s for s in self.segs if s["id"] == sid)

    # ---------- time expressions ----------
    _tok = re.compile(r"\s*([+-]?)\s*([A-Za-z_][A-Za-z0-9_]*(?:\.end)?|[0-9]*\.?[0-9]+f?)")

    def t(self, expr):
        """Evaluate a time expression to seconds on the output timeline."""
        if isinstance(expr, (int, float)): return float(expr)
        s = str(expr).strip(); pos = 0; total = 0.0; first = True
        while pos < len(s):
            m = self._tok.match(s, pos)
            if not m: raise ValueError(f"bad time expression {expr!r}")
            sign, tok = m.group(1), m.group(2); pos = m.end()
            if not first and not sign: raise ValueError(f"bad time expression {expr!r}")
            v = self._atom(tok)
            total += -v if sign == "-" else v; first = False
        return total

    def f(self, expr):
        """Time expression -> output frame index."""
        return round(self.t(expr) * self.fps)

    def _atom(self, tok):
        if re.fullmatch(r"[0-9]*\.?[0-9]+f", tok): return float(tok[:-1]) / self.fps
        if re.fullmatch(r"[0-9]*\.?[0-9]+", tok): return float(tok)
        if tok == "hit": return self.hit
        if tok in self.anchors: return self.anchors[tok]
        if tok == "end": return self.total
        if tok.endswith(".end"):
            sid = tok[:-4]; return (self.frames[sid][0] + self.frames[sid][1]) / self.fps
        if tok in self.start: return self.start[tok]
        if tok.endswith("F") and tok[:-1] in self.start: return self.start[tok[:-1]]
        ev = self.p.get("events", {})
        if tok in ev: return self.t(ev[tok])
        raise ValueError(f"unknown anchor {tok!r}")

    def summary(self):
        return {"total": round(self.total, 4), "total_frames": self.total_frames,
                "start": {k: round(v, 4) for k, v in self.start.items()}, "frames": self.frames,
                "hit": round(self.hit, 4) if self.hit is not None else None}
