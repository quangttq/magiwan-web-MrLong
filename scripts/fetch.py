"""Tải toàn bộ nội dung WordPress magiwan.vn qua REST API + tải media."""
import json, os, re, sys, time, urllib.parse, concurrent.futures as cf
import requests
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 MagiwanMigrator'
BASE = 'https://www.magiwan.vn/wp-json/wp/v2/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, os.environ.get('DATA', 'data')); os.makedirs(OUT, exist_ok=True)

def allp(ep, params=''):
    res, p = [], 1
    while True:
        for i in range(8):
            r = S.get(f'{BASE}{ep}?per_page=100&page={p}{params}', timeout=90)
            if r.status_code in (429, 503) or 'json' not in r.headers.get('content-type', ''):
                print('retry', ep, p, r.status_code, flush=True); time.sleep(8 * (i + 1)); continue
            break
        if r.status_code == 400: break
        r.raise_for_status(); j = r.json()
        if not j: break
        res += j; tp = int(r.headers.get('X-WP-TotalPages', 1))
        print(ep, p, '/', tp, len(res), flush=True)
        if p >= tp: break
        p += 1
    return res

if 'media' not in sys.argv:
    for ep in ['posts', 'pages', 'categories', 'tags', 'media', 'users']:
        try: d = allp(ep)
        except Exception as e: print('ERR', ep, e); d = []
        json.dump(d, open(f'{OUT}/{ep}.json', 'w'), ensure_ascii=False)

# ---- Media download: mọi URL wp-content/uploads xuất hiện trong nội dung + featured
posts = json.load(open(f'{OUT}/posts.json')); pages = json.load(open(f'{OUT}/pages.json'))
media = json.load(open(f'{OUT}/media.json'))
urls = set()
rx = re.compile(r'https?://(?:www\.)?magiwan\.vn/wp-content/uploads/[^"\'\s<>)?#]+', re.I)
for x in posts + pages:
    urls.update(rx.findall(x['content']['rendered']))
    urls.update(rx.findall(x.get('excerpt', {}).get('rendered', '')))
fm = {x.get('featured_media') for x in posts + pages}
for m in media:
    if m['id'] in fm:
        urls.add(m['source_url'])
        for s in ('medium_large', 'large', 'medium'):
            u = m.get('media_details', {}).get('sizes', {}).get(s, {}).get('source_url')
            if u: urls.add(u)
print('media urls', len(urls))
DEST = os.path.join(ROOT, os.environ.get('OUT', 'public'))
def get(u):
    path = urllib.parse.unquote(re.sub(r'^https?://(?:www\.)?magiwan\.vn/', '', u))
    fp = os.path.join(DEST, path)
    if os.path.exists(fp) and os.path.getsize(fp) > 0: return 'skip'
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    for i in range(6):
        try:
            r = S.get(u.replace('http://', 'https://'), timeout=90)
            ct = r.headers.get('content-type', '')
            if r.status_code == 200 and 'text/html' not in ct:
                open(fp, 'wb').write(r.content); return 'ok'
            if r.status_code in (429, 503) or 'text/html' in ct:
                time.sleep(5 * (i + 1)); continue
            return f'http{r.status_code}'
        except Exception as e:
            time.sleep(3)
    return 'err'
stats = {}
fails = []
with cf.ThreadPoolExecutor(4) as ex:
    for u, s in zip(urls, ex.map(get, list(urls))):
        stats[s] = stats.get(s, 0) + 1
        if s not in ('ok', 'skip'): fails.append((u, s))
print(stats)
json.dump(fails, open(f'{OUT}/media_fail.json', 'w'), indent=1)
