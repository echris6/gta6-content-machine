# research/queries/

`viral_gta6.txt`: the searches `research/viral.py` runs. One per line; `#` lines are comments; `tag:<name>` lines are hashtags (TikTok hashtag + X `#name`, skipped on YouTube); plain lines are X searches, TikTok search queries and YouTube Shorts-band searches. The window adds the date and engagement floor (`research/cadence.md`). Print the exact searches without running them: `python3 research/viral.py --window week --show-queries`.
