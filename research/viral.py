#!/usr/bin/env python3
"""Find viral GTA 6 clips posted in a time window (X, TikTok, YouTube), rank them, and download the one you pick.

usage:
  python3 research/viral.py --window day|week|month [--platforms x,tiktok,youtube]
                            [--queries research/queries/viral_gta6.txt] [--min-views N] [--limit 20]
                            [--out research/out/viral-<date>-<window>.json]
  python3 research/viral.py --dry research/samples/viral_sample.json --window week     # no keys, no network
  python3 research/viral.py --window week --pick 3        # download #3 of the newest week queue -> shortform/inbox/
  python3 research/viral.py --print research/out/viral-2026-11-27-week.json            # re-print a saved queue

Pipeline: dated searches per platform -> one normalised schema -> window filter -> dedupe (same media file, or the
same clip reposted across accounts/platforms) -> score -> ranked table + JSON queue.

Normalised item (every platform):
  {platform, id, url, author, followers, posted_at (ISO UTC), views, likes, reposts, comments, duration (s),
   width, height, media_url (best raw mp4 variant; null for TikTok/YouTube, which download through Apify), text}
Queue item adds: rank, score, parts {vph, eng, outlier, raw}, raw_notes [why raw/repost], age_h, dupes [{platform,id,url,author,views}].

Scores (all logged in `parts`, so a ranking can be argued with):
  vph     log10(1 + views per hour since posting)                 velocity: what is moving right now
  outlier 0.75 * log10(1 + views / max(followers, 1000))         a clip that beat its account's reach
  eng     8 * min(engagement rate, 0.25), (likes+reposts+comments)/views
  raw     -1.5 .. +1.5: + 16:9 landscape, + 1080p, + 15-180 s; - vertical/caption-bar reposts, - "via/credit/follow for more"
          text, - hashtag spam, - compilations > 5 min. The editor wants the RAW upload, not a repost (see shortform/README.md).
  score = vph + outlier + eng + raw

Costs: X via Apify apidojo~tweet-scraper (billed per result, up to 60 per query); TikTok via clockworks~tiktok-scraper
(~$1.70 per 1,000 results); YouTube search/metadata via yt-dlp (free, metadata only); YouTube media via Apify
epctex~youtube-video-downloader (~$0.03-0.6 per video). A default week run is ~5 X queries x 60 + 5 TikTok x 50 results.
"""
import argparse, glob, json, math, os, re, subprocess, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCR = ROOT / "research" / "scrapers"
OUTDIR = ROOT / "research" / "out"
CACHE = ROOT / "research" / "cache" / "viral"
INBOX = ROOT / "shortform" / "inbox"
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(SCR))

# window -> search volume. Also documented in research/cadence.md.
WINDOWS = {
    #         hours  X min_faves  TikTok per-page  YouTube upload filter (2 today, 3 this week, 4 this month)  default limit
    "day":   dict(hours=24,  min_faves=1000,  tt_per_page=30,  yt_upload=2, limit=10, min_views=100_000),
    "week":  dict(hours=168, min_faves=3000,  tt_per_page=50,  yt_upload=3, limit=20, min_views=300_000),
    "month": dict(hours=720, min_faves=10000, tt_per_page=100, yt_upload=4, limit=40, min_views=1_000_000),
}
REPOST_CUES = re.compile(r"\b(via|credit|credits|cr|repost|reposted|follow (?:me |us )?for more|link in bio|full video|"
                         r"clipped by|source|part \d+|compilation|subscribe)\b|\(@\w+\)|via @\w+", re.I)


# ---------------------------------------------------------------- queries
def read_queries(path):
    plain, tags = [], []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        (tags if line.startswith("tag:") else plain).append(line[4:].strip().lstrip("#") if line.startswith("tag:") else line)
    return plain, tags


def build_queries(window, plain, tags, now):
    W = WINDOWS[window]; since = (now - timedelta(hours=W["hours"])).strftime("%Y-%m-%d")
    xq = [f'{q} filter:videos min_faves:{W["min_faves"]} since:{since} -filter:replies' for q in plain + [f"#{t}" for t in tags]]
    return {"since": since, "x": xq, "tiktok": {"hashtags": tags, "queries": plain, "per_page": W["tt_per_page"]},
            "youtube": {"queries": plain, "upload": W["yt_upload"], "band": "short"}}


