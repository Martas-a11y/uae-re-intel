#!/usr/bin/env python3
"""UAE Real Estate auto-crawler — runs inside GitHub Actions.

Sources (public, no API keys required):
  1. Google suggest  (suggestqueries.google.com/complete/search?client=firefox)
  2. DuckDuckGo autocomplete (ac.duckduckgo.com/ac/?q=..&type=list)
  3. Wikipedia opensearch (en + ar)
  4. YouTube suggest (suggestqueries via youtube client)
  5. Bing web search (scrape titles from HTML SERP, no key)
  6. Reddit search JSON (public .json endpoints)
  7. Quora search HTML (titles, best-effort)

Output: docs/new_keywords.json (list of new keyword strings + source + date).
The site merges them into the Master Corpus live via new_kw.bin (encrypted same as others).
"""
import json, re, sys, time, urllib.parse, urllib.request, os, random, gzip, hashlib
from datetime import datetime, timezone

BASE_TERMS = [
    'dubai real estate', 'dubai apartment for rent', 'dubai villa for sale',
    'abu dhabi property', 'sharjah apartment', 'dubai marina apartment',
    'downtown dubai property prices', 'dubai off-plan', 'ajman property',
    'ras al khaimah villa', 'dubai rental contract', 'ejari', 'dubai mortgage',
    'dubai golden visa property', 'dubai service charges', 'jvc apartment',
    'business bay office', 'dubai studio for rent', 'palm jumeirah villa',
    'dubai property market 2026', 'bedspace dubai', 'dubai holiday home',
]
MODS = ['', ' how', ' why', ' what', ' prices', ' 2026', ' for expats', ' guide', ' problems',
        ' scam', ' fees', ' best areas', ' cheap', ' vs', ' payment plan']

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}

def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')

def jget(url, timeout=20):
    return json.loads(get(url, timeout))

def google_suggest(q):
    try:
        u = 'https://suggestqueries.google.com/complete/search?client=firefox&gl=ae&q=' + urllib.parse.quote(q)
        return [s for s in jget(u)[1]][:8]
    except Exception:
        return []

def ddg_suggest(q):
    try:
        u = 'https://ac.duckduckgo.com/ac/?type=list&q=' + urllib.parse.quote(q)
        return [s for s in jget(u)[1]][:8]
    except Exception:
        return []

def wiki_suggest(q, lang='en'):
    try:
        u = f'https://{lang}.wikipedia.org/w/api.php?action=opensearch&limit=8&format=json&search=' + urllib.parse.quote(q)
        return jget(u)[1][:8]
    except Exception:
        return []

def yt_suggest(q):
    try:
        u = 'https://suggestqueries.google.com/complete/search?client=youtube&ds=yt&q=' + urllib.parse.quote(q)
        return [s for s in jget(u)[1]][:8]
    except Exception:
        return []

def bing_titles(q):
    try:
        u = 'https://www.bing.com/search?q=' + urllib.parse.quote(q)
        html = get(u)
        titles = re.findall(r'<h2[^>]*><a[^>]*>(.*?)</a>', html)
        clean = [re.sub(r'<[^>]+>', '', t) for t in titles]
        return [c for c in clean if 15 < len(c) < 90][:8]
    except Exception:
        return []

def reddit_titles(q):
    try:
        u = 'https://www.reddit.com/search.json?limit=25&q=' + urllib.parse.quote(q)
        data = jget(u)
        return [c['data']['title'] for c in data.get('data', {}).get('children', [])][:10]
    except Exception:
        return []

def quora_titles(q):
    try:
        u = 'https://www.quora.com/search?q=' + urllib.parse.quote(q)
        html = get(u)
        titles = re.findall(r'"title":\s*"([^"]{20,120})"', html)
        return titles[:8]
    except Exception:
        return []

SOURCES = [
    ('google', google_suggest), ('duckduckgo', ddg_suggest),
    ('wikipedia_en', lambda q: wiki_suggest(q, 'en')), ('wikipedia_ar', lambda q: wiki_suggest(q, 'ar')),
    ('youtube', yt_suggest), ('bing', bing_titles),
    ('reddit', reddit_titles), ('quora', quora_titles),
]

def clean_kw(s):
    s = re.sub(r'<[^>]+>', '', s).strip()
    s = re.sub(r'\s+', ' ', s)
    if not (8 < len(s) < 110): return None
    if not re.search(r'[a-z\u0600-\u06FF]', s.lower()): return None
    return s.lower()

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else 'new_keywords.json'
    existing = set()
    if os.path.exists(out_path):
        try:
            existing = {r['k'] for r in json.load(open(out_path, encoding='utf-8'))}
        except Exception:
            existing = set()
    found = {}
    nq = 0
    for term in BASE_TERMS:
        for mod in MODS:
            q = (term + mod).strip()
            nq += 1
            for name, fn in SOURCES:
                for s in fn(q):
                    k = clean_kw(s)
                    if k and k not in existing:
                        found.setdefault(k, {'k': k, 'src': name, 'q': q,
                                             'd': datetime.now(timezone.utc).date().isoformat()})
                time.sleep(0.15 + random.random() * 0.2)  # be polite
    rows = list(found.values())
    json.dump(rows, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'queries: {nq} | new keywords: {len(rows)} | sources: {len(SOURCES)}')
    # summary by source
    from collections import Counter
    print('by source:', dict(Counter(r['src'] for r in rows)))

if __name__ == '__main__':
    main()
