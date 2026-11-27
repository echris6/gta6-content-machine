"""Build the research report page from catalog.json and proposal.json.

Output: <out>/index.html plus <out>/img/*.jpg (evidence frames, resized).
Usage: build_report.py <outdir>
"""
import json, re, sys, html, collections
from pathlib import Path
from PIL import Image

R = Path(__file__).resolve().parents[2] / "research/gta-niche"
OUT = Path(sys.argv[1]); (OUT / "img").mkdir(parents=True, exist_ok=True)
C = json.load(open(R / "catalog.json")); P = json.load(open(R / "proposal.json"))
SAMPLE = json.load(open(R / "sample.json"))
ROWS = {r["type"]: r for r in C["rows"]}
NL, NS = C["sample"]["long"], C["sample"]["short"]
esc = html.escape

LABEL = {
    "subscribe-cta": "Subscribe ask", "transition-fx": "Hit transitions", "watermark-handle": "Handle watermark",
    "captions-word": "Word captions", "hook-title": "Hook title", "color-grade": "Colour grade", "end-screen": "End screen",
    "captions-sentence": "Speaker captions", "facecam-cutout": "Avatar / presenter cutout", "meme-insert": "Meme cut-in",
    "letterbox": "Cinematic bars", "intro-sting": "Title sting", "zoom-punch": "Punch-in zoom", "picture-in-picture": "Footage card",
    "circle-arrow": "Circle and arrow", "facecam-frame": "Facecam frame", "fx-overlay": "Celebration FX", "speed-lines": "Speed lines",
    "reaction-text": "SFX word", "emoji-sticker": "Emoji pop", "text-callout": "Callout label", "name-tag": "Name tag",
    "game-logo-overlay": "Game title card", "map-overlay": "Map route", "chat-card": "Social post card", "count-tracker": "Count tracker",
    "reaction-cutaway": "Reaction cutaway", "comparison-split": "Comparison split", "disclaimer": "Disclaimer card",
    "chapter-card": "Chapter card", "timer": "Timer badge", "game-wheel": "Selection wheel", "sponsor-card": "Sponsor card",
    "progress-meter": "Progress meter / upgrade ladder", "notification": "Alert toast", "game-hud-recreation": "Mission HUD / HUD inset",
    "blur-fill-frame": "Blur-fill reframe", "money-counter": "Cash counter", "location-label": "District pop-up",
    "level-counter": "Level counter", "price-tag": "Price tag", "follow-cta": "Follow / socials tag", "list-number": "List number",
    "ranking-board": "Ranking board", "stat-card": "Stat card", "checklist": "Goal checklist", "wanted-stars": "Star checklist",
    "game-banner": "Status banner", "timeline-years": "Year labels", "web-evidence-card": "Web evidence card", "source-tag": "Source tag",
    "like-goal": "Like goal", "song-credit": "Song credit", "vignette": "Vignette", "freeze-frame-intro": "Freeze-frame intro",
    "new:ai-story-scene": "AI story scene", "new:live-badge": "Live badge", "quote-card": "Quote card",
}
def label(t): return LABEL.get(t, t.replace("new:", "").replace("-", " ").capitalize())

_done = {}
def thumb(frame):
    """Copy one evidence frame into img/, resized; return (relpath, portrait)."""
    if frame in _done: return _done[frame]
    src = R / frame
    if not src.exists(): return None
    im = Image.open(src).convert("RGB")
    portrait = im.height > im.width
    im.thumbnail((300, 534) if portrait else (520, 293))
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", frame.replace("frames/", "")).replace("/", "_")
    im.save(OUT / "img" / name, quality=80)
    _done[frame] = (f"img/{name}", portrait)
    return _done[frame]