# ---------------------------------------------------------------- normalisers
def _dims_from_url(u):
    m = re.search(r"/(\d{2,4})x(\d{2,4})/", u or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def norm_x(t):
    media = [m for m in ((t.get("extendedEntities") or {}).get("media") or t.get("media") or []) if isinstance(m, dict) and m.get("video_info")]
    if not media: return None
    m = media[0]; vi = m["video_info"]
    mp4 = [v for v in vi.get("variants", []) if v.get("content_type") == "video/mp4" and v.get("url")]
    best = max(mp4, key=lambda v: v.get("bitrate") or 0) if mp4 else None
    w, h = _dims_from_url(best["url"]) if best else (None, None)
    oi = m.get("original_info") or {}
    w, h = w or oi.get("width"), h or oi.get("height")
    a = t.get("author") or {}
    try: posted = datetime.strptime(t["createdAt"], "%a %b %d %H:%M:%S %z %Y").astimezone(timezone.utc).isoformat()
    except (KeyError, ValueError): posted = None
    mid = re.search(r"(?:ext_tw_video|amplify_video|tweet_video)/(\d+)", best["url"]).group(1) if best and re.search(r"(?:ext_tw_video|amplify_video|tweet_video)/(\d+)", best["url"]) else None
    return {"platform": "x", "id": str(t.get("id")), "url": t.get("url") or t.get("twitterUrl"), "author": a.get("userName"),
            "followers": a.get("followers"), "posted_at": posted, "views": t.get("viewCount"), "likes": t.get("likeCount"),
            "reposts": (t.get("retweetCount") or 0) + (t.get("quoteCount") or 0), "comments": t.get("replyCount"),
            "duration": round(vi["duration_millis"] / 1000, 2) if vi.get("duration_millis") else None, "width": w, "height": h,
            "media_url": best["url"] if best else None, "text": t.get("fullText") or t.get("text") or "", "_media_id": mid}


def norm_tiktok(it):
    if "platform" in it: return it   # already normalised by research/scrapers/tiktok_search.py
    from tiktok_search import norm
    return norm(it)


def norm_youtube(d):
    ud = d.get("upload_date")
    posted = datetime.strptime(ud, "%Y%m%d").replace(hour=12, tzinfo=timezone.utc).isoformat() if ud else None
    return {"platform": "youtube", "id": d["id"], "url": f"https://www.youtube.com/shorts/{d['id']}" if (d.get("duration") or 999) <= 180
            else f"https://www.youtube.com/watch?v={d['id']}", "author": d.get("channel"), "followers": d.get("channel_follower_count"),
            "posted_at": posted, "views": d.get("view_count"), "likes": d.get("like_count"), "reposts": None,
            "comments": d.get("comment_count"), "duration": d.get("duration"), "width": d.get("width"), "height": d.get("height"),
            "media_url": None, "text": d.get("title") or "", "_date_only": True}


# ---------------------------------------------------------------- live fetchers (need keys / network)
def fetch_x(queries, stamp):
    f = CACHE / f"x-{stamp}.json"
    if not f.exists():
        subprocess.run([sys.executable, str(SCR / "x_search.py"), str(f), *queries], check=True)
    return json.loads(f.read_text())


def fetch_tiktok(spec, since, stamp):
    f = CACHE / f"tiktok-{stamp}.json"
    if not f.exists():
        from tiktok_search import search
        search(str(f), spec["hashtags"], spec["queries"], spec["per_page"], since=since, raw=str(CACHE / f"tiktok-{stamp}.raw.json"))
    return json.loads(f.read_text())


def fetch_youtube(spec, stamp, enrich=25):
    from yt_search import sp, BANDS
    import urllib.parse
    ids = []
    for q in spec["queries"]:
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}&sp={urllib.parse.quote(sp(BANDS[spec['band']], spec['upload']))}"
        r = subprocess.run(["yt-dlp", url, "--flat-playlist", "-J", "--playlist-end", "40", "--no-warnings"], capture_output=True, text=True, timeout=240)
        if r.returncode or not r.stdout.strip():
            print(f"youtube search failed for {q!r}: {r.stderr[-200:]}", file=sys.stderr); continue
        ents = json.loads(r.stdout).get("entries", [])
        ents.sort(key=lambda e: -(e.get("view_count") or 0))
        ids += [e["id"] for e in ents[:enrich] if e.get("id") and e["id"] not in ids]
    if not ids: return []
    idf = CACHE / f"youtube-{stamp}.ids"; idf.write_text("\n".join(ids))
    meta = CACHE / "yt_meta"
    subprocess.run([sys.executable, str(SCR / "yt_meta.py"), str(idf), str(meta), "shorts"], check=True)   # metadata only, free
    return [json.loads((meta / f"{i}.json").read_text()) for i in ids if (meta / f"{i}.json").exists()]


