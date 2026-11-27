#!/usr/bin/python3
"""Word search over the footage library (footage/library/index.json).

usage: search.py "words" [--game gta6|gta5|rdr2] [--min-dur S] [--unused PATH] [--include-ref] [--allow-hud]
                         [--limit 20] [--sheet out.jpg]

Index text per shot = desc + subject tags + src.title + time_of_day + camera. Tokens are lower-cased and lightly
stemmed (trailing s/es/ing/ed); query words expand through a small synonym map (car -> vehicle/sedan/truck ...) and
difflib close matches (cutoff 0.85) catch typos.

Score per shot: desc token hit 1.0, subject hit 1.5, other field hit 0.5 (title / time of day / camera), the exact
query phrase in desc +2, hero*0.5, dur >= 2.5 s +0.5, has_hud -0.75 unless --allow-hud. Excluded: has_title_card,
has_logo, usable == false, and reference_only sources unless --include-ref. --min-dur drops shorter shots (default 0).

--unused PATH drops every id already used by an edit list (edit.py-style file: ids are parsed with
r'"((?:gta5|gta6|rdr2|x)-[a-z0-9-]+?-\\d{3})"') or a plan.json (shots[].id), plus their take-mates: consecutive
chunk_of_long_take shots of the same file whose out/in points touch (+-0.02 s), so a used long take drops whole.

Rows: rank  id  game  dur  src-key  desc  -> absolute thumb path.  --sheet writes a labelled contact sheet of the
top rows (grids.py tiling).
"""
import argparse, difflib, json, re, sys, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                     # the repo
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library')   # the library folder (env FOOTAGE_LIB overrides; relative = to the repo)
LIB = LIB if LIB.is_absolute() else ROOT / LIB
LIBREL = str(LIB.relative_to(ROOT)) if str(LIB).startswith(str(ROOT)) else str(LIB)
ID_RE = re.compile(r'"((?:gta5|gta6|rdr2|x)-[a-z0-9-]+?-\d{3})"')

# query word -> words that count as the same thing in the index (both sides are stemmed before matching)
SYNONYMS = {
    'car': ['vehicle', 'sedan', 'truck', 'convertible', 'suv', 'lowrider', 'van', 'coupe', 'muscle', 'supercar', 'drive', 'driving'],
    'cop': ['police', 'cruiser', 'officer', 'sheriff', 'lawman', 'pinkerton', 'law'],
    'police': ['cop', 'cruiser', 'officer', 'sheriff', 'lawman', 'law'],
    'bar': ['saloon', 'pub', 'counter', 'tavern', 'club'],
    'store': ['shop', 'register', 'counter', 'convenience', 'market', 'dealership'],
    'shop': ['store', 'register', 'counter', 'convenience', 'market'],
    'phone': ['cellphone', 'selfie', 'smartphone', 'screen', 'social-media', 'social'],
    'horse': ['riding', 'rider', 'mount', 'saddle', 'gallop', 'wagon', 'stagecoach'],
    'gun': ['rifle', 'pistol', 'weapon', 'shoot', 'shootout', 'revolver', 'shotgun', 'firing', 'muzzle', 'gunfight', 'gunman'],
    'swamp': ['marsh', 'airboat', 'mangrove', 'bayou', 'wetland', 'everglades'],
    'beach': ['shore', 'sand', 'surf', 'coast', 'coastline', 'ocean', 'pier', 'boardwalk'],
    'rain': ['storm', 'wet', 'puddle', 'rain-wet', 'rain-slick', 'weather-rain', 'weather-storm', 'thunder', 'lightning'],
    'night': ['neon', 'dark', 'moon', 'city-night', 'dusk', 'lamplit'],
    'day': ['sunny', 'daylight', 'city-day', 'noon'],
    'sunset': ['golden', 'golden-hour', 'dusk', 'orange', 'sundown'],
    'city': ['skyline', 'downtown', 'street', 'city-day', 'city-night', 'urban', 'avenue', 'highway'],
    'boat': ['yacht', 'speedboat', 'jetski', 'wake', 'ship', 'sail', 'canoe', 'airboat'],
    'plane': ['aircraft', 'jet', 'helicopter', 'biplane', 'cockpit', 'parachute', 'blimp'],
    'aircraft': ['plane', 'jet', 'helicopter', 'biplane', 'cockpit'],
    'face': ['npc-closeup', 'closeup', 'portrait', 'animation-closeup', 'expression'],
    'crowd': ['people', 'busy', 'party', 'club-party', 'packed', 'dancers', 'pedestrians'],
    'water': ['river', 'lake', 'sea', 'ocean', 'wave', 'reflective', 'shallows', 'wading', 'underwater', 'swim'],
    'forest': ['woods', 'pine', 'trees', 'woodland', 'jungle'],
    'mud': ['dirt', 'ruts', 'muddy', 'bog', 'trail'],
    'fire': ['flame', 'burning', 'explosion', 'blaze', 'smoke'],
    'explosion': ['explode', 'blast', 'fireball', 'fire'],
    'robbery': ['robbing', 'heist', 'rob', 'masked', 'vault', 'stickup', 'holdup'],
    'heist': ['robbery', 'vault', 'bank', 'crew', 'masked'],
    'deer': ['buck', 'wildlife', 'elk', 'game', 'hunting', 'hunt'],
    'animal': ['wildlife', 'deer', 'bear', 'wolf', 'gator', 'alligator', 'bison', 'bird', 'flamingo', 'dog', 'shark'],
    'camp': ['campfire', 'tent', 'gang', 'wagon'],
    'home': ['safehouse', 'apartment', 'house', 'mansion', 'interior', 'bedroom', 'living'],
    'motorbike': ['motorcycle', 'bike', 'biker', 'dirtbike', 'atv', 'quad'],
    'aerial': ['drone', 'overhead', 'top-down', 'flyover', 'vista', 'satellite', 'above'],
    'wet': ['rain', 'puddle', 'rain-wet', 'rain-slick', 'weather-rain', 'slick'],
    'scope': ['sniper', 'crosshair', 'aim', 'aiming', 'rifle', 'first-person'],
    'wildlife': ['animal', 'deer', 'bear', 'wolf', 'gator', 'alligator', 'bison', 'bird', 'horse'],
    'street': ['road', 'avenue', 'boulevard', 'highway', 'intersection', 'drive'],
}


