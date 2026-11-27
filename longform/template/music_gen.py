#!/usr/bin/env python3
"""ElevenLabs music with a composition plan (section durations fix where the drop lands), instrumental, owned by the account.
usage: python3 music_gen.py OUTNAME assets/music/plan_OUTNAME.json   -> assets/music/OUTNAME.mp3
A plan is {"positive_global_styles": [...], "negative_global_styles": [...], "sections": [{"section_name", "positive_local_styles",
"negative_local_styles", "duration_ms", "lines": []}]}; see assets/music/plan_example.json. One cue per act (hook, then one every
3-5 chapters); build.py's `cue` per chapter places them and mix.py crossfades them (1.6 s, equal power).
Key from the repo .env via lib.keys (ELEVENLABS_API_KEY), header only. Cost: billed per generated minute on your plan; the
example film used four cues of 90-210 s."""
import json, sys, os, urllib.request, urllib.error
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT); from lib.keys import key
name, planf = sys.argv[1], sys.argv[2]
body = {"composition_plan": json.load(open(planf)), "model_id": "music_v1"}
req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128", data=json.dumps(body).encode(),
                             headers={"xi-api-key": key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}, method="POST")
try:
    r = urllib.request.urlopen(req, timeout=400); data = r.read()
except urllib.error.HTTPError as e:
    print(name, "HTTP", e.code, e.read()[:400]); sys.exit(1)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "music", name + ".mp3")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "wb").write(data); print(name, "ok", len(data), "bytes ->", os.path.relpath(out))
