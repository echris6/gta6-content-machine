# Cadence: how often to look for clips, and how much

`research/viral.py --window day|week|month` is the search. The scheduler that runs it on its own is **[planned]**: today you (or an agent) run it by hand, or put it in cron/launchd yourself with the lines below.

| Cadence | Window | Search floor | Queue | Shorts to make | When |
|---|---|---|---|---|---|
| daily | last 24 h | X `min_faves:1000`, TikTok 30/query, YouTube upload "today", ≥ 100k views | top 10 | 1–3 | every morning |
| weekly | last 7 days | X `min_faves:3000`, TikTok 50/query, YouTube "this week", ≥ 300k views | top 20 | 5–10 (a batch) | Monday |
| monthly | last 30 days | X `min_faves:10000`, TikTok 100/query, YouTube "this month", ≥ 1M views | top 40 | a themed series | 1st of the month |

The numbers live in `WINDOWS` at the top of `viral.py`; `--min-views` and `--limit` override them per run. `--show-queries` prints the exact searches without running them.

Cost per run (Apify, your account): X `apidojo~tweet-scraper` bills per result (up to 60 per query × 5 queries); TikTok `clockworks~tiktok-scraper` ~$1.70 per 1,000 results (a week run: 5 × 50 = 250 results ≈ $0.43). YouTube search/metadata is free (yt-dlp, metadata only). Raw results are cached in `research/cache/viral/` per date+window, so a re-run the same day costs nothing.

## Example schedules (you install these; nothing is installed for you)

cron (`crontab -e`), daily at 08:00, weekly Monday 08:30:
```
0 8 * * *  cd /path/to/gta6-content-machine && python3 research/viral.py --window day  >> research/out/cron.log 2>&1
30 8 * * 1 cd /path/to/gta6-content-machine && python3 research/viral.py --window week >> research/out/cron.log 2>&1
```

launchd (macOS), `~/Library/LaunchAgents/local.gta6.viral.plist`, then `launchctl load` it:
```xml
<plist version="1.0"><dict>
  <key>Label</key><string>local.gta6.viral</string>
  <key>WorkingDirectory</key><string>/path/to/gta6-content-machine</string>
  <key>ProgramArguments</key><array><string>/usr/bin/env</string><string>python3</string><string>research/viral.py</string><string>--window</string><string>day</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/path/to/gta6-content-machine/research/out/cron.log</string>
  <key>StandardErrorPath</key><string>/path/to/gta6-content-machine/research/out/cron.log</string>
</dict></plist>
```

The schedule only finds and ranks. Picking (`--pick N`) and editing stay with you: the editor decides which clip has a story.

[planned] The full design (CONTENT-MACHINE §3.1): quota per run, max Apify spend, creator allow/deny list, `review: auto|human`, media-hash dedupe, and running the Shorts pipeline per queued clip in parallel into a publish queue with title, caption and credit line.
