#!/usr/bin/python3
"""Free-licence still photos for the film (Openverse + Wikimedia Commons), with a credits file.

usage:
  stills.py search "words" [--source openverse|commons|all] [--limit 10]
      prints candidates: source, title, licence, creator, landing url, image url, size
  stills.py fetch <image-url> --slug <name> --title "..." --creator "..." --license "..." --url <landing-url>
                 [--film films/<slug>]
      saves <film>/assets/stills/<slug>.jpg (converted to JPEG; kept at native width when it is
      >= 1920, otherwise saved as is with a warning) and appends {file, title, creator, license, url, fetched}
      to <film>/assets/stills/credits.json. <film> = --film, else $FILM, else the current directory when it holds
      a BRIEF.md (you are inside a film folder), else films/gta6-rdr2-gta5.

Openverse is keyless (20 requests/min, 200/day anonymous); only cc0 and by licences are requested. Commons returns
whatever licence the file carries (LicenseShortName): check it before fetching. Both calls send a generic
User-Agent; nothing about the project is sent.
"""
import argparse, datetime, html, io, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILM = ROOT / 'films/gta6-rdr2-gta5'   # default; --film / $FILM / a film folder as cwd override it (see cmd_fetch)
STILLS = FILM / 'assets/stills'
UA = 'footage-research/0.1 (free-licence still lookup for a video essay) python-urllib'
OPENVERSE = 'https://api.openverse.org/v1/images/'
COMMONS = 'https://commons.wikimedia.org/w/api.php'


def get(url, timeout=30, tries=3):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json, image/*;q=0.9, */*;q=0.5'})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or i == tries - 1: raise
            wait = int(e.headers.get('Retry-After') or 0) or 8 * (i + 1)
            print(f'HTTP {e.code}; retrying in {wait}s', file=sys.stderr); time.sleep(wait)


def clean_url(u):
    return re.sub(r'\?utm_[^#]*$', '', u or '')


def strip_html(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s or '')).strip()


def search_openverse(q, n):
    url = OPENVERSE + '?' + urllib.parse.urlencode({'q': q, 'license': 'cc0,by', 'page_size': n})
    d = json.loads(get(url))
    out = []
    for r in d.get('results', []):
        out.append({'source': 'openverse', 'title': r.get('title') or '', 'license': (r.get('license') or '') + (' ' + r['license_version'] if r.get('license_version') else ''),
                    'creator': r.get('creator') or '', 'landing': r.get('foreign_landing_url') or '', 'image': r.get('url') or '',
                    'width': r.get('width') or 0, 'height': r.get('height') or 0, 'provider': r.get('provider') or ''})
    return out


def search_commons(q, n):
    url = COMMONS + '?' + urllib.parse.urlencode({'action': 'query', 'generator': 'search', 'gsrsearch': q, 'gsrnamespace': 6, 'gsrlimit': n,
                                                  'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size', 'iiurlwidth': 1920, 'format': 'json'})
    d = json.loads(get(url))
    out = []
    for p in sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        v = lambda k: (em.get(k) or {}).get('value') or ''
        out.append({'source': 'commons', 'title': re.sub(r'^File:', '', p.get('title', '')), 'license': strip_html(v('LicenseShortName')),
                    'creator': strip_html(v('Artist')) or strip_html(v('Credit')), 'landing': clean_url(ii.get('descriptionurl')),
                    'image': clean_url(ii.get('thumburl') or ii.get('url')), 'original': clean_url(ii.get('url')),
                    'width': ii.get('width') or 0, 'height': ii.get('height') or 0, 'provider': 'wikimedia'})
    return out


def cmd_search(a):
    rows = []
    if a.source in ('openverse', 'all'):
        try: rows += search_openverse(a.words, a.limit)
        except Exception as e: print(f'openverse: {e}', file=sys.stderr)
    if a.source in ('commons', 'all'):
        try: rows += search_commons(a.words, a.limit)
        except Exception as e: print(f'commons: {e}', file=sys.stderr)
    if a.json:
        print(json.dumps(rows, indent=1)); return
    for i, r in enumerate(rows, 1):
        print(f"{i:>2} [{r['source']}] {r['title'][:70]}\n    licence: {r['license'] or '?'}   creator: {r['creator'][:60] or '?'}   size: {r['width']}x{r['height']}"
              f"\n    page:  {r['landing']}\n    image: {r['image']}" + (f"\n    orig:  {r['original']}" if r.get('original') and r['original'] != r['image'] else ''))
    if not rows: print('(no results)')


def _film_dir(a):
    import os
    f = getattr(a, 'film', None) or os.environ.get('FILM')
    if f: return Path(f).resolve()
    if (Path.cwd() / 'BRIEF.md').exists(): return Path.cwd()
    return FILM


def cmd_fetch(a):
    global STILLS
    from PIL import Image
    STILLS = _film_dir(a) / 'assets/stills'
    STILLS.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r'[^a-z0-9-]+', '-', a.slug.lower()).strip('-')
    out = STILLS / f'{slug}.jpg'
    data = get(a.image_url, timeout=120)
    im = Image.open(io.BytesIO(data))
    im.load()
    if im.mode not in ('RGB', 'L'): im = im.convert('RGB')
    elif im.mode == 'L': im = im.convert('RGB')
    if im.width < 1920: print(f'warning: source is only {im.width}x{im.height} (< 1920 wide); saved at native size', file=sys.stderr)
    im.save(out, 'JPEG', quality=92, subsampling=0)
    cf = STILLS / 'credits.json'
    credits = json.load(open(cf)) if cf.exists() else []
    credits = [c for c in credits if c.get('file') != out.name]
    credits.append({'file': out.name, 'title': a.title, 'creator': a.creator, 'license': a.license, 'url': a.url,
                    'image_url': a.image_url, 'fetched': datetime.date.today().isoformat()})
    json.dump(credits, open(cf, 'w'), indent=1)
    print(f'saved {out} {im.width}x{im.height}; credits.json now {len(credits)} entries')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('search'); s.add_argument('words'); s.add_argument('--source', choices=['openverse', 'commons', 'all'], default='all')
    s.add_argument('--limit', type=int, default=10); s.add_argument('--json', action='store_true'); s.set_defaults(fn=cmd_search)
    f = sub.add_parser('fetch'); f.add_argument('image_url'); f.add_argument('--slug', required=True); f.add_argument('--title', required=True)
    f.add_argument('--creator', required=True); f.add_argument('--license', required=True); f.add_argument('--url', required=True, help='landing page url')
    f.add_argument('--film', help='film folder (default: $FILM, or the cwd when it holds BRIEF.md)')
    f.set_defaults(fn=cmd_fetch)
    a = ap.parse_args(); a.fn(a)


if __name__ == '__main__':
    main()
