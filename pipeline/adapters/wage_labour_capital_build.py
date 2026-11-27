"""Wage Labour and Capital (1891 edition) -> sections.json
zh: one page (gb2312). Engels' 1891 introduction + five newspaper installments 一-五, each starting at
    <a name='N'>. Footnotes are p.intr blocks printed right after their paragraph (kind note, kept in place);
    most ①② markers and all [n] endnote numbers have no note text on the page (stated on the site).
en: MIA pages intro.htm + ch01-ch09 (topic pages whose boundaries differ from the zh installments).
    The en stream ch01..ch09 is cut where each zh installment starts (work.json en_breaks: file + the
    first words of the en paragraph that begins the installment)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup
from extract import zh_body_paras, zh_fn_factory, en_page

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}


def add(fname, enc, pieces):
    prov.setdefault(fname, {'encoding': enc, 'pieces': []})['pieces'] += pieces


# ---------------------------------------------------------------- zh
ZF = 'zh_184904.htm'
zh_html = (RAW / ZF).read_bytes().decode(ZH_ENC)
no_links = lambda h: None          # the page has no linked note markers
zh = {}
anchors = [zh_html.index("<a name='%s'></a>" % s['zh_anchor']) for s in SECS]
end = zh_html.rindex('<hr color="#FF0000"')
for i, s in enumerate(SECS):
    frag = zh_html[anchors[i]:anchors[i + 1] if i + 1 < len(SECS) else end]
    zh[s['key']] = zh_body_paras(frag, no_links, center_table_meta=True)
    add(ZF, ZH_ENC, [(s['key'], p['text']) for p in zh[s['key']]])


# ---------------------------------------------------------------- en
def en_fn(f):
    return lambda h: (lambda m: '%s-%s' % (f, m.group(1)) if m else None)(re.fullmatch(r'#(\d+)', h or ''))


def en_file(fname):
    f = fname.replace('en_', '').replace('.htm', '')
    soup = BeautifulSoup((RAW / fname).read_bytes().decode(EN_ENC), 'lxml')
    ps, ns, dr = en_page(soup.body, en_fn(f), f + '-')
    assert not dr, dr
    pieces = [(fname, p['text']) for p in ps]
    for k, n in ns.items(): pieces += [(k, n['label']), (k, n['text'])]
    add(fname, EN_ENC, pieces)
    return ps, ns


en, en_notes, en_titles = {}, {}, {}
ps, ns = en_file('en_intro.htm')
en[SECS[0]['key']] = ps; en_notes.update(ns)
stream = []                                   # (file, paragraph) for the whole main text
for i in range(1, 10):
    fname = 'en_ch%02d.htm' % i
    ps, ns = en_file(fname)
    assert not ns
    stream += [(fname, p) for p in ps]
breaks = CFG['en_breaks']                     # {section key: [file, first words]} for installments 2..5
cut = {}
for key, (fname, words) in breaks.items():
    hits = [j for j, (f, p) in enumerate(stream) if f == fname and (words == '' or p['text'].startswith(words))]
    assert len(hits) >= 1, (key, fname, words)
    cut[hits[0]] = key
cur = SECS[1]['key']
for j, (f, p) in enumerate(stream):
    cur = cut.get(j, cur)
    en.setdefault(cur, []).append(p)
    if p['kind'] == 'h':
        en_titles.setdefault(cur, []).append(re.sub(r'\s+', ' ', p['text']).strip())

for s in SECS:
    assert zh[s['key']] and en[s['key']], s['key']
json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'],
                         'en_title': s.get('en_title') or ' · '.join(en_titles.get(s['key'], [])),
                         'src': {'zh': [CFG['sources']['zh']['url'] + '#' + s['zh_anchor']],
                                 'en': [CFG['sources']['en']['files'][f] for f in s['en_files']]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': {}, 'en_notes': en_notes, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-6s zh %3d (notes %d)  en %3d   %s' % (k, len(zh[k]), sum(p['kind'] == 'note' for p in zh[k]), len(en[k]),
                                                    ' · '.join(en_titles.get(k, []))[:90]))
print('en notes', list(en_notes))