def examples(t, n=3, match=None, prefer=None):
    r = ROWS.get(t)
    if not r: return []
    ex = r["examples"]
    if match:
        rx = re.compile(match, re.I)
        m = [e for e in ex if rx.search(" ".join(str(e.get(k) or "") for k in ("name", "what", "style")))]
        ex = m or ex
    if prefer:  # show the form that actually uses it most first
        ex = sorted(ex, key=lambda e: (e["group"] != prefer, -(e["views"] or 0)))
    out, seen = [], set()
    for e in ex:  # one per channel, highest views first
        if e["channel"] in seen: continue
        th = thumb(e["frame"])
        if not th: continue
        seen.add(e["channel"]); out.append((e, th))
        if len(out) == n: break
    return out

def fig(e, th, cls=""):
    rel, portrait = th
    cap = f'{esc(e["channel"])} · {fmt_views(e["views"])}'
    return (f'<figure class="shot {"tall" if portrait else "wide"} {cls}"><img src="{rel}" alt="{esc(e.get("name") or "")}" loading="lazy">'
            f'<figcaption>{cap}</figcaption></figure>')

def clip(t, n=160):
    t = re.split(r"(?<=[.;])\s", t.strip())[0].rstrip(";")
    if len(t) <= n: return t
    return t[:n].rsplit(" ", 1)[0].rstrip(",(/") + "…"

def fmt_views(v):
    v = v or 0
    return f"{v/1e6:.1f}M views" if v >= 1e6 else f"{v/1e3:.0f}K views"

# ---- numbers for the header
src = collections.Counter(s["src"] for s in SAMPLE)
analysed = collections.Counter()
for f in (R / "analysis").glob("*.json"):
    k = f.stem
    s = next((x for x in SAMPLE if ("tt-" if x["src"] == "tiktok" else "yt-") + x["id"] == k), None)
    if s: analysed[s["src"]] += 1
n_graphics = sum(len(json.load(open(f)).get("components", [])) for f in (R / "analysis").glob("*.json"))
dens = C["density"]
long_heavy = dens.get("long:heavy", 0) + dens.get("long:medium", 0)
short_light = dens.get("short:none", 0) + dens.get("short:light", 0)

# ---- family bars
fam_order = ["Channel & presenter", "Captions & text", "Emphasis & FX", "Frame & look", "Progress & stats", "Comparison & evidence", "Structure", "Game-UI recreations"]
fam_html = []
for f in fam_order:
    v = C["families"].get(f, {"long": 0, "short": 0})
    pl, ps = round(100 * v["long"] / NL), round(100 * v["short"] / NS)
    fam_html.append(f'''<div class="fam"><div class="fam-name">{esc(f)}</div>
<div class="bars"><div class="bar"><span class="fill long" style="width:{pl}%"></span><b>{pl}%</b></div>
<div class="bar"><span class="fill short" style="width:{ps}%"></span><b>{ps}%</b></div></div></div>''')

# ---- ranked table: types seen in 2+ videos, excluding non-components
skip = {"new:ai-story-scene", "new:flat-illustration-scene"}
ranked = [r for r in C["rows"] if r["videos"] >= 2 and r["type"] not in skip]
rank_html = []
for i, r in enumerate(ranked, 1):
    ex = examples(r["type"], 3, prefer="long" if r["share_long"] >= r["share_short"] else "short")
    note = next((e.get("style") for e, _ in ex if e.get("style")), "") or ""
    note = clip(note)
    pl, ps = r["long"] / NL * 100, r["short"] / NS * 100
    rank_html.append(f'''<article class="row">
<div class="row-head"><span class="rank">{i}</span><h3>{esc(label(r["type"]))}</h3></div>
<div class="row-stats"><div class="stat"><span class="k">Long-form</span><span class="v">{r["long"]}<small>/{NL}</small></span><span class="mini"><i class="long" style="width:{pl:.0f}%"></i></span></div>
<div class="stat"><span class="k">Short-form</span><span class="v">{r["short"]}<small>/{NS}</small></span><span class="mini"><i class="short" style="width:{ps:.0f}%"></i></span></div>
<p class="note">{esc(note)}</p></div>
<div class="row-shots">{"".join(fig(e, th) for e, th in ex)}</div></article>''')