def stem(t):
    if len(t) > 5 and t.endswith('ing'): t = t[:-3]
    elif len(t) > 4 and t.endswith('ed'): t = t[:-2]
    elif len(t) > 4 and t.endswith('ies'): t = t[:-3] + 'y'
    elif len(t) > 4 and t.endswith('es') and t[-3] in 'sxz': t = t[:-2]
    elif len(t) > 3 and t.endswith('s') and not t.endswith('ss'): t = t[:-1]
    return t


def toks(text):
    """lower-case tokens; hyphenated tags give both the whole tag and its parts."""
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9'-]*", text.lower()):
        w = w.strip("'-")
        if not w: continue
        out.append(stem(w))
        if '-' in w: out += [stem(p) for p in w.split('-') if p]
    return out


SYN = {stem(k): {stem(v) for v in vs} | {stem(k)} for k, vs in SYNONYMS.items()}
for k, vs in list(SYN.items()):            # make the map symmetric: a synonym also finds its head word
    for v in vs:
        SYN.setdefault(v, set()).add(k)


def expand(q_tokens, vocab):
    groups = []
    for t in q_tokens:
        g = {t} | SYN.get(t, set())
        if t not in vocab:
            g |= set(difflib.get_close_matches(t, vocab, n=3, cutoff=0.85))
        groups.append((t, g))
    return groups


def take_chains(shots):
    """id -> list of ids in the same continuous long take (consecutive chunk shots of one file whose out/in touch)."""
    chain_of, order = {}, sorted(shots, key=lambda s: (s['src']['file'], s['in']))
    chain = []
    for prev, cur in zip([None] + order[:-1], order):
        joined = (prev is not None and prev['chunk_of_long_take'] and cur['chunk_of_long_take']
                  and prev['src']['file'] == cur['src']['file'] and abs(prev['out'] - cur['in']) <= 0.02)
        if not joined:
            chain = []
        chain.append(cur['id'])
        for i in chain: chain_of[i] = chain
    return chain_of


def used_ids(path):
    text = Path(path).read_text()
    ids = set()
    if path.endswith('.json'):
        try:
            d = json.loads(text)
            for s in (d.get('shots') or []) if isinstance(d, dict) else []:
                if isinstance(s, dict) and s.get('id'): ids.add(s['id'])
        except json.JSONDecodeError:
            pass
    ids |= set(ID_RE.findall(text))
    return ids


