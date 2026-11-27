# research/samples/

`viral_sample.json` is a **synthetic** sample for `research/viral.py --dry` (no keys, no network). Every id, account, number and text in it is made up; no real post is quoted. Its shape matches each source's raw output so the normalisers are exercised too:
`{"_note", "now": ISO time the window is measured from, "x": [Apify apidojo~tweet-scraper items], "tiktok": [clockworks~tiktok-scraper items], "youtube": [research/scrapers/yt_meta.py records]}`.
It contains one clip reposted twice (an X repost with "via @…" and a vertical TikTok copy), a vertical meme-page repost, a hashtag-spam repost, a 57-minute compilation and one post outside the week window, so the dedupe, raw-ness and window rules all show up.

Run: `python3 research/viral.py --dry research/samples/viral_sample.json --window week` → 13 found, 1 outside the window, 10 ranked; the gas-station clip ranks #1 as the raw 1920×1080 X upload with its 2 reposts merged under it.
