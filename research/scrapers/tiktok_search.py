#!/usr/bin/env python3
"""Search TikTok via Apify clockworks~tiktok-scraper and write normalised JSON. Token only ever sent as a header.

usage:
  python3 research/scrapers/tiktok_search.py OUT.json [--hashtags gta6,gtavi] [--queries "gta 6 funny" ...]
                                             [--per-page 30] [--since 2026-11-20] [--raw RAW.json]
  python3 research/scrapers/tiktok_search.py --download POST_URL OUTDIR     # fetch one video's mp4 (charged add-on)

Search: one actor run (run-sync-get-dataset-items) with {hashtags, searchQueries, resultsPerPage}. The date window
is applied here on createTime (the actor's own date filters are charged extras, so they are not used).
OUT.json = [{platform:"tiktok", id, url, author, followers, posted_at (ISO UTC), views, likes, reposts, comments,
             duration, width, height, media_url (null: TikTok needs --download), text, hashtags}]
--raw also saves the actor's untouched items.

Download: a second run with {postURLs:[URL], shouldDownloadVideos:true}; the mp4 lands in the actor's key-value
store and is fetched with the same header. Writes OUTDIR/tt-<id>.mp4.

Cost: pay per result, from about $1.70 per 1,000 results (Apify pricing page, 2026); downloads are a charged add-on
(see the actor's pricing tab). A 3-hashtag x 30 search is ~90 results, ~$0.15."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); from lib.keys import key
import argparse, json, os, urllib.request
from datetime import datetime, timezone

ACTOR = "https://api.apify.com/v2/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items?timeout=280"


def call(body, timeout=300):
    req = urllib.request.Request(ACTOR, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key('APIFY_TOKEN')}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def norm(it):
    a = it.get("authorMeta") or {}; v = it.get("videoMeta") or {}
    ts = it.get("createTime")
    posted = datetime.fromtimestamp(int(ts), timezone.utc).isoformat() if ts else it.get("createTimeISO")
    return {"platform": "tiktok", "id": str(it.get("id")), "url": it.get("webVideoUrl"),
            "author": a.get("name"), "followers": a.get("fans"), "posted_at": posted,
            "views": it.get("playCount"), "likes": it.get("diggCount"), "reposts": it.get("shareCount"),
            "comments": it.get("commentCount"), "duration": v.get("duration"), "width": v.get("width"), "height": v.get("height"),
            "media_url": (it.get("mediaUrls") or [None])[0], "text": it.get("text") or "",
            "hashtags": [h.get("name") for h in it.get("hashtags") or [] if isinstance(h, dict)]}


def search(out, hashtags, queries, per_page, since=None, raw=None):
    body = {"hashtags": hashtags, "searchQueries": queries, "resultsPerPage": per_page,
            "shouldDownloadVideos": False, "shouldDownloadCovers": False, "shouldDownloadSlideshowImages": False}
    items = call(body)
    if raw: json.dump(items, open(raw, "w"))
    rows = [norm(i) for i in items if i.get("id") and not i.get("isSlideshow") and not i.get("isAd")]
    if since:
        cut = datetime.fromisoformat(since).replace(tzinfo=timezone.utc) if len(since) == 10 else datetime.fromisoformat(since)
        rows = [r for r in rows if r["posted_at"] and datetime.fromisoformat(r["posted_at"].replace("Z", "+00:00")) >= cut]
    seen, uniq = set(), []
    for r in rows:
        if r["id"] not in seen: seen.add(r["id"]); uniq.append(r)
    json.dump(uniq, open(out, "w"), indent=1)
    print(f"{len(items)} items -> {len(uniq)} videos in window -> {out}")
    return uniq


def download(url, outdir):
    os.makedirs(outdir, exist_ok=True)
    items = call({"postURLs": [url], "shouldDownloadVideos": True, "resultsPerPage": 1}, timeout=600)
    if not items or not (items[0].get("mediaUrls") or []):
        sys.exit("no mediaUrls in the actor output (private/removed post, or the download add-on failed)")
    it = items[0]; f = os.path.join(outdir, f"tt-{it.get('id')}.mp4")
    req = urllib.request.Request(it["mediaUrls"][0], headers={"Authorization": f"Bearer {key('APIFY_TOKEN')}"})
    with urllib.request.urlopen(req, timeout=600) as r, open(f, "wb") as o:
        while chunk := r.read(1 << 20): o.write(chunk)
    print(f, os.path.getsize(f) // 1_000_000, "MB")
    return f


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--download":
        if len(sys.argv) != 4: sys.exit("usage: tiktok_search.py --download POST_URL OUTDIR")
        download(sys.argv[2], sys.argv[3]); sys.exit()
    ap = argparse.ArgumentParser(description="Search TikTok via Apify clockworks~tiktok-scraper (normalised JSON out).")
    ap.add_argument("out")
    ap.add_argument("--hashtags", default="gta6", help="comma-separated, without #")
    ap.add_argument("--queries", nargs="*", default=[])
    ap.add_argument("--per-page", type=int, default=30, help="results per hashtag/query (each result is billed)")
    ap.add_argument("--since", help="keep posts created at/after this date (YYYY-MM-DD or ISO)")
    ap.add_argument("--raw", help="also save the raw actor items here")
    a = ap.parse_args()
    search(a.out, [h.strip().lstrip("#") for h in a.hashtags.split(",") if h.strip()], a.queries, a.per_page, a.since, a.raw)
