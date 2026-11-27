"""List the alignment groups worth reading for one or more sections:
non-1:1 groups, one-sided groups (not meta), and 1:1 groups whose numbers do not overlap at all.
    python pipeline/suspect.py <slug> [section ...]"""
import sys, json, re
sys.path.insert(0, __import__('os').path.dirname(__file__))
from ctx import BUILD, SLUG

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
A = json.load(open(BUILD / 'alignment.json', encoding='utf-8'))
keys = sys.argv[2:] or [s['key'] for s in d['sections']]
nums = lambda t: {re.sub(r'[,，.]', '', x) for x in re.findall(r'\d[\d,，.]*\d|\d', t) if len(re.sub(r'\D', '', x)) >= 2}
FW = str.maketrans('０１２３４５６７８９', '0123456789')
for k in keys:
    for gi, g in enumerate(A[k]):
        z, e = g[0], g[1]
        zt = '\n'.join(d['zh'][k][i]['text'] for i in z).translate(FW)
        et = '\n'.join(d['en'][k][i]['text'] for i in e)
        kinds = {d['zh'][k][i]['kind'] for i in z} | {d['en'][k][i]['kind'] for i in e}
        why = ''
        if not z or not e:
            if kinds != {'meta'}:
                why = 'one-sided'
        elif len(z) != 1 or len(e) != 1:
            why = 'n:m'
        else:
            a, b = nums(zt), nums(et)
            if len(a) >= 2 and len(b) >= 2 and not (a & b):
                why = 'numbers'
        if why:
            end = lambda t: t.strip().replace('\n', ' ')[-26:]
            print('%s#%d %-9s %s->%s  …%s  ||  …%s' % (k, gi, why, z, e, end(zt), end(et)))
