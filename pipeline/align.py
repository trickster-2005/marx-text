"""Paragraph alignment zh<->en per section (length-based DP with number anchors).
Output: alignment.json  {section: [[zh_idx...], [en_idx...]], ...}
Manual overrides in overrides.json are applied verbatim when present."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import CFG, RAW, BUILD, SITE, ROOT
import json, re, math, os, html

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))

def core(p):
    h = re.sub(r'<span class="ed">.*?</span>', '', p['html'], flags=re.S)
    h = re.sub(r'<sup class="fn".*?</sup>', '', h)
    return html.unescape(re.sub(r'<[^>]+>', '', h))

WORDNUM = {'twenty-five': '25', 'twelve': '12', 'two': '2', 'three': '3', 'four': '4', 'ten': '10',
           'forty': '40', 'fifty': '50', 'sixty': '60', 'sixties': '60', 'thirty': '30', 'forty-five': '45'}
def nums(t, lang):
    s = set(re.findall(r'\d{3,4}', t))
    return s

MOVES = [(1, 1, 0.0), (1, 0, 3.0), (0, 1, 3.0), (2, 1, 1.5), (1, 2, 1.5), (3, 1, 3.0), (1, 3, 3.0), (2, 2, 2.5)]

def align(zs, es):
    lz = [len(core(p)) for p in zs]; le = [len(core(p)) for p in es]
    r = (sum(le) + 1) / (sum(lz) + 1)
    nz = [nums(core(p), 'zh') for p in zs]; ne = [nums(core(p), 'en') for p in es]
    n, m = len(zs), len(es)
    INF = 1e18
    D = [[INF] * (m + 1) for _ in range(n + 1)]; B = [[None] * (m + 1) for _ in range(n + 1)]
    D[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if D[i][j] >= INF: continue
            for a, b, pen in MOVES:
                if i + a > n or j + b > m: continue
                Z = zs[i:i + a]; E = es[j:j + b]
                kz = [p['kind'] for p in Z]; ke = [p['kind'] for p in E]
                # zh-only publication info is free to leave unmatched
                edonly = [not core(p).strip() for p in Z]
                if a and b and any(edonly): continue
                if b == 0:
                    c = 0.2 if all(k in ('meta', 'note') or e for k, e in zip(kz, edonly)) else pen + 0.002 * sum(lz[i:i + a]) ** 0.5 * 10
                elif a == 0:
                    # en-only source/publication info (kind meta) is free to leave unmatched, like zh meta
                    c = 0.2 if all(k in ('meta', 'note') for k in ke) else pen + 0.002 * sum(le[j:j + b]) ** 0.5 * 10
                else:
                    if {'meta', 'note'} & set(kz + ke): continue   # meta lines and in-text footnote blocks never pair
                    if ('h' in kz or 'h' in ke) and not (a == 1 and b == 1): continue
                    if (kz == ['h']) != (ke == ['h']): pen += 1.0
                    if ('sig' in kz) != ('sig' in ke): continue
                    x = sum(lz[i:i + a]) * r; y = sum(le[j:j + b])
                    c = pen + 4.0 * math.log((y + 20) / (x + 20)) ** 2
                    sz = set().union(*nz[i:i + a]); se = set().union(*ne[j:j + b])
                    if sz and se:
                        c -= 0.6 * len(sz & se)
                        c += 0.4 * len(sz ^ se)
                if D[i][j] + c < D[i + a][j + b]:
                    D[i + a][j + b] = D[i][j] + c; B[i + a][j + b] = (a, b, c)
    out = []; i, j = n, m
    while i or j:
        a, b, c = B[i][j]
        out.append([list(range(i - a, i)), list(range(j - b, j)), round(c, 2)])
        i -= a; j -= b
    return out[::-1], r

# Manually verified anchors live in works/<slug>/work.json -> "anchors"
FORCE = {k: [(z, e) for z, e in v] for k, v in CFG.get('anchors', {}).items() if not k.startswith('_')}

def align_forced(zs, es, anchors):
    out, zi, ej = [], 0, 0
    for zr, er in sorted(anchors, key=lambda x: (x[0][0] if x[0] else -1)):
        z0 = zr[0] if zr else zi; e0 = er[0] if er else ej
        if z0 > zi or e0 > ej:
            sub, _ = align(zs[zi:z0], es[ej:e0])
            out += [[[i + zi for i in b[0]], [j + ej for j in b[1]], b[2]] for b in sub]
        out.append([zr, er, 'manual'])
        zi = zr[-1] + 1 if zr else zi; ej = er[-1] + 1 if er else ej
    if zi < len(zs) or ej < len(es):
        sub, _ = align(zs[zi:], es[ej:])
        out += [[[i + zi for i in b[0]], [j + ej for j in b[1]], b[2]] for b in sub]
    return out

result = {}
for s in d['sections']:
    k = s['key']
    result[k] = align_forced(d['zh'][k], d['en'][k], FORCE.get(k, []))
    # sanity: every paragraph used exactly once, in order
    zl = [i for b in result[k] for i in b[0]]; el = [j for b in result[k] for j in b[1]]
    assert zl == list(range(len(d['zh'][k]))), k
    assert el == list(range(len(d['en'][k]))), k
json.dump(result, open(BUILD / 'alignment.json', 'w', encoding='utf-8'))

if __name__ == '__main__':
    for s in d['sections']:
        k = s['key']
        bad = [b for b in result[k] if not (len(b[0]) == 1 and len(b[1]) == 1)
               and not (all(d['zh'][k][i]['kind'] in ('meta', 'note') for i in b[0]) and not b[1])
               and not (all(d['en'][k][j]['kind'] in ('meta', 'note') for j in b[1]) and not b[0])]
        print(k, 'beads', len(result[k]), 'non-1:1', len(bad))
