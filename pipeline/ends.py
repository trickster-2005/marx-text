"""List every aligned group by the closing words of its last zh and last en paragraph (shift check):
    python pipeline/ends.py <slug> [section ...]"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import BUILD
import json, re
d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
A = json.load(open(BUILD / 'alignment.json', encoding='utf-8'))
t = lambda p: re.sub(r'\s+', ' ', re.sub(r'<sup class="fn"[^>]*>.*?</sup>|<[^>]+>', '', p['html'])).strip()
for k in (sys.argv[2:] or [s['key'] for s in d['sections']]):
    for i, b in enumerate(A[k]):
        z = t(d['zh'][k][b[0][-1]])[-18:] if b[0] else '—'
        e = t(d['en'][k][b[1][-1]])[-55:] if b[1] else '—'
        print('%s#%d %s->%s%s  …%s  ||  …%s' % (k, i, b[0], b[1], ' M' if b[2] == 'manual' else '', z, e))
