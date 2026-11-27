#!/usr/bin/env python3
"""Merge auto measurements (auto/*.json) + visual tags (tags/*.json) into footage/library/index.json,
then build pairs.json (cross-game comparison candidates).
usage: python3 footage/merge.py"""
import json, re, os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                     # the repo
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library')   # the library folder (env FOOTAGE_LIB overrides; relative = to the repo)
LIB = LIB if LIB.is_absolute() else ROOT / LIB
LIBREL = str(LIB.relative_to(ROOT)) if str(LIB).startswith(str(ROOT)) else str(LIB)
VOCAB = ('water ocean swamp wildlife horse car motorbike boat aircraft city-day city-night rural forest snow mud beach interior crowd '
         'npc-closeup protagonist police shootout heist robbery fishing hunting camp weather-rain weather-storm sunset aerial driving-pov '
         'animation-closeup cloth-hair fire explosion social-media phone club-party gym-body shop').split()
GAMES = ('gta6', 'rdr2', 'gta5')


def existing_cuts():
    """Graded cuts already made from the same official sources: vid -> [(in, out, path)]. Optional: reads
    footage/library/existing_cuts.json ([{"vid", "in", "out", "file"}]) when it exists, else nothing."""
    cuts = defaultdict(list)
    f = LIB / 'existing_cuts.json'
    if f.exists():
        for c in json.load(open(f)): cuts[c['vid']].append((c['in'], c['out'], c['file']))
    return cuts


def camera(t, m):
    fr = t.get('framing', 'wide'); cam = [fr]
    sp = m.get('speed', 'static')
    if t.get('follow') or sp in ('med', 'fast'): cam.append('tracking')
    elif sp == 'static': cam.append('static')
    else: cam.append('handheld' if fr == 'closeup' else 'tracking')
    return cam


def build_index():
    srcs = {(s['game'], s['key']): s for s in json.load(open(LIB / 'sources.json'))}
    tags = {}
    for f in (LIB / 'tags').glob('*.json'):
        tags.update(json.load(open(f)))
    cuts = existing_cuts()
    shots, untagged = [], []
    for f in sorted((LIB / 'auto').glob('*.json')):
        a = json.load(open(f)); game = f.stem.split('-')[0]; s = srcs[(game, a['key'])]
        for r in a['shots']:
            t = tags.get(r['id'])
            if t is None: untagged.append(r['id']); t = {}
            usable = bool(t.get('usable', True)) and bool(t)
            subj = [x for x in t.get('subject', []) if x in VOCAB] if usable else []
            mid = (r['in'] + r['out']) / 2
            rec = {
                'id': r['id'], 'game': game,
                'src': {'file': s['file'], 'video_id': s['vid'], 'title': s['title'], 'channel': s['channel'], 'url': s['url'],
                        'rockstar_channel': s['rockstar_channel'], 'reference_only': bool(s.get('reference_only')), 'kind': s['kind'], 'uploaded': s['uploaded'], 'res': a['res'], 'fps': a['fps'],
                        **{k: s[k] for k in ('license', 'creator', 'audio') if k in s}},  # audio: music|voice|game; license/creator for third-party captures
                'in': r['in'], 'out': r['out'], 'dur': r['dur'], 'chunk_of_long_take': r['chunk_of_long_take'],
                'thumb': r['thumb'], 'desc': t.get('desc', ''),
                'subject': subj, 'camera': camera(t, r['motion']), 'time_of_day': t.get('tod', 'n/a'),
                'motion': {'dir': r['motion']['dir'], 'speed': r['motion']['speed'], 'flow_px': r['motion'].get('flow_px', 0)},
                'colors': r['color_names'], 'colors_hex': [c['hex'] for c in r['colors'][:3]],
                'text_safe': r['text_safe'],
                'flags': {'has_logo': bool(t.get('has_logo')), 'has_title_card': bool(t.get('has_title_card')),
                          'has_letterbox': bool(r['has_letterbox']), 'has_hud': bool(t.get('has_hud')),
                          'has_subtitles': bool(t.get('has_subtitles'))},
                'usable': usable, 'hero': int(t.get('hero', 0)) if usable else 0,
                'luma': r['luma'],
            }
            ec = [p for (ia, ib, p) in cuts.get(s['vid'], []) if ia - 0.3 <= mid <= ib + 0.3 or (ia >= r['in'] - 0.2 and ib <= r['out'] + 0.2)]
            if ec: rec['existing_cuts'] = ec
            shots.append(rec)
    idx = {
        'generated': __import__('datetime').date.today().isoformat(),
        'about': 'Official Rockstar footage library: one record per shot. Times are seconds in src.file. '
                 'motion.dir = direction the image content moves on screen (in/out = zoom/push), from optical flow at the mid-frame. '
                 'camera = [framing, movement]; movement is static/tracking/handheld from optical flow + the visual follow-cam tag. '
                 'text_safe = calm sides (low edge density) ordered calmest first. existing_cuts = graded single-shot files already cut from this span.',
        'vocab': {'subject': VOCAB, 'camera': ['aerial', 'tracking', 'static', 'handheld', 'pov', 'closeup', 'wide'],
                  'time_of_day': ['day', 'golden-hour', 'sunset', 'dusk', 'night', 'dawn', 'interior', 'n/a'],
                  'speed': ['static', 'slow', 'med', 'fast']},
        'sources': list(srcs.values()),
        'counts': {g: {'shots': sum(1 for x in shots if x['game'] == g), 'usable': sum(1 for x in shots if x['game'] == g and x['usable'])} for g in GAMES},
        'shots': shots,
    }
    (LIB / 'index.json').write_text(json.dumps(idx, indent=1))
    print('shots', len(shots), 'untagged', len(untagged), untagged[:10])
    return shots


