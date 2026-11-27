"""Engels, The Origin of the Family, Private Property and the State (1891 fourth edition) -> sections.json
zh: one page (gb2312); sections at <h3>; title block before the first <h3> goes with the 1884 preface.
    117 notes [n] (labels without <sup>). Bare 全集 endnote numbers in the text have no note text on the page.
en: MIA pages (cp1252); chapter II spans ch02, ch02b, ch02c, ch02d. Footnote styles vary by page; the form
    <a name="N"></a><p><strong><a href=..>[N]</a></strong> text  is normalized to the standard
    <p class="information"><span class="info"><a name="N">[N]</a></span> text  (markup only)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag, NavigableString
from extract import zh_body_paras, zh_notes, zh_fn_factory, en_page

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}

# ---------------------------------------------------------------- zh
ZF = 'zh_1884-3.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
top = z.index("<hr color='#808080' size='1'>") + len("<hr color='#808080' size='1'>")
notes_at = z.index('<hr color="#C0C0C0"')
h3 = [m.start() for m in re.finditer(r'<h3[^>]*>', z)]
assert len(h3) == len(SECS), len(h3)
zh = {}
fn = zh_fn_factory('zh')
for i, s in enumerate(SECS):
    a = top if i == 0 else h3[i]
    b = h3[i + 1] if i + 1 < len(SECS) else notes_at
    zh[s['key']] = zh_body_paras(z[a:b], fn)
notes = zh_notes(z[notes_at:z.lower().rindex('</body>')], 'zh')
prov[ZF] = {'encoding': ZH_ENC, 'pieces': [(s['key'], p['text']) for s in SECS for p in zh[s['key']]] +
            [x for n, v in notes.items() for x in ((n, v['label']), (n, v['text']))]}


# ---------------------------------------------------------------- en
def normalize_notes(body):
    """<a name="N"></a> + <p><strong|b|sup><a>[N]</a></...> -> p.information/span.info/a[name] (markup only)"""
    for a in body.find_all('a', attrs={'name': True}):
        if a.get_text(strip=True) or a.parent is not body:
            continue
        p = a.find_next_sibling()
        if not (isinstance(p, Tag) and p.name == 'p'):
            continue
        first = next((x for x in p.children if not (isinstance(x, NavigableString) and not x.strip())), None)
        if isinstance(first, Tag) and first.name in ('strong', 'b', 'sup'):
            lab = first.find('a')
            if lab is not None and re.fullmatch(r'\s*\[\w+\]\s*', lab.get_text()):
                span = BeautifulSoup('<span class="info"></span>', 'lxml').span
                newa = BeautifulSoup('<a></a>', 'lxml').a
                newa['name'] = a['name']; newa.string = lab.get_text()
                span.append(newa)
                first.replace_with(span)
                p['class'] = (p.get('class') or []) + ['information']
                a.decompose()


en, en_notes = {}, {}
for s in SECS:
    en[s['key']] = []
    for f in s['en_file']:
        g = f.replace('en_', '').replace('.htm', '')
        soup = BeautifulSoup((RAW / f).read_bytes().decode(EN_ENC), 'lxml')
        normalize_notes(soup.body)
        efn = lambda h, g=g: (lambda m: '%s-%s' % (g, m.group(1)) if m else None)(re.fullmatch(r'#([A-Za-z0-9]+)', h or ''))
        ps, ns, dr = en_page(soup.body, efn, g + '-', skip_headings=('Footnotes', 'Notes', 'Editorial Footnotes'))
        if dr: print('glossary markers kept:', f, dr)
        for p in ps:   # MIA's own introduction to its editorial footnotes (ch01) is page metadata, not Engels' text
            if p['text'].strip().startswith('The intent of these footnotes'):
                p['kind'] = 'meta'
        en[s['key']] += ps
        en_notes.update(ns)
        prov[f] = {'encoding': EN_ENC, 'pieces': [(s['key'], p['text']) for p in ps] +
                   [x for n, v in ns.items() for x in ((n, v['label']), (n, v['text']))]}

fnre = re.compile(r'data-fn="([\w-]+)"')
cited = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
zcited = {x for k in zh for p in zh[k] for x in fnre.findall(p['html'])}
print('en cited but missing:', sorted(cited - set(en_notes)))
print('en notes uncited:', sorted(set(en_notes) - cited))
print('zh cited but missing:', sorted(zcited - set(notes)), ' zh uncited:', sorted(set(notes) - zcited))
extra = {}
for n in sorted(set(en_notes) - cited):
    sec = next(s['key'] for s in SECS if any(n.startswith(f.replace('en_', '').replace('.htm', '') + '-') for f in s['en_file']))
    extra.setdefault(sec, []).append(n)
json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'],
                         'src': {'zh': [CFG['sources']['zh']['url']], 'en': [CFG['sources']['en']['files'][f] for f in s['en_file']]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': notes, 'en_notes': en_notes, 'extra_en_notes': extra, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-6s zh %3d  en %3d   %s | %s' % (k, len(zh[k]), len(en[k]), ''.join(p['kind'][0] for p in zh[k][:6]), ''.join(p['kind'][0] for p in en[k][:6])))
print('notes zh %d en %d' % (len(notes), len(en_notes)))