def search(words, game=None, min_dur=0.0, unused=None, include_ref=False, allow_hud=False, limit=20, idx=None):
    if idx is None and not (LIB / 'index.json').exists(): sys.exit(f'no index at {LIB / "index.json"}: build the library (footage/README.md) or set FOOTAGE_LIB=footage/example')
    idx = idx or json.load(open(LIB / 'index.json'))
    shots = idx['shots']
    drop = set()
    if unused:
        chains = take_chains(shots)
        for i in used_ids(unused):
            drop.add(i); drop.update(chains.get(i, []))
    vocab = set()
    fields = {}
    for s in shots:
        f = {'desc': toks(s['desc']), 'subject': toks(' '.join(s['subject'])),
             'other': toks(' '.join([s['src']['title'], s['time_of_day']] + s['camera']))}
        fields[s['id']] = f
        for v in f.values(): vocab.update(v)
    q = toks(words)
    groups = expand(q, vocab)
    phrase = ' '.join(q)
    rows = []
    for s in shots:
        if game and s['game'] != game: continue
        if not s['usable'] or s['flags']['has_title_card'] or s['flags']['has_logo']: continue
        if s['src']['reference_only'] and not include_ref: continue
        if s['dur'] < min_dur or s['id'] in drop: continue
        f = fields[s['id']]
        desc, subj, other = set(f['desc']), set(f['subject']), set(f['other'])
        sc, hits = 0.0, 0
        for t, g in groups:
            if g & desc: sc += 1.0; hits += 1
            if g & subj: sc += 1.5; hits += 1
            if g & other: sc += 0.5; hits += 1
        if not hits: continue
        if phrase and phrase in ' '.join(f['desc']): sc += 2
        sc += s['hero'] * 0.5
        if s['dur'] >= 2.5: sc += 0.5
        if s['flags']['has_hud'] and not allow_hud: sc -= 0.75
        rows.append((sc, s))
    rows.sort(key=lambda r: (-r[0], r[1]['id']))
    return rows[:limit], groups, len(drop)


def src_key(sid):
    return sid.split('-', 1)[1].rsplit('-', 1)[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('words')
    ap.add_argument('--game', choices=['gta6', 'gta5', 'rdr2'])
    ap.add_argument('--min-dur', type=float, default=0.0)
    ap.add_argument('--unused', help='edit.py-style list or plan.json whose ids (and take-mates) are dropped')
    ap.add_argument('--include-ref', action='store_true', help='include reference_only sources (360p Extended Look)')
    ap.add_argument('--allow-hud', action='store_true', help='no penalty for has_hud')
    ap.add_argument('--limit', type=int, default=20)
    ap.add_argument('--sheet', help='write a labelled contact sheet of the results to this jpg')
    ap.add_argument('--json', action='store_true', help='print rows as JSON instead of text')
    a = ap.parse_args()
    rows, groups, ndrop = search(a.words, a.game, a.min_dur, a.unused, a.include_ref, a.allow_hud, a.limit)
    if a.json:
        print(json.dumps([{'rank': i + 1, 'score': round(sc, 2), 'id': s['id'], 'game': s['game'], 'dur': s['dur'], 'src_key': src_key(s['id']),
                           'desc': s['desc'], 'subject': s['subject'], 'in': s['in'], 'out': s['out'], 'file': s['src']['file'],
                           'thumb': str(ROOT / s['thumb'])} for i, (sc, s) in enumerate(rows)], indent=1))
    else:
        exp = '  '.join(f"{t}->{{{','.join(sorted(g - {t}))}}}" for t, g in groups if len(g) > 1)
        print(f"# query: {a.words!r}" + (f"  game={a.game}" if a.game else '') + (f"  dropped {ndrop} used ids" if a.unused else '') + (f"\n# expands: {exp}" if exp else ''))
        for i, (sc, s) in enumerate(rows, 1):
            print(f"{i:>3}  {s['id']:<24} {s['game']:<5} {s['dur']:5.1f}s  {src_key(s['id']):<16} {s['desc']}  -> {ROOT / s['thumb']}")
        if not rows: print('(no hits)')
    if a.sheet and rows:
        sys.path.insert(0, str(Path(__file__).parent))
        from grids import grid
        grid([(f"{i}. {s['id']}  {s['dur']:.1f}s", s['thumb']) for i, (sc, s) in enumerate(rows, 1)], a.sheet, cols=5,
             title=f"search: {a.words}" + (f"  [{a.game}]" if a.game else ''))
        print('sheet ->', a.sheet)


if __name__ == '__main__':
    main()