# --- comparison topics --------------------------------------------------------------------------------
# subjects: any of these counts; per-game overrides for cross-subject topics (horse vs car).
TOPICS = [
    ('water', 'Water rendering: rivers, sea, swamp, boats on water', ['water', 'ocean', 'swamp'], {}),
    ('ocean-coast', 'Ocean, beach and coastline', ['ocean', 'beach'], {}),
    ('swamp', 'Swamp / bayou / wetlands', ['swamp'], {}),
    ('wildlife', 'Animals in the world', ['wildlife'], {}),
    ('horse-vs-car', 'Riding: RDR2 horse vs GTA cars', None, {'rdr2': ['horse'], 'gta6': ['car', 'driving-pov'], 'gta5': ['car', 'driving-pov']}),
    ('mud-terrain', 'Mud, dirt and terrain deformation', ['mud'], {}),
    ('npc-closeups', 'Faces / NPC close-ups and facial animation', ['npc-closeup', 'animation-closeup'], {}),
    ('protagonists', 'The leads on screen', ['protagonist'], {}),
    ('crowds', 'Crowds and population density', ['crowd'], {}),
    ('weather', 'Rain and storms', ['weather-rain', 'weather-storm'], {}),
    ('sunsets', 'Sunsets and golden hour light', ['sunset'], {}),
    ('interiors', 'Interiors', ['interior'], {}),
    ('law', 'Police / lawmen / wanted response', ['police'], {}),
    ('fishing', 'Fishing', ['fishing'], {}),
    ('hunting', 'Hunting', ['hunting'], {}),
    ('cloth-hair', 'Cloth and hair simulation', ['cloth-hair'], {}),
    ('city-night', 'City at night', ['city-night'], {}),
    ('aerial-vista', 'Aerial vistas / map scale', ['aerial'], {}),
    ('shootouts', 'Gunfights', ['shootout'], {}),
    ('robbery-heist', 'Robberies and heists', ['robbery', 'heist'], {}),
    ('fire-explosions', 'Fire and explosions', ['fire', 'explosion'], {}),
    ('wilderness', 'Forest, rural and snow landscapes', ['forest', 'rural', 'snow'], {}),
    ('boats-aircraft', 'Boats and aircraft', ['boat', 'aircraft'], {}),
    ('nightlife', 'Clubs, parties, nightlife', ['club-party'], {}),
    ('phones-social', 'Phones and social media', ['phone', 'social-media'], {}),
    ('camp-home', 'Camp / safehouse life', ['camp'], {}),
    ('shops', 'Shops and stores', ['shop'], {}),
]


# extra per-topic constraints: framing whitelist, time-of-day whitelist, preferred camera movement
CONSTRAINTS = {
    'npc-closeups': {'framing': ['closeup']},
    'cloth-hair': {'framing': ['closeup', 'wide']},
    'sunsets': {'tod': ['sunset', 'golden-hour', 'dusk']},
    'city-night': {'tod': ['night', 'dusk']},
    'horse-vs-car': {'prefer_move': 'tracking', 'framing': ['wide', 'aerial', 'pov']},
    'aerial-vista': {'framing': ['aerial']},
    'weather': {},
}


def topic_subjects(t, game):
    return t[3].get(game) or t[2]


def allowed(s, topic):
    c = CONSTRAINTS.get(topic[0], {})
    if 'framing' in c and s['camera'][0] not in c['framing']: return False
    if 'tod' in c and s['time_of_day'] not in c['tod']: return False
    return True


def score(s, subs, topic=None):
    hit = [i for i, x in enumerate(s['subject']) if x in subs]
    if not hit or not s['usable']: return None
    if topic and not allowed(s, topic): return None
    sc = (3, 2, 0.5, 0)[min(hit[0], 3)] + s['hero'] * 1.5
    if topic and CONSTRAINTS.get(topic[0], {}).get('prefer_move') == s['camera'][1]: sc += 1.5
    if s['flags']['has_hud']: sc -= 0.75
    if s['flags']['has_title_card']: sc -= 1.5
    if s['flags']['has_subtitles']: sc -= 0.5
    if s['dur'] < 1.0: sc -= 1
    if s['dur'] >= 2.0: sc += 0.5
    return sc