# ---------------------------------------------------------------- scoring
def raw_score(it):
    s, notes = 0.0, []
    w, h, d = it.get("width"), it.get("height"), it.get("duration")
    if w and h:
        ar = w / h
        if 1.7 <= ar <= 1.82: s += 0.6; notes.append("16:9")
        elif ar > 1.2: s += 0.3; notes.append("landscape")
        else: s -= 0.6; notes.append("vertical (likely a cropped/caption-bar repost)")
        if min(w, h) >= 1080: s += 0.3; notes.append("1080p")
        elif min(w, h) < 720: s -= 0.3; notes.append(f"low-res {w}x{h}")
    if d:
        if 15 <= d <= 180: s += 0.3; notes.append(f"{d:.0f}s clip")
        elif d < 8: s -= 0.4; notes.append(f"only {d:.0f}s")
        elif d > 300: s -= 0.8; notes.append(f"{d / 60:.0f} min (compilation/stream, not a clip)")
    txt = it.get("text") or ""
    cues = sorted({m.group(0).lower() for m in REPOST_CUES.finditer(txt)})
    if cues: s -= 0.6; notes.append("repost cues: " + ", ".join(cues))
    if txt.count("#") >= 5: s -= 0.3; notes.append("hashtag spam")
    return max(-1.5, min(1.5, s)), notes


def score(it, now):
    posted = datetime.fromisoformat(it["posted_at"].replace("Z", "+00:00"))
    age_h = max(1.0, (now - posted).total_seconds() / 3600)
    views = it.get("views") or 0
    if not views and it.get("likes"): views = it["likes"] * 25; it["views_estimated"] = True   # X sometimes omits views
    inter = sum((it.get(k) or 0) for k in ("likes", "reposts", "comments"))
    eng = inter / views if views else 0
    outlier = views / max(it.get("followers") or 0, 1000)
    raw, notes = raw_score(it)
    parts = {"vph": round(math.log10(1 + views / age_h), 3), "outlier": round(0.75 * math.log10(1 + outlier), 3),
             "eng": round(8 * min(eng, 0.25), 3), "raw": round(raw, 3)}
    it.update(age_h=round(age_h, 1), views_per_hour=round(views / age_h), engagement=round(eng, 4), outlier_x=round(outlier, 2),
              parts=parts, raw_notes=notes, score=round(sum(parts.values()), 3))
    return it


# ---------------------------------------------------------------- dedupe
def _words(t):
    return {w for w in re.findall(r"[a-z0-9]{3,}", (t or "").lower()) if w not in {"gta", "the", "and", "this", "synthetic", "with", "for"}}


def same_clip(a, b):
    if a.get("_media_id") and a.get("_media_id") == b.get("_media_id"): return True    # the same uploaded file on X
    if a.get("duration") and b.get("duration") and abs(a["duration"] - b["duration"]) <= 0.6:
        wa, wb = _words(a["text"]), _words(b["text"])
        if wa and wb and len(wa & wb) / len(wa | wb) >= 0.3: return True                 # same length + same caption words
    return False


def dedupe(items):
    """Group reposts; the group's representative is the rawest copy (raw score, then resolution, then views)."""
    groups = []
    for it in items:
        g = next((g for g in groups if any(same_clip(it, o) for o in g)), None)
        (g.append(it) if g else groups.append([it]))
    out = []
    for g in groups:
        g.sort(key=lambda i: (i["parts"]["raw"], (i.get("height") or 0) * (i.get("width") or 0), i.get("views") or 0), reverse=True)
        rep = dict(g[0]); best = max(i["score"] for i in g)
        if best > rep["score"]: rep["score_group_best"] = best   # a repost out-scored the raw copy; the raw copy is still what you download
        rep["dupes"] = [{k: o.get(k) for k in ("platform", "id", "url", "author", "views")} for o in g[1:]]
        rep["total_views"] = sum(o.get("views") or 0 for o in g)
        out.append(rep)
    return out


# ---------------------------------------------------------------- output
def fmt_n(n):
    if n is None: return "-"
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


