# Stáhne rozpis zápasů HC Slavia Praha (ELJ) ze zapasy.ceskyhokej.cz a uloží rozpis.json
import urllib.request, re, html, json, os, datetime, sys
BASE = 'https://zapasy.ceskyhokej.cz'
SEASON = os.environ.get('SEASON', '2026')
Q = ('filter%5Bseason%5D=' + SEASON + '&filter%5Bleague%5D=81&filter%5Bteam%5D=1497'
     '&filter%5BteamType%5D=all&filter%5BtimeShortcut%5D=&filter%5Bdirection%5D=ASC')
UA = {'User-Agent': 'Mozilla/5.0 (rozpis Slavia stats)'}

def get(url, ajax=False):
    h = dict(UA)
    if ajax: h['X-Requested-With'] = 'XMLHttpRequest'
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read().decode('utf-8', 'replace')

def txt(x): return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', x))).strip()

def rows(doc):
    out = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', doc, re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)
        if len(tds) < 11: continue
        t = [txt(x) for x in tds]
        m = re.search(r'/admin/schedule/match/detail/(\d+)', r)
        if not re.match(r'\d\d\.\d\d\.\d{4}', t[2]): continue
        out.append({'id': m.group(1) if m else None, 'den': t[1], 'datum': t[2], 'cas': t[3], 'kolo': t[6],
                    'cu': t[7], 'home': t[8], 'away': t[9], 'stav': t[10], 'akce': t[11] if len(t) > 11 else ''})
    return out

def main():
    first = get(BASE + '/seznam-zapasu?' + Q)
    allr = rows(first)
    tot = re.search(r'Zobrazeno utkání:\s*\d+\s*/\s*(\d+)', first)
    total = int(tot.group(1)) if tot else len(allr)
    # „Načíst další“ funguje jen v prohlížeči, proto doplníme konec sezóny řazením od nejnovějších
    if len(allr) < total:
        seen = {x['id'] for x in allr}
        for srt in ('startDate', 'matchNumber'):
            if len(allr) >= total: break
            allr += [r for r in rows(get(BASE + '/seznam-zapasu?' + Q.replace('direction%5D=ASC', 'direction%5D=DESC') + '&filter%5Bsort%5D=' + srt)) if r['id'] not in seen]
            seen = {x['id'] for x in allr}
    if len(allr) < total: print('pozor: načteno jen', len(allr), 'z', total, file=sys.stderr)
    old = {}
    try:
        for m in json.load(open('rozpis.json')).get('matches', []): old[m['id']] = m
    except Exception: pass
    res = []
    for r in allr:
        d, mo, y = r['datum'].split('.')
        m = {'id': r['id'], 'date': '%s-%s-%s' % (y, mo, d), 'time': r['cas'], 'round': r['kolo'], 'no': r['cu'],
             'home': r['home'], 'away': r['away']}
        sc = re.match(r'(\d+)\s*:\s*(\d+)\s*(sn|p|pp|SN|P)?', r['stav'])
        if sc:
            m['score'] = [int(sc.group(1)), int(sc.group(2))]
            if sc.group(3): m['dec'] = 'so' if sc.group(3).lower() == 'sn' else 'ot'
        elif r['stav']: m['st'] = r['stav']  # Nový / Návrh / K rozhodnutí / Připraveno / Zrušeno …
        if r['akce']: m['note'] = r['akce']
        o = old.get(r['id']) or {}
        if o.get('venue'): m['venue'] = o['venue']
        res.append(m)
    # stadion z detailu (jen pro zápasy bez stadionu, max 60 dotazů)
    n = 0
    for m in res:
        if m.get('venue') or not m['id'] or n >= 60: continue
        n += 1
        try:
            d = get(BASE + '/admin/schedule/match/detail/' + m['id'])
            if n == 1:
                os.makedirs('tools/debug', exist_ok=True); open('tools/debug/detail.html', 'w').write(d)
            v = re.search(r'Stadion\s*:?\s*</[^>]+>\s*(?:<[^>]+>\s*)*([^<]{3,80})', d)
            if v: m['venue'] = txt(v.group(1))
        except Exception as e:
            print('detail', m['id'], e, file=sys.stderr)
    res.sort(key=lambda m: (m['date'], m['time']))
    data = {'season': SEASON, 'team': 'HC Slavia Praha', 'league': 'ELJ', 'total': total, 'matches': res}
    if old and [ {k: v for k, v in m.items()} for m in res ] == [old.get(m['id']) for m in res] and len(old) == len(res):
        print('beze změn'); return
    data['updated'] = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    json.dump(data, open('rozpis.json', 'w'), ensure_ascii=False, indent=1)
    print(len(res), 'zápasů z', total)

main()
