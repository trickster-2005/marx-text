"""Independent check: every extracted paragraph must appear verbatim (whitespace-insensitive)
and in order in the raw page text; list every piece of raw text NOT included."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD, SITE, ROOT
import json, re, html
d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
def rawtext(h):
    h = re.sub(r'(?is)<(script|style|title)\b.*?</\1>', '', h)
    h = re.sub(r'(?s)<!--.*?-->', '', h)
    t = html.unescape(re.sub(r'<[^>]+>', '', h))
    return re.sub(r'\s+', '', t.replace('　', ' ').replace('\xa0', ' '))
def strip(s): return re.sub(r'\s+', '', s.replace('　', ' ').replace('\xa0', ' '))

FAIL = []
def check(name, raw, pieces):
    pos, left, total = 0, [], 0
    for lab, p in pieces:
        s = strip(p)
        if not s: continue
        k = raw.find(s, pos)
        if k < 0:
            print('!! NOT FOUND', name, lab, s[:80]); FAIL.append(name); return False
        if k > pos: left.append(raw[pos:k])
        pos = k + len(s); total += len(s)
    if pos < len(raw): left.append(raw[pos:])
    print(f'== {name}: {len(pieces)} pieces, {total} chars matched verbatim; {sum(map(len,left))} chars of raw text not included:')
    for x in left: print('   -', x[:160] + ('…' if len(x) > 160 else ''))
    return True

zraw = rawtext(open(RAW / 'zh_01.htm', 'rb').read().decode('gb18030'))
pieces = []
for s in d['sections']:
    pieces += [(s['key'], p['text']) for p in d['zh'][s['key']]]
for k, n in sorted(d['zh_notes'].items(), key=lambda x: int(x[0][2:])):
    pieces += [(k, n['label']), (k, n['text'])]
pieces += [('index', p['text']) for p in d['zh_index']]
check('zh_01.htm', zraw, pieces)

files = {'preface': [s['key'] for s in d['sections'] if s['key'].startswith('p1')], 'ch01': ['pre', 'ch1'], 'ch02': ['ch2'], 'ch03': ['ch3'], 'ch04': ['ch4']}
for f, keys in files.items():
    eraw = rawtext(open(RAW / ('en_%s.htm' % f), encoding='utf-8').read())
    pieces = []
    for k in keys: pieces += [(k, p['text']) for p in d['en'][k]]
    for nk, n in d['en_notes'].items():
        if nk.startswith(f + '-'): pieces += [(nk, n['label']), (nk, n['text'])]
    check('en_%s.htm' % f, eraw, pieces)

if FAIL:
    sys.exit('VERIFY FAILED: ' + ', '.join(FAIL))
print('VERIFY OK')