# ---- proposal
prop_html = []
total = 0
for g in P["groups"]:
    items = []
    for it in g["items"]:
        total += 1
        r = ROWS.get(it["type"], {"videos": 0, "long": 0, "short": 0})
        n = r["videos"]
        strength = "strong" if n >= 4 else ("seen" if n >= 2 else "once")
        badge = {"strong": f"{n} videos", "seen": f"{n} videos", "once": "seen once"}[strength] if n else "not seen"
        rr = ROWS.get(it["type"])
        ex = examples(it["type"], 1, it.get("match"), prefer=("long" if rr and rr["share_long"] >= rr["share_short"] else "short"))
        shot = fig(*ex[0], cls="sm") if ex else '<div class="noshot"></div>'
        items.append(f'''<li class="item">{shot}<div class="item-body"><div class="item-top"><span class="num">{total:02d}</span><h4>{esc(it["name"])}</h4></div>
<p>{esc(it["what"])}</p><div class="chips"><span class="chip ev {strength}">{badge}</span><span class="chip">{esc(it["aspect"])}</span></div></div></li>''')
    prop_html.append(f'<section class="group"><div class="group-head"><h3>{esc(g["name"])}</h3><span class="count">{len(g["items"])}</span></div><p class="group-about">{esc(g["about"])}</p><ul class="items">{"".join(items)}</ul></section>')

