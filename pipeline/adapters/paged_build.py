"""Generic adapter: every section = one or more zh pages + zero or more en pages, in reading order.
work.json sections: [{key, zh_title, en_title, zh_file: name|[names], en_file: name|[names]|[]}]
zh pages: standard Chinese-archive layout (zh_page: [n] endnotes after a grey rule); note ids are prefixed
          per page (zh01-114), since the 全集 volumes number their notes independently.
en pages: MIA layout (en_page); note ids are prefixed per page (ch01-1, int-mat-2, ...).
Optional work.json keys: zh_encoding / en_encoding (default gb18030 / cp1252);
en_drop {"*": [heading text], "<section>": [...]}: running page headings left out (listed by verify)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup
from extract import zh_page, zh_fn_factory, en_page

ZH_ENC = CFG.get('zh_encoding', 'gb18030')
EN_ENC = CFG.get('en_encoding', 'cp1252')
SECS = CFG['sections']
prov = {}
as_list = lambda x: [] if not x else (x if isinstance(x, list) else [x])
short = lambda f: re.sub(r'^(zh|en)_|\.html?$', '', f)


def add(fname, enc, pieces):
    prov.setdefault(fname, {'encoding': enc, 'pieces': []})['pieces'] += pieces


zh, en, zh_notes, en_notes, dropped = {}, {}, {}, {}, {}
for s in SECS:
    k = s['key']
    zh[k], en[k] = [], []
    for f in as_list(s['zh_file']):
        pre = 'zh%s-' % short(f)
        ps, ns = zh_page((RAW / f).read_bytes().decode(ZH_ENC), pre, zh_fn_factory(pre))
        zh[k] += ps; zh_notes.update(ns)
        add(f, ZH_ENC, [(k, p['text']) for p in ps] + [x for n, v in ns.items() for x in ((n, v['label']), (n, v['text']))])
    for f in as_list(s.get('en_file')):
        g = short(f)
        fn = lambda h, g=g: (lambda m: '%s-%s' % (g, m.group(1)) if m else None)(re.fullmatch(r'#([\w-]+)', h or ''))
        soup = BeautifulSoup((RAW / f).read_bytes().decode(EN_ENC), 'lxml')
        ps, ns, dr = en_page(soup.body, fn, g + '-')
        # running page headings to leave out (work.json en_drop: {"*": [...], "<section>": [...]})
        drop = {re.sub(r'\s+', '', x) for x in CFG.get('en_drop', {}).get('*', []) + CFG.get('en_drop', {}).get(k, [])}
        ps = [p for p in ps if not (p['kind'] == 'h' and re.sub(r'\s+', '', p['text']) in drop)]
        en[k] += ps; en_notes.update(ns)
        if dr: dropped.setdefault(k, []).extend(dr)
        add(f, EN_ENC, [(k, p['text']) for p in ps] + [x for n, v in ns.items() for x in ((n, v['label']), (n, v['text']))])
    assert zh[k], k

# every en marker must point to a note that exists, and every note should be cited
fnre = re.compile(r'data-fn="([\w-]+)"')
cited_en = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
cited_zh = {x for k in zh for p in zh[k] for x in fnre.findall(p['html'])}
missing = sorted((cited_en - set(en_notes)) | (cited_zh - set(zh_notes)))
assert not missing, missing
extra = {}
for s in SECS:
    for f in as_list(s.get('en_file')):
        for n in en_notes:
            if n.startswith(short(f) + '-') and n not in cited_en:
                extra.setdefault(s['key'], []).append(n)

json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s.get('en_title', '')} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes, 'extra_en_notes': extra,
           'dropped_markers': dropped, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-6s zh %3d  en %3d   kinds zh %s | en %s' % (k, len(zh[k]), len(en[k]),
          ''.join(p['kind'][0] for p in zh[k][:6]), ''.join(p['kind'][0] for p in en[k][:6])))
print('notes zh %d en %d; uncited en notes: %s; glossary markers kept: %s' % (len(zh_notes), len(en_notes), extra, dropped))