def match_q(a, b, topic):
    sa = set(a['subject']) & set(topic_subjects(topic, a['game']))
    sb = set(b['subject']) & set(topic_subjects(topic, b['game']))
    same_subject = bool(sa & sb) or topic[2] is None   # cross-subject topic (horse vs car): the contrast is the point
    top2 = lambda s, g: any(x in topic_subjects(topic, g) for x in s['subject'][:2])
    strong = top2(a, a['game']) and top2(b, b['game'])
    moving = lambda m: m != 'static'
    same_cam = a['camera'][0] == b['camera'][0] and moving(a['camera'][1]) == moving(b['camera'][1])
    if same_subject and same_cam and strong: return 2
    if same_subject: return 1
    return 0


CF = LIB / 'curated_pairs.json'   # optional: hand-picked pairs per topic {topic: {pairs: [{a, b, why}]}}
CURATED = json.load(open(CF)) if CF.exists() else {}


def build_pairs(shots):
    by_game = defaultdict(list)
    for s in shots: by_game[s['game']].append(s)
    out = []
    for t in TOPICS:
        cand = {}
        ref = [s for s in by_game['gta6'] if s['src']['reference_only']]
        rs = sorted([(score(s, topic_subjects(t, 'gta6'), t), s) for s in ref], key=lambda x: -(x[0] or -99))
        rs = [x for x in rs if x[0] is not None]
        cand['gta6_reference_only'] = [{'id': s['id'], 'desc': s['desc'], 'in': s['in'], 'out': s['out']} for v, s in rs[:6]]
        cand['gta6_reference_only_total'] = len(rs)
        for g in GAMES:
            sc = [(score(s, topic_subjects(t, g), t), s) for s in by_game[g] if not s['src']['reference_only']]
            sc = sorted([x for x in sc if x[0] is not None], key=lambda x: -x[0])
            cand[g] = [{'id': s['id'], 'score': round(v, 2), 'camera': s['camera'], 'tod': s['time_of_day'], 'desc': s['desc'], 'thumb': s['thumb']} for v, s in sc[:8]]
            cand[g + '_total'] = len(sc)
        lookup = {s['id']: s for s in shots}
        pairs = []
        for ga, gb in (('gta6', 'rdr2'), ('gta6', 'gta5'), ('rdr2', 'gta5')):
            combos = []
            for ca in cand[ga][:6]:
                for cb in cand[gb][:6]:
                    a, b = lookup[ca['id']], lookup[cb['id']]
                    q = match_q(a, b, t)
                    tod_bonus = 0.5 if a['time_of_day'] == b['time_of_day'] else 0
                    combos.append((q, q + tod_bonus + (ca['score'] + cb['score']) / 10, a, b))
            combos.sort(key=lambda x: -x[1])
            used = set()
            for q, rank, a, b in combos:
                if a['id'] in used or b['id'] in used: continue
                used |= {a['id'], b['id']}
                pairs.append({'games': f'{ga}-vs-{gb}', 'a': a['id'], 'b': b['id'], 'match': q,
                              'why': f"{a['desc']} | {b['desc']}", 'a_camera': a['camera'], 'b_camera': b['camera'],
                              'a_tod': a['time_of_day'], 'b_tod': b['time_of_day']})
                if len([p for p in pairs if p['games'] == f'{ga}-vs-{gb}']) >= 3: break
        missing = [g for g in GAMES if cand[g + '_total'] == 0]
        cur = CURATED.get(t[0], {})
        for p in cur.get('pairs', []):
            for k in ('a', 'b'): p[k + '_desc'] = lookup[p[k]]['desc']; p[k + '_inout'] = [lookup[p[k]]['in'], lookup[p[k]]['out']]
        out.append({'topic': t[0], 'label': t[1], 'subjects': t[2] or t[3], 'curated': cur, 'candidates': cand,
                    'pairs': sorted(pairs, key=lambda p: -p['match']), 'missing_games': missing,
                    'status': 'gap' if len(missing) >= 2 else 'partial' if missing else 'covered'})
    (LIB / 'pairs.json').write_text(json.dumps({'generated': __import__('datetime').date.today().isoformat(),
        'about': 'Per topic: best candidate shots per game (score = subject rank + hero + clean-frame bonus) and matched cross-game pairs. '
                 'curated = pairs picked by eye from the candidate thumbs (use these first); auto pairs below are machine-ranked. match: 2 = same subject + similar camera (framing and movement), 1 = same subject, 0 = loose. '
                 'status gap = official footage missing for 2+ games; partial = missing for 1 game. gta6_reference_only = matching moments in the 360p Extended Look (find + capture them yourself; not edit-grade).', 'topics': out}, indent=1))
    for t in out:
        print(f"{t['topic']:16s} {t['status']:8s} " + ' '.join(f"{g}:{t['candidates'][g + '_total']}" for g in GAMES) + f" ref6:{t['candidates']['gta6_reference_only_total']}"
              + '  best ' + ', '.join(f"{p['a']}~{p['b']}({p['match']})" for p in t['pairs'][:2]))


if __name__ == '__main__':
    build_pairs(build_index())