page = f'''<title>GTA Edit Census</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@600;700;800&family=JetBrains+Mono:wght@500&display=swap">
<style>
/* Layout: one reading column for findings, wide evidence rows for the ranking, a two-column item grid for the proposal. */
:root {{
  --bg: #f6f7f5; --panel: #ffffff; --ink: #141714; --ink-2: #4b524c; --ink-3: #7c847d; --line: #dfe3de;
  --long: #1d7a52; --short: #c2591d; --accent: #1d7a52; --tint: #e7f1eb;
  --display: "Inter Tight", "Inter", system-ui, sans-serif; --body: "Inter", system-ui, -apple-system, sans-serif;
  --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #101311; --panel: #171b18; --ink: #ecefeb; --ink-2: #b2b9b3; --ink-3: #7f8780; --line: #2a302b;
  --long: #4cc08a; --short: #f08a4b; --accent: #4cc08a; --tint: #1a2a21; color-scheme: dark }} }}
:root[data-theme="dark"] {{ --bg: #101311; --panel: #171b18; --ink: #ecefeb; --ink-2: #b2b9b3; --ink-3: #7f8780; --line: #2a302b;
  --long: #4cc08a; --short: #f08a4b; --accent: #4cc08a; --tint: #1a2a21; color-scheme: dark }}
* {{ box-sizing: border-box }}
body {{ background: var(--bg); color: var(--ink); font: 15px/1.6 var(--body); }}
.wrap {{ max-width: 1180px; margin: 0 auto; padding-block: 48px 96px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: flex; flex-direction: column; gap: 72px }}
h1, h2, h3, h4 {{ font-family: var(--display); letter-spacing: -0.02em; text-wrap: balance; margin: 0 }}
h1 {{ font-size: clamp(34px, 5vw, 54px); line-height: 1.04; font-weight: 800; max-width: 16ch }}
h2 {{ font-size: 26px; line-height: 1.15; font-weight: 700 }}
p {{ margin: 0 }}
.eyebrow {{ font: 500 12px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--ink-3) }}
header {{ display: flex; flex-direction: column; gap: 18px }}
.lead {{ font-size: 18px; color: var(--ink-2); max-width: 64ch }}
.numbers {{ display: flex; flex-wrap: wrap; gap: 10px 28px; margin-top: 6px; font: 500 13px/1.4 var(--mono); color: var(--ink-2) }}
.numbers b {{ color: var(--ink); font-weight: 500 }}
section > .sec-head {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 24px; max-width: 70ch }}
section > .sec-head p {{ color: var(--ink-2) }}
.findings {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px }}
@media (max-width: 1100px) {{ .findings {{ grid-template-columns: repeat(2, minmax(0, 1fr)) }} .findings .finding:first-child {{ grid-column: 1 / -1 }} }}
@media (max-width: 620px) {{ .findings {{ grid-template-columns: minmax(0, 1fr) }} }}
.finding {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 18px 18px 20px; display: flex; flex-direction: column; gap: 8px }}
.finding h3 {{ font-size: 17px; line-height: 1.3 }}
.finding p {{ color: var(--ink-2); font-size: 14.5px }}
.legend {{ display: flex; gap: 18px; font-size: 13px; color: var(--ink-2); margin-bottom: 14px }}
.legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; vertical-align: -1px }}
.fams {{ display: grid; gap: 10px }}
.fam {{ display: grid; grid-template-columns: 200px 1fr; gap: 16px; align-items: center }}
.fam-name {{ font-weight: 500; font-size: 14px }}
.bars {{ display: grid; gap: 4px }}
.bar {{ position: relative; height: 18px; background: var(--line); border-radius: 3px; overflow: hidden; display: flex; align-items: center }}
.bar .fill {{ position: absolute; inset: 0 auto 0 0; border-radius: 3px }}
.fill.long, i.long, .legend .long {{ background: var(--long) }}
.fill.short, i.short, .legend .short {{ background: var(--short) }}
.bar b {{ position: relative; margin-left: auto; padding-right: 6px; font: 500 11.5px/1 var(--mono); color: var(--ink) }}
.rows {{ display: flex; flex-direction: column }}
.row {{ display: grid; grid-template-columns: minmax(0, 280px) minmax(0, 1fr); gap: 10px 28px; padding: 22px 0; border-top: 1px solid var(--line) }}
.row-head {{ grid-column: 1 / -1; display: flex; align-items: baseline; gap: 12px }}
.rank {{ font: 500 13px/1 var(--mono); color: var(--ink-3); min-width: 2ch; font-variant-numeric: tabular-nums }}
.row-head h3 {{ font-size: 19px }}
.row-stats {{ display: flex; flex-direction: column; gap: 10px; min-width: 0 }}
.stat {{ display: grid; grid-template-columns: 82px 52px 1fr; align-items: center; gap: 10px }}
.stat .k {{ font-size: 13px; color: var(--ink-2) }}
.stat .v {{ font: 500 15px/1 var(--mono); font-variant-numeric: tabular-nums }}
.stat .v small {{ color: var(--ink-3); font-size: 11px }}
.mini {{ height: 6px; background: var(--line); border-radius: 3px; overflow: hidden }}
.mini i {{ display: block; height: 100% }}
.note {{ font-size: 13px; color: var(--ink-3); line-height: 1.5 }}
.row-shots {{ display: flex; gap: 10px; align-items: flex-start; flex-wrap: wrap; min-width: 0 }}
.shot {{ margin: 0; display: flex; flex-direction: column; gap: 5px }}
.shot img {{ display: block; border-radius: 6px; background: var(--line); object-fit: cover }}
.shot.wide img {{ width: 260px; aspect-ratio: 16/9 }}
.shot.tall img {{ width: 112px; aspect-ratio: 9/16 }}
.shot figcaption {{ font-size: 11.5px; color: var(--ink-3); max-width: 260px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis }}
.shot.tall figcaption {{ max-width: 112px }}
.group {{ display: flex; flex-direction: column; gap: 10px; margin-top: 36px }}
.group-head {{ display: flex; align-items: baseline; gap: 10px }}
.group-head h3 {{ font-size: 21px }}
.count {{ font: 500 13px/1 var(--mono); color: var(--ink-3) }}
.group-about {{ color: var(--ink-2); max-width: 70ch; font-size: 14.5px }}
.items {{ list-style: none; padding: 0; margin: 8px 0 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 12px }}
.item {{ background: var(--panel); border: 1px solid var(--line); border-radius: 10px; padding: 12px; display: grid; grid-template-columns: 128px minmax(0, 1fr); gap: 14px; align-items: start }}
.item .shot.sm img {{ width: 128px; aspect-ratio: 16/9 }}
.item .shot.sm.tall img {{ width: 64px; aspect-ratio: 9/16 }}
.item .shot.sm figcaption {{ display: none }}
.noshot {{ width: 128px; aspect-ratio: 16/9; border-radius: 6px; border: 1px dashed var(--line) }}
.item-body {{ display: flex; flex-direction: column; gap: 6px; min-width: 0 }}
.item-top {{ display: flex; align-items: baseline; gap: 8px }}
.num {{ font: 500 11.5px/1 var(--mono); color: var(--ink-3) }}
.item h4 {{ font-size: 15.5px; line-height: 1.3 }}
.item p {{ font-size: 13.5px; color: var(--ink-2); line-height: 1.5 }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px }}
.chip {{ font: 500 11px/1 var(--mono); padding: 5px 7px; border-radius: 4px; border: 1px solid var(--line); color: var(--ink-2) }}
.chip.ev.strong {{ background: var(--tint); border-color: transparent; color: var(--accent) }}
.chip.ev.once {{ color: var(--ink-3); border-style: dashed }}
.method {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 24px 40px }}
.method div {{ display: flex; flex-direction: column; gap: 6px }}
.method h3 {{ font-size: 15px }}
.method p, .method li {{ color: var(--ink-2); font-size: 14px }}
.method ul {{ margin: 0; padding-left: 18px }}
.ask {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 26px; display: flex; flex-direction: column; gap: 12px; max-width: 760px }}
.ask p, .ask li {{ color: var(--ink-2) }}
.ask ol {{ margin: 0; padding-left: 20px; display: grid; gap: 6px }}
@media (max-width: 760px) {{
  .row {{ grid-template-columns: minmax(0, 1fr) }}
  .fam {{ grid-template-columns: 1fr; gap: 6px }}
  .shot.wide img {{ width: min(260px, 100%) }}
  .row-shots .shot.wide {{ flex: 1 1 100% }}
  .row-shots .shot.wide img {{ width: 100% }}
  .items {{ grid-template-columns: minmax(0, 1fr) }}
  .item {{ grid-template-columns: 96px minmax(0, 1fr) }}
  .item .shot.sm img, .noshot {{ width: 96px }}
}}
</style>
<div class="wrap">
<header>
  <span class="eyebrow">Component research · GTA niche · Nov 2026</span>
  <h1>What top GTA videos put on screen</h1>
  <p class="lead">We took the most-viewed GTA 5, GTA Online, GTA RP, San Andreas, RDR2 and Cyberpunk videos of the past year, pulled frames through each one and logged every graphic an editor added. The game's own HUD and subtitles don't count. This page ranks what came up again and again, then turns it into a 60-component library for you to approve.</p>
  <div class="numbers"><span><b>{analysed["yt-long"]}</b> long-form YouTube</span><span><b>{analysed["yt-short"]}</b> YouTube Shorts</span><span><b>{analysed["tiktok"]}</b> TikToks</span><span><b>{n_graphics}</b> graphics logged</span><span><b>{sum(analysed.values())}</b> videos, top by views</span></div>
</header>

<section>
  <div class="sec-head"><span class="eyebrow">What the data says</span><h2>Five findings</h2></div>
  <div class="findings">
    <div class="finding"><h3>Long-form carries the graphics</h3><p>{long_heavy} of {NL} long-form videos are medium or heavily edited. {short_light} of {NS} top shorts have light editing or none. Most viral GTA shorts are raw clips or cinematic edits with a hook title, captions and a handle.</p></div>
    <div class="finding"><h3>The everyday kit is small and constant</h3><p>A subscribe ask, an end screen, captions, a hook title, a handle, hit transitions, a title sting and a facecam or avatar. These turn up across every format and both lengths.</p></div>
    <div class="finding"><h3>Challenge videos run on progress graphics</h3><p>"Upgrading to X", "Level 1 to 1,000,000" and "$1 to $1B" videos all keep a meter, ladder, level or cash counter on screen the whole time. Price tags and collectible trackers come with them.</p></div>
    <div class="finding"><h3>Essays and lists run on evidence</h3><p>Any Austin, BreeZe, OnADock and bizly use footage cards, web screenshots, social posts, map routes, comparison splits, list numbers and source tags, in one consistent style per channel.</p></div>
    <div class="finding"><h3>Editors rebuild game UI</h3><p>Character and weapon wheels, mission HUDs, HUD insets and status banners get recreated to explain a mechanic or land a joke. They need fictional styling here: no Rockstar logos or fonts.</p></div>
  </div>
</section>

<section>
  <div class="sec-head"><span class="eyebrow">By family</span><h2>Share of videos using each family</h2><p>Each family counts a video once, however many of its components the video uses.</p></div>
  <div class="legend"><span><i class="long"></i>Long-form ({NL})</span><span><i class="short"></i>Short-form ({NS}: Shorts + TikTok)</span></div>
  <div class="fams">{"".join(fam_html)}</div>
</section>

<section>
  <div class="sec-head"><span class="eyebrow">Ranked</span><h2>Every component seen in two or more videos</h2><p>Ranked by share of long-form plus share of short-form, lightly weighted by views. The frames are the analysts' cleanest example from the highest-viewed videos, one per channel.</p></div>
  <div class="rows">{"".join(rank_html)}</div>
</section>

<section>
  <div class="sec-head"><span class="eyebrow">Proposal</span><h2>The 60-component library</h2><p>Each component comes from the ranking above. Each one notes how many sampled videos used it and which frame shapes it ships in. Every component runs on the user's own clips, the way the AI library does.</p></div>
  {"".join(prop_html)}
</section>

<section>
  <div class="sec-head"><span class="eyebrow">Method</span><h2>How this was counted</h2></div>
  <div class="method">
    <div><h3>Sample</h3><p>YouTube searches for 20 GTA-niche queries, sorted by views and filtered to the past year. The sample took the top long-form video per channel, the top Shorts from 9 GTA hashtags and the top TikToks from 10 hashtags, one per creator. The Hindi "Franklin and Shinchan" mod format was capped at 8 videos so one format couldn't fill the long-form list.</p></div>
    <div><h3>Frames</h3><p>Long-form: every 4 s through the first 150 s, a minute at 35% and at 65%, and the last 75 s. Shorts and TikToks: every 1.5 s, start to finish. Six analysts read every contact sheet against one shared list of component types.</p></div>
    <div><h3>What's left out</h3><ul><li>Six long-form videos over 40 minutes were skipped to keep download cost down. They include Wanted ⭐ "100 Players" and Techno Gamerz.</li><li>Jelly's "I Spent 100 Days in REALISTIC GTA 5" failed to download twice, so no "100 days" video is in the sample and there is no evidence yet for a day counter.</li><li>Native game HUD, game subtitles and in-game menus.</li><li>App UI (TikTok buttons, YouTube player).</li></ul></div>
    <div><h3>Limits</h3><p>Analysts sometimes couldn't tell a game mod effect from an editor's overlay; those calls are noted in the per-video files. A component seen once is kept only when it belongs to a format the data does support.</p></div>
  </div>
</section>

<section class="ask">
  <span class="eyebrow">Your call</span><h2>Before anything gets built</h2>
  <ol><li>Cut or add components on the list above.</li><li>Choose whether to build all 60 in both 16:9 and 9:16 where marked, or start with the 27 everyday ones.</li><li>Then each component gets prototyped and checked against its evidence frames before the full run.</li></ol>
</section>
</div>
'''
(OUT / "index.html").write_text(page)
print("items", total, "ranked", len(ranked), "images", len(list((OUT / "img").glob("*.jpg"))))