def table(items):
    print(f"{'#':>2}  {'score':>5}  {'plat':7} {'views':>6} {'age':>5} {'v/h':>6} {'eng':>5} {'out×':>6} {'raw':>5}  {'WxH':9} {'dur':>4}  {'author':22} text")
    for it in items:
        wh = f"{it.get('width') or '?'}x{it.get('height') or '?'}"
        print(f"{it['rank']:>2}  {max(it['score'], it.get('score_group_best', 0)):5.2f}  {it['platform']:7} {fmt_n(it.get('views')):>6} "
              f"{it['age_h']:4.0f}h {fmt_n(it['views_per_hour']):>6} {it['engagement'] * 100:4.1f}% {it['outlier_x']:6.1f} {it['parts']['raw']:+5.1f}  "
              f"{wh:9} {(it.get('duration') or 0):4.0f}  {(it.get('author') or '')[:22]:22} {(it.get('text') or '')[:48]}"
              + (f"  [+{len(it['dupes'])} reposts]" if it.get("dupes") else ""))


def rank(items, window, now, min_views, limit):
    since = now - timedelta(hours=WINDOWS[window]["hours"])
    keep, dropped = [], {"no_video_or_date": 0, "outside_window": 0, "under_min_views": 0}
    for it in items:
        if not it or not it.get("posted_at"): dropped["no_video_or_date"] += 1; continue
        p = datetime.fromisoformat(it["posted_at"].replace("Z", "+00:00"))
        slack = timedelta(hours=12) if it.get("_date_only") else timedelta(0)   # YouTube gives a date, not a time
        if p + slack < since: dropped["outside_window"] += 1; continue
        if (it.get("views") or 0) < min_views and not (not it.get("views") and (it.get("likes") or 0) * 25 >= min_views):
            dropped["under_min_views"] += 1; continue
        keep.append(score(it, now))
    ranked = sorted(dedupe(keep), key=lambda i: -max(i["score"], i.get("score_group_best", 0)))[:limit]
    for n, it in enumerate(ranked, 1):
        it["rank"] = n
        for k in [k for k in it if k.startswith("_")]: it.pop(k)
    return ranked, dropped


# ---------------------------------------------------------------- pick / download
def latest_queue(window):
    qs = sorted(glob.glob(str(OUTDIR / f"viral-*-{window}.json")), key=os.path.getmtime)
    return qs[-1] if qs else None


def slug(it):
    return re.sub(r"[^a-z0-9]+", "-", f"{it['platform']}-{it['author'] or 'clip'}-{it['id'][-6:]}".lower()).strip("-")


