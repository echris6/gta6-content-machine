"""Aggregate the per-video analyses into a ranked component catalogue.

Reads research/gta-niche/sample.json and analysis/<key>.json.
Writes research/gta-niche/catalog.json, with one row per component type:
  - videos using it, split into long-form and short-form (YouTube Shorts plus TikTok);
  - the views of those videos;
  - the share of the sample;
  - up to 6 examples (best frame plus style notes), highest-viewed first.
Score = 0.5 * share_long + 0.5 * share_short, then weighted lightly by views.
"""
import json, glob, math, collections
from pathlib import Path


# Synonyms that different analysts coined for the same thing.
CANON = {
    "new:speed-lines-overlay": "speed-lines", "new:speed-lines": "speed-lines",
    "new:game-logo-insert": "game-logo-overlay", "new:game-logo-overlay": "game-logo-overlay",
    "new:transformation-meter": "progress-meter", "new:upgrade-ladder": "progress-meter", "new:stage-progress-meter": "progress-meter",
    "new:collectible-tracker": "count-tracker", "new:death-counter": "count-tracker", "new:thumbnail-grid-counter": "count-tracker",
    "new:location-label": "location-label", "new:location-name": "location-label",
    "new:blurred-background-fill": "blur-fill-frame", "new:rotated-landscape-frame": "rotated-frame",
    "new:web-screenshot": "web-evidence-card", "new:source-tag": "source-tag",
    "new:power-up-vfx": "fx-overlay", "new:vfx-overlay": "fx-overlay", "new:glow-text-vfx": "fx-overlay",
    "new:light-leak-overlay": "fx-overlay", "new:confetti-overlay": "fx-overlay", "new:money-rain-overlay": "fx-overlay",
    "new:character-switch-wheel": "game-wheel", "new:radio-wheel-ui": "game-wheel", "new:weapon-grid": "game-wheel",
    "new:mission-hud-recreation": "game-hud-recreation", "new:interaction-prompt": "game-hud-recreation", "new:hud-crop-inset": "game-hud-recreation",
    "new:like-goal-counter": "like-goal", "new:mascot-cutout": "facecam-cutout",
}
FAMILY = {
    "Captions & text": ["captions-word", "captions-sentence", "hook-title", "reaction-text", "text-callout", "name-tag", "quote-card", "song-credit", "disclaimer", "new:aside-text", "source-tag", "new:date-time-stamp", "new:cheat-code-label", "new:graphics-setting-label"],
    "Channel & presenter": ["subscribe-cta", "follow-cta", "end-screen", "intro-sting", "watermark-handle", "facecam-frame", "facecam-cutout", "reaction-cutaway", "sponsor-card", "like-goal", "new:live-badge", "new:patron-credits", "part-label", "progress-bar"],
    "Structure": ["chapter-card", "list-number", "game-logo-overlay", "location-label", "new:spin-wheel-picker", "new:feature-tile-row", "new:branch-diagram"],
    "Progress & stats": ["progress-meter", "level-counter", "money-counter", "count-tracker", "timer", "price-tag", "stat-card", "checklist", "scoreboard", "new:slider-meter", "new:relationship-meter", "new:character-spectrum-cards", "new:clock-overlay", "ranking-board", "tier-list"],
    "Comparison & evidence": ["comparison-split", "picture-in-picture", "web-evidence-card", "chat-card", "notification", "map-overlay", "timeline-years", "new:membership-card", "new:gta-style-artwork-card"],
    "Game-UI recreations": ["game-wheel", "game-hud-recreation", "game-banner", "wanted-stars"],
    "Emphasis & FX": ["zoom-punch", "circle-arrow", "meme-insert", "emoji-sticker", "freeze-frame-intro", "speed-lines", "fx-overlay", "transition-fx", "new:earth-zoom-transition", "new:masked-strip-reveal", "new:point-cloud-scan", "new:screen-replacement", "new:game-footage-matchcut"],
    "Frame & look": ["color-grade", "letterbox", "vignette", "blur-fill-frame", "rotated-frame", "split-screen-stack", "camera-frame", "blur-censor"],
}
FAM_OF = {t: f for f, ts in FAMILY.items() for t in ts}

R = Path(__file__).resolve().parents[2] / "research/gta-niche"
S = {("tt-" if s["src"] == "tiktok" else "yt-") + s["id"]: s for s in json.load(open(R / "sample.json"))}
A = {}
for f in glob.glob(str(R / "analysis/*.json")):
    a = json.load(open(f))
    if a.get("key") in S: A[a["key"]] = a

def group(k): return "long" if S[k]["src"] == "yt-long" else "short"
n = collections.Counter(group(k) for k in A)
rows = collections.defaultdict(lambda: {"videos": set(), "long": set(), "short": set(), "views": 0, "examples": []})
for k, a in A.items():
    seen = set()
    for c in a.get("components", []):
        t = CANON.get(c["type"].strip(), c["type"].strip())
        r = rows[t]
        r["examples"].append({"key": k, "views": S[k]["views"], "channel": S[k]["channel"], "title": S[k]["title"][:90],
                              "group": group(k), "name": c.get("name"), "style": c.get("style"), "position": c.get("position"),
                              "motion": c.get("motion"), "what": c.get("what"), "frame": f"frames/{k}/{c.get('best_frame')}.jpg"})
        if t in seen: continue
        seen.add(t); r["videos"].add(k); r[group(k)].add(k); r["views"] += S[k]["views"] or 0

out = []
total_views = sum((S[k]["views"] or 0) for k in A)
for t, r in rows.items():
    sl = len(r["long"]) / max(n["long"], 1); ss = len(r["short"]) / max(n["short"], 1)
    vshare = r["views"] / max(total_views, 1)
    ex = sorted(r["examples"], key=lambda e: -(e["views"] or 0))
    out.append({"type": t, "family": FAM_OF.get(t, "Other"), "videos": len(r["videos"]), "long": len(r["long"]), "short": len(r["short"]),
                "share_long": round(sl, 3), "share_short": round(ss, 3), "view_share": round(vshare, 3),
                "score": round(0.5 * sl + 0.5 * ss + 0.25 * vshare, 4), "examples": ex[:6]})
out.sort(key=lambda r: -r["score"])
fam = collections.defaultdict(lambda: {"long": set(), "short": set()})
for t, r in rows.items():
    f = FAM_OF.get(t, "Other"); fam[f]["long"] |= r["long"]; fam[f]["short"] |= r["short"]
families = {f: {"long": len(v["long"]), "short": len(v["short"])} for f, v in fam.items()}
dens = collections.Counter((group(k), a.get("edit_density")) for k, a in A.items())
json.dump({"sample": dict(n), "families": families, "density": {f"{g}:{d}": c for (g, d), c in dens.items()}, "rows": out},
          open(R / "catalog.json", "w"), indent=1)
print("analysed", dict(n))
for r in out:
    print(f'{r["family"][:12]:12} {r["type"]:28} long {r["long"]:2}/{n["long"]}  short {r["short"]:2}/{n["short"]}  views {r["view_share"]:.2f}')
