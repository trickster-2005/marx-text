"""The Eighteenth Brumaire: one zh page and one en page per section -> sections.json
zh: gb2312 pages, notes [n] at the bottom of each page.
en: MIA pages (iso-8859-1). Three kinds of note markers:
    notes.htm#nNN  -> MECW notes on the separate page notes.htm   (id mecw-nNN)
    #N / #nNN      -> footnotes at the bottom of the same page    (id <file>-N)
    glossary links ([*], [NOTE]) -> not notes; dropped and listed by verify.
The book-level heading of en index.htm (with its note [64]) opens ch1, paired with the zh book title [43]."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup
from extract import zh_page, en_page, paragraphs, en_ed

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}


def add(fname, enc, pieces):
    prov.setdefault(fname, {'encoding': enc, 'pieces': []})['pieces'] += pieces


def short(f):
    return f.replace('en_', '').replace('.htm', '')


# ---------------------------------------------------------------- zh
zh, zh_notes = {}, {}
for s in SECS:
    ps, ns = zh_page((RAW / s['zh_file']).read_bytes().decode(ZH_ENC), 'zh')
    for k in ns: assert k not in zh_notes, k
    zh_notes.update(ns)
    zh[s['key']] = ps
    pieces = [(s['key'], p['text']) for p in ps]
    for k, n in ns.items(): pieces += [(k, n['label']), (k, n['text'])]
    add(s['zh_file'], ZH_ENC, pieces)


# ---------------------------------------------------------------- en
def en_fn(fname):
    def f(h):
        h = h or ''
        m = re.fullmatch(r'notes\.htm#(n\w+)', h)
        if m: return 'mecw-' + m.group(1)
        m = re.fullmatch(r'#(n?\d+\w*)', h)
        if m: return '%s-%s' % (fname, m.group(1))
        return None
    return f


def soup_of(fname):
    return BeautifulSoup((RAW / fname).read_bytes().decode(EN_ENC), 'lxml')


en, en_notes, dropped = {}, {}, {}
idx = soup_of('en_index.htm')
book_h = paragraphs([idx.body.find('h1')], en_fn('index'), en_ed)
assert len(book_h) == 1 and book_h[0]['text'].startswith('The Eighteenth Brumaire'), book_h
add('en_index.htm', EN_ENC, [('ch1', book_h[0]['text'])])

for s in SECS:
    f = short(s['en_file'])
    ps, ns, dr = en_page(soup_of(s['en_file']).body, en_fn(f), f + '-')
    pieces = [(s['key'], p['text']) for p in ps]
    for k, n in ns.items(): pieces += [(k, n['label']), (k, n['text'])]
    add(s['en_file'], EN_ENC, pieces)
    en[s['key']] = (book_h + ps) if s['key'] == 'ch1' else ps
    en_notes.update(ns)
    if dr: dropped[s['key']] = dr

_, mecw, _ = en_page(soup_of('en_notes.htm').body, lambda h: None, 'mecw-')
en_notes.update(mecw)
add('en_notes.htm', EN_ENC, [x for k, n in mecw.items() for x in ((k, n['label']), (k, n['text']))])

# notes no marker points to: listed at the end of the section citing the nearest earlier note
fnre = re.compile(r'data-fn="([\w-]+)"')
cited = {}
for s in SECS:
    for p in en[s['key']]:
        for x in fnre.findall(p['html']): cited.setdefault(x, s['key'])
extra, last = {}, SECS[0]['key']
for k in mecw:
    if k in cited:
        last = cited[k]
    else:
        extra.setdefault(last, []).append(k)
for k in en_notes:
    if not k.startswith('mecw-') and k not in cited:
        sec = next(s['key'] for s in SECS if k.startswith(short(s['en_file']) + '-'))
        extra.setdefault(sec, []).append(k)

for s in SECS:
    assert zh[s['key']] and en[s['key']], s['key']
json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title']} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes, 'extra_en_notes': extra,
           'dropped_markers': dropped, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-6s zh %3d  en %3d   first kinds zh %s en %s' % (k, len(zh[k]), len(en[k]),
          ''.join(p['kind'][0] for p in zh[k][:5]), ''.join(p['kind'][0] for p in en[k][:5])))
print('notes zh', len(zh_notes), 'en', len(en_notes), '(mecw %d)' % len(mecw))
print('uncited en notes listed at section end:', extra)
print('dropped glossary markers:', dropped)
