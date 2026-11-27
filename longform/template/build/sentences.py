#!/usr/bin/env python3
"""Print each chapter's sentences with their VO start/end times from a words table set, for keying the edit list.
usage: sentences.py [VO_SUBDIR] [chNN ...]      e.g. sentences.py r02 ch00 ch01   (default: assets/vo/chNN.words.json)"""
import json, glob, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:]]; sub = args.pop(0) if args and not args[0].startswith("ch") else ""
base = os.path.join(HERE, "assets/vo", sub)
files = [os.path.join(base, c + ".words.json") for c in args] or sorted(glob.glob(os.path.join(base, "ch*.words.json")))
for f in files:
    w = json.load(open(f)); print(f"== {os.path.basename(f)[:-11]}  ({len(w)} words, {w[-1]['e']:.1f} s)")
    cur = []
    for x in w:
        cur.append(x)
        if re.search(r"[.!?]$", x["w"].rstrip('"”’)')) or x is w[-1]:
            print(f"  {cur[0]['t']:6.2f}-{cur[-1]['e']:6.2f}  {' '.join(c['w'] for c in cur)}"); cur = []
