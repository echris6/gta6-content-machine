#!/usr/bin/python3
"""Carry visual tags from an old shot split to a new split of the same video (same timeline).

usage: carry_tags.py OLD_AUTO.json NEW_AUTO.json OLD_TAGS.json [OLD_TAGS2.json ...] -o NEW_TAGS.json [--offset S]

For every old tag record, the old shot's mid-time (from OLD_AUTO) is looked up in NEW_AUTO: the new shot whose
[in, out] contains it inherits desc, subject, framing, follow, tod, flags, usable and hero. When several old shots
land in one new shot the longest-overlapping one wins (ties: the earlier). New shots that get nothing are listed
on stdout as "untagged" so they can be tagged from a grids.py review sheet. --offset shifts old times (new = old + S)
if the new file starts earlier/later than the old one.
"""
import argparse, json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('old_auto'); ap.add_argument('new_auto'); ap.add_argument('old_tags', nargs='+')
    ap.add_argument('-o', '--out', required=True); ap.add_argument('--offset', type=float, default=0.0)
    a = ap.parse_args()
    old = json.load(open(a.old_auto)); new = json.load(open(a.new_auto))
    tags = {}
    for f in a.old_tags: tags.update(json.load(open(f)))
    old_shots = {r['id']: r for r in old['shots']}
    new_shots = new['shots']
    best = {}   # new id -> (overlap, old id)
    for oid, t in tags.items():
        r = old_shots.get(oid)
        if r is None: continue
        mid = (r['in'] + r['out']) / 2 + a.offset
        for n in new_shots:
            if n['in'] <= mid < n['out'] or (mid >= n['in'] and n is new_shots[-1] and mid <= n['out']):
                ov = min(n['out'], r['out'] + a.offset) - max(n['in'], r['in'] + a.offset)
                if n['id'] not in best or ov > best[n['id']][0]: best[n['id']] = (ov, oid)
                break
    out, carried = {}, 0
    KEEP = ('subject', 'framing', 'follow', 'tod', 'desc', 'has_logo', 'has_title_card', 'has_hud', 'has_subtitles', 'usable', 'hero')
    for n in new_shots:
        if n['id'] in best:
            t = tags[best[n['id']][1]]
            out[n['id']] = {k: t[k] for k in KEEP if k in t}; carried += 1
    Path(a.out).write_text(json.dumps(out, indent=1))
    untagged = [n['id'] for n in new_shots if n['id'] not in out]
    print(f'old tags {len(tags)} -> carried into {carried}/{len(new_shots)} new shots; wrote {a.out}')
    print(f'untagged {len(untagged)}:', ' '.join(untagged))
    if untagged:
        first = next(n for n in new_shots if n['id'] == untagged[0])
        print(f'first untagged starts at {first["in"]:.1f} s')


if __name__ == '__main__':
    main()
