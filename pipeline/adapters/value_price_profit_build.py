"""Marx, Value, Price and Profit (written in English, 1865) -> sections.json, one section per part
zh: one page (gb2312); contents table first, then parts at <a name='0'>..<a name='14'>; no notes
    (an empty <a name='note1'> anchor carries no text).
en: MIA ch01-ch03; each part starts at <a name="cN">. ch01 has three MIA footnotes (n1-n3) at its end.
    Not included (no zh counterpart, not part of the report): MIA introduction (International Publishers
    1969), Aveling's 1898 preface, the separate "Notes for the Report" from Marx's notebook."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag
from extract import zh_body_paras, en_page

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}

ZF = 'zh_1865-5.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
zh = {}
pos = [z.index("<a name='%s'></a>" % s['zh_anchor']) for s in SECS]
end = z.lower().rindex('</body>')
top = z.index("<hr color='#808080' size='1'>") + len("<hr color='#808080' size='1'>")
toc = z.index('<div align="center">', top)     # contents table
for i, s in enumerate(SECS):
    frag = z[pos[i]:pos[i + 1] if i + 1 < len(SECS) else end]
    if i == 0:
        frag = z[top:toc] + frag                    # title block of the work
    zh[s['key']] = zh_body_paras(frag, lambda h: None)
prov[ZF] = {'encoding': ZH_ENC, 'pieces': [(s['key'], p['text']) for s in SECS for p in zh[s['key']]]}

en, en_notes = {}, {}
for fname in sorted({s['en_file'] for s in SECS}):
    soup = BeautifulSoup((RAW / fname).read_bytes().decode(EN_ENC), 'lxml')
    kids = list(soup.body.children)
    starts = {}
    for i, ch in enumerate(kids):
        if isinstance(ch, Tag) and ch.name == 'a' and re.fullmatch(r'c\d+', ch.get('name') or ''):
            starts[ch['name']] = i
    secs = [s for s in SECS if s['en_file'] == fname]
    f = fname.replace('en_', '').replace('.htm', '')
    fn = lambda h, f=f: (lambda m: '%s-%s' % (f, m.group(1)) if m else None)(re.fullmatch(r'#(n\d+)', h or ''))
    pieces = []
    for j, s in enumerate(secs):
        a = starts[s['en_anchor']]
        b = starts[secs[j + 1]['en_anchor']] if j + 1 < len(secs) else len(kids)
        wrap = BeautifulSoup('<div></div>', 'lxml').div
        for ch in kids[a:b]:
            wrap.append(ch)
        ps, ns, dr = en_page(wrap, fn, f + '-')
        assert not dr, dr
        en[s['key']] = ps
        en_notes.update(ns)
        pieces += [(s['key'], p['text']) for p in ps] + [x for n, v in ns.items() for x in ((n, v['label']), (n, v['text']))]
    prov[fname] = {'encoding': EN_ENC, 'pieces': pieces}

fnre = re.compile(r'data-fn="([\w-]+)"')
cited = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
assert cited <= set(en_notes), cited - set(en_notes)
assert set(en_notes) <= cited, set(en_notes) - cited
for s in SECS:
    assert zh[s['key']] and en[s['key']], s['key']
json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'],
                         'src': {'zh': [CFG['sources']['zh']['url'] + '#' + s['zh_anchor']],
                                 'en': [CFG['sources']['en']['files'][s['en_file']] + '#' + s['en_anchor']]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': {}, 'en_notes': en_notes, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-4s zh %3d  en %3d   %s | %s' % (k, len(zh[k]), len(en[k]), ''.join(p['kind'][0] for p in zh[k][:5]), ''.join(p['kind'][0] for p in en[k][:5])))
print('en notes', list(en_notes))
