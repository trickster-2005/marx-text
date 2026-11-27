"""Print every aligned pair (head ... tail of each side) for manual checking.
    python pipeline/review.py <slug> [section-key ...] [--odd]
--odd   only groups that are not 1:1 (each paragraph of such a group is shown on its own line),
        plus 1:1 pairs whose length ratio is far from the section's average."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import BUILD
import json, re, html, math

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
A = json.load(open(BUILD / 'alignment.json', encoding='utf-8'))
args = [a for a in sys.argv[2:] if not a.startswith('--')]
odd = '--odd' in sys.argv


def core(p):
    h = re.sub(r'<span class="ed">.*?</span>', '', p['html'], flags=re.S)
    h = re.sub(r'<sup class="fn".*?</sup>', '', h)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h))).strip()


def ht(s, n): return s if len(s) <= 2 * n else s[:n] + ' … ' + s[-n:]


for k in (args or [s['key'] for s in d['sections']]):
    Z, E = d['zh'][k], d['en'][k]
    r = (sum(len(core(p)) for p in E) + 1) / (sum(len(core(p)) for p in Z) + 1)
    for bi, b in enumerate(A[k]):
        zl = sum(len(core(Z[i])) for i in b[0]); el = sum(len(core(E[j])) for j in b[1])
        one = len(b[0]) == 1 and len(b[1]) == 1
        dev = abs(math.log((el + 20) / (zl * r + 20))) if b[0] and b[1] else 0
        if odd and one and dev < 0.45:
            continue
        if odd and not b[1] and all(Z[i]['kind'] in ('meta', 'note') for i in b[0]):
            continue
        if odd and not b[0] and all(E[j]['kind'] in ('meta', 'note') for j in b[1]):
            continue
        tag = ' manual' if b[2] == 'manual' else ''
        print(f"{k}#{bi} {b[0]}->{b[1]}{tag}  len zh {zl} en {el} (dev {dev:.2f})")
        if one or not odd:
            print('  Z:', ht(' | '.join(core(Z[i]) for i in b[0]), 22))
            print('  E:', ht(' | '.join(core(E[j]) for j in b[1]), 45))
        else:
            for i in b[0]: print(f'  Z{i}:', ht(core(Z[i]), 22))
            for j in b[1]: print(f'  E{j}:', ht(core(E[j]), 45))
