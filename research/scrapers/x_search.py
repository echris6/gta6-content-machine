"""Search X for viral videos via Apify apidojo/tweet-scraper. Token only ever sent as a header.
Usage: APIFY_TOKEN=... x_search.py out.json "query 1" "query 2" ..."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); from lib.keys import key
import json, os, sys, urllib.request
out, qs = sys.argv[1], sys.argv[2:]
body = {"searchTerms": qs, "sort": "Top", "maxItems": 60 * len(qs), "onlyVideo": True, "tweetLanguage": "en"}
req = urllib.request.Request("https://api.apify.com/v2/acts/apidojo~tweet-scraper/run-sync-get-dataset-items?timeout=280",
    data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {key('APIFY_TOKEN')}", "Content-Type": "application/json"})
items = json.load(urllib.request.urlopen(req, timeout=300))
json.dump(items, open(out, "w"))
print(len(items), "items")