def pick(queue_path, n):
    Q = json.loads(Path(queue_path).read_text())
    if Q.get("dry"): sys.exit("this queue came from a --dry sample: its media URLs are fake. Run a live search first.")
    it = next((i for i in Q["items"] if i["rank"] == n), None)
    if not it: sys.exit(f"no #{n} in {queue_path} ({len(Q['items'])} items)")
    INBOX.mkdir(parents=True, exist_ok=True); name = slug(it); f = INBOX / f"{name}.mp4"
    if it["platform"] == "x":
        # curl is much faster than urllib on X's CDN; no key needed for public media
        subprocess.run(["curl", "-sL", "--fail", "-o", str(f), it["media_url"]], check=True)
    elif it["platform"] == "tiktok":
        from tiktok_search import download
        got = download(it["url"], str(INBOX)); os.replace(got, f)
    else:
        subprocess.run([sys.executable, str(SCR / "yt_download.py"), str(INBOX), "1080", it["id"]], check=True)
        os.replace(INBOX / f"yt-{it['id']}.mp4", f)
    (INBOX / f"{name}.json").write_text(json.dumps({**it, "queue": os.path.relpath(queue_path, ROOT)}, indent=1))
    print(f"\ndownloaded #{n} -> {os.path.relpath(f, ROOT)}  ({f.stat().st_size // 1_000_000} MB)")
    print("credit line for the post:", f"clip: @{it['author']} on {it['platform']} ({it['url']})")
    print(f"\nnext:\n  python3 shortform/new_short.py {os.path.relpath(f, ROOT)} --id {name}\n  (or ./machine short make {os.path.relpath(f, ROOT)} --id {name})")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Find, rank and download viral GTA 6 clips for Shorts.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("Pipeline:")[1])
    ap.add_argument("--window", choices=list(WINDOWS), default="week")
    ap.add_argument("--platforms", default="x,tiktok,youtube")
    ap.add_argument("--queries", default=str(ROOT / "research" / "queries" / "viral_gta6.txt"))
    ap.add_argument("--min-views", type=int, help="drop clips under this many views (default per window: day 100k, week 300k, month 1M)")
    ap.add_argument("--limit", type=int, help="rows in the queue (default per window: 10 / 20 / 40)")
    ap.add_argument("--out", help="queue JSON (default research/out/viral-<date>-<window>.json)")
    ap.add_argument("--dry", metavar="FILE", help="score a saved sample instead of searching (no keys, no network)")
    ap.add_argument("--now", help="reference time (ISO); default: the sample's `now` with --dry, else the clock")
    ap.add_argument("--pick", type=int, metavar="N", help="download clip N of the queue (--queue, else --out, else the newest for --window)")
    ap.add_argument("--queue", help="queue file for --pick / --print")
    ap.add_argument("--print", dest="show", metavar="QUEUE", help="print a saved queue and stop")
    ap.add_argument("--show-queries", action="store_true", help="print the dated searches this window would run, then stop")
    a = ap.parse_args()

    if a.show:
        Q = json.loads(Path(a.show).read_text()); table(Q["items"]); return
    if a.pick and not a.dry:
        q = a.queue or (a.out if a.out and os.path.exists(a.out) else None) or latest_queue(a.window)
        if not q: sys.exit(f"no queue for --window {a.window} yet: run `python3 research/viral.py --window {a.window}` first")
        pick(q, a.pick); return

    W = WINDOWS[a.window]; plats = [p.strip() for p in a.platforms.split(",") if p.strip()]
    min_views = W["min_views"] if a.min_views is None else a.min_views
    limit = a.limit or W["limit"]
    sample = json.loads(Path(a.dry).read_text()) if a.dry else None
    now = datetime.fromisoformat(a.now or (sample or {}).get("now") or datetime.now(timezone.utc).isoformat())
    if now.tzinfo is None: now = now.replace(tzinfo=timezone.utc)
    plain, tags = read_queries(a.queries)
    Qs = build_queries(a.window, plain, tags, now)
    if a.show_queries or a.dry:
        print(f"window {a.window}: since {Qs['since']} ({W['hours']} h before {now:%Y-%m-%d %H:%M} UTC), min views {fmt_n(min_views)}, limit {limit}")
        if "x" in plats: print("  X:", *Qs["x"], sep="\n    ")
        if "tiktok" in plats: print(f"  TikTok: hashtags {Qs['tiktok']['hashtags']}, queries {Qs['tiktok']['queries']}, {Qs['tiktok']['per_page']} per page; createTime >= {Qs['since']}")
        if "youtube" in plats: print(f"  YouTube: Shorts band (< 4 min), upload filter {W['yt_upload']} (2 today / 3 this week / 4 this month): {Qs['youtube']['queries']}")
        if a.show_queries: return
        print("  (dry run: scoring the saved sample, not searching)\n")

    items = []
    stamp = f"{now:%Y-%m-%d}-{a.window}"
    if not a.dry: CACHE.mkdir(parents=True, exist_ok=True)
    if "x" in plats:
        raw = sample["x"] if a.dry else fetch_x(Qs["x"], stamp)
        items += [n for n in (norm_x(t) for t in raw) if n]
    if "tiktok" in plats:
        raw = sample["tiktok"] if a.dry else fetch_tiktok(Qs["tiktok"], Qs["since"], stamp)
        items += [norm_tiktok(t) for t in raw]
    if "youtube" in plats:
        raw = sample["youtube"] if a.dry else fetch_youtube(Qs["youtube"], stamp)
        items += [norm_youtube(d) for d in raw]
    found = len(items)
    ranked, dropped = rank(items, a.window, now, min_views, limit)
    out = a.out or str(OUTDIR / f"viral-{now:%Y-%m-%d}-{a.window}{'-dry' if a.dry else ''}.json")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(), "now": now.isoformat(), "window": a.window,
                                     "since": Qs["since"], "platforms": plats, "queries": Qs, "min_views": min_views, "dry": bool(a.dry),
                                     "found": found, "dropped": dropped, "items": ranked}, indent=1))
    table(ranked)
    print(f"\n{found} found, dropped {dropped}, {len(ranked)} ranked -> {os.path.relpath(out, ROOT) if out.startswith(str(ROOT)) else out}")
    if not a.dry:
        print(f"pick one:  python3 research/viral.py --window {a.window} --pick N   (or ./machine short --window {a.window} --pick N)")


if __name__ == "__main__":
    main()
