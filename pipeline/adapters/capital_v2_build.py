"""Capital, Volume Two -> sections.json
work.json sections: [{key, zh: 'zh_NNN.htm', en: ['en_chNN.htm', ...] | 'en_ch00.htm#1885', part}]
zh: MECW-zh vol. 24 pages (gb2312), one page per preface / chapter: p.title1 lines (篇 / 章), a contents table of
    the page's own anchors (navigation, removed), sections at h3/h4. Engels' and Marx's own remarks are in the
    text (［注：…］, green). The editors' endnotes [n] follow a grey rule as plain lines "[n]text"; the body cites
    them with a plain "[n]" (no link): such a "[n]" whose note is on the page is made a note marker (markup only,
    the characters stay). Formulas are often pictures (<img>): kept as images (work.json "assets").
en: MIA pages (iso-8859-1), Lasker translation 1956. ch00 holds both prefaces (anchors 1885 / 1893). Chapters 20
    and 21 run over several pages; a continuation page repeats the chapter title and "Part n" at its top
    (running header, left out). Notes p.information after "Notes"."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD, SLUG
import json, re, html
from bs4 import BeautifulSoup, Tag
import extract
from extract import zh_body_paras, en_page, paragraphs, ZH_TOPNAV, ZH_NOTES_HR

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}
ASSETS = CFG.get('assets', {})


def img_hook(prefix):
    """src -> site path of the snapshot image (only images listed in assets; page decoration is not)"""
    return lambda src: ('%s/img/%s%s' % (SLUG, prefix, src)) if (prefix + src) in ASSETS and 'header' not in src else None


def as_browser(frag):
    """markup a browser ignores inside a page body, dropped so that it cannot end our wrapper early:
    a </div> with no open <div> (zh_001), and stray <html>/<body> tags left by a table pasted from Word (zh_017)"""
    frag = re.sub(r'</?(?:html|body)\b[^>]*>', '', frag, flags=re.I)
    # a named entity written without its ";" (vol. 3 zh_014: "&oumlkonomie") is still decoded by browsers (HTML5
    # legacy entities) but not by lxml; decode it the browser's way, never into markup characters
    frag = re.sub(r'&[A-Za-z][A-Za-z0-9]*(?![A-Za-z0-9;])|&[A-Za-z][A-Za-z0-9]*(?=[A-Za-z0-9])',
                  lambda m: (lambda u: m.group(0) if u == m.group(0) or set(u) & set('<>&') else u)(html.unescape(m.group(0))),
                  frag)
    depth, out, last = 0, [], 0
    for t in re.finditer(r'<(/?)div\b[^>]*>', frag, re.I):
        if t.group(1) and depth == 0:
            out.append(frag[last:t.start()]); last = t.end()
            continue
        depth += -1 if t.group(1) else 1
    return ''.join(out) + frag[last:]


def zh_page(fname):
    h = (RAW / fname).read_bytes().decode(ZH_ENC)
    pg = fname[3:6]
    start = h.index(ZH_TOPNAV) + len(ZH_TOPNAV)
    m = ZH_NOTES_HR.search(h, start)
    body = h[start:m.start() if m else h.lower().rindex('</body>')]
    # contents table: a centred table of links to the page's own anchors (navigation)
    body = re.sub(r'<div align="center"><table[^>]*>(?:(?!</table>).)*?href=["\x27]#\d+["\x27](?:(?!</table>).)*</table></div>',
                  '', body, count=1, flags=re.S)
    notes, order = {}, []
    if m:
        area = h[m.end():h.lower().rindex('</body>')]
        parts = re.split(r'(\[(\d+)\])', area)
        for i in range(1, len(parts), 3):
            label, n, rest = parts[i], parts[i + 1], parts[i + 2]
            ps = paragraphs([BeautifulSoup('<div>' + as_browser(rest) + '</div>', 'lxml').div], lambda x: None)
            nid = 'zh%s-%s' % (pg, n)
            assert nid not in notes, nid
            notes[nid] = {'label': label, 'paras': [p['html'] for p in ps], 'text': '\n'.join(p['text'] for p in ps),
                          'group': '编者注'}
            order += [(nid, label), (nid, notes[nid]['text'])]
    body = as_browser(body)
    # plain "[n]" in the body whose note is on this page -> note link (markup only)
    body = re.sub(r'\[(\d+)\]', lambda x: ('<a href="#zh%s-%s">[%s]</a>' % (pg, x.group(1), x.group(1))
                                            if 'zh%s-%s' % (pg, x.group(1)) in notes else x.group(0)), body)
    extract.IMG = img_hook('zh_img/')
    paras = zh_body_paras(body, lambda href: (lambda mm: mm.group(1) if mm else None)(re.fullmatch(r'#(zh\d+-\d+)', href or '')),
                          tables=True)
    extract.IMG = None
    prov[fname] = {'encoding': ZH_ENC, 'pieces': [('zh', p['text']) for p in paras] + order}
    return paras, notes


en_pages = {}


def en_file(fname):
    """(paras, notes) of an English page; ch00 is split later by anchor"""
    if fname in en_pages:
        return en_pages[fname]
    g = fname[3:-4]
    raw = (RAW / fname).read_bytes()
    enc = 'utf-8' if re.search(rb'charset=\W?utf-8', raw[:2000], re.I) else EN_ENC
    text = raw.decode(enc)
    link = lambda h: (lambda mm: '%s-%s' % (g, mm.group(1)) if mm else None)(re.fullmatch(r'#(\w+)', h or ''))
    body = lambda: BeautifulSoup(text, 'lxml').body
    extract.IMG = img_hook('en_img/')
    known = set(en_page(body(), link, g + '-', tables=True)[1])
    fn = lambda h: link(h) if link(h) in known else None
    b = body()
    marks = {}
    if fname == 'en_ch00.htm':                       # both prefaces: mark where each begins
        for a in b.find_all('a', attrs={'name': re.compile(r'^18\d\d$')}):
            nxt = a.find_next_sibling(re.compile(r'h\d'))
            nxt['data-sec'] = a['name']
    ps, ns, dr = en_page(b, fn, g + '-', tables=True)
    extract.IMG = None
    en_pages[fname] = (ps, ns, dr, b)
    return en_pages[fname]


zh, en, zh_notes, en_notes, sections, dropped = {}, {}, {}, {}, [], {}
extra_zh, extra_en = {}, {}
fnre = re.compile(r'data-fn="([\w-]+)"')
for s in SECS:
    k = s['key']
    ps, ns = zh_page(s['zh'])
    zh[k] = ps; zh_notes.update(ns)
    zc = {x for p in ps for x in fnre.findall(p['html'])}
    extra_zh[k] = [n for n in ns if n not in zc]
    en[k] = []
    for f in s['en']:
        name, _, anchor = f.partition('#')
        eps, ens, dr, _b = en_file(name)
        if anchor:                                   # ch00: the paragraphs from this preface's heading on
            heads = [i for i, p in enumerate(eps) if p['kind'] == 'h' and ('Preface' in p['text'])]
            i0 = heads[['1885', '1893'].index(anchor)]
            i1 = heads[['1885', '1893'].index(anchor) + 1] if anchor == '1885' else len(eps)
            eps = eps[i0:i1]
        else:
            if name != s['en'][0]:                   # continuation page: running header (chapter title)
                while eps and eps[0]['kind'] == 'h' and eps[0]['text'].strip().startswith('Chapter'):
                    eps = eps[1:]
            # MIA's page label of a chapter split over pages ("Part 1", "Part 2" ...), not the book's text
            eps = [p for p in eps if not (p['kind'] == 'h' and re.fullmatch(r'Part \d+', p['text'].strip()))]
        en[k] += eps
        if dr: dropped.setdefault(k, []).extend(dr)
        en_notes.update(ens)
    ec = {x for p in en[k] for x in fnre.findall(p['html'])}
    extra_en[k] = []
    missing = sorted((zc - set(zh_notes)) | (ec - set(en_notes)))
    assert not missing, (k, missing)
    sections.append({'key': k, 'zh_title': s['zh_title'], 'en_title': s['en_title'], 'part': s['part'], 'en_label': '',
                     'src': {'zh': [CFG['sources']['zh']['files'][s['zh']]],
                             'en': list(dict.fromkeys(CFG['sources']['en']['files'][f.partition('#')[0]] + ('#' + f.partition('#')[2] if '#' in f else '')
                                                      for f in s['en']))}})
# en notes nobody cites on its section: list with the section that holds the page
for name, (eps, ens, dr, _b) in en_pages.items():
    cited = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
    for n in ens:
        if n not in cited:
            host = next(s['key'] for s in SECS if any(f.partition('#')[0] == name for f in s['en']))
            extra_en[host].append(n)
# provenance of the English pages: the whole page's paragraphs in page order, then its notes
for name, (eps, ens, dr, _b) in en_pages.items():
    t = len(eps)
    while ens and t and eps[t - 1]['kind'] == 'meta':
        t -= 1
    used = {id(p) for k in en for p in en[k]}
    prov[name] = {'encoding': 'utf-8' if re.search(rb'charset=\W?utf-8', (RAW / name).read_bytes()[:2000], re.I) else EN_ENC,
                  'pieces': [('en', p['text']) for p in eps[:t] if id(p) in used] +
                            [x for kk, v in ens.items() for x in ((kk, v['label']), (kk, v['text']))] +
                            [('en', p['text']) for p in eps[t:] if id(p) in used]}

json.dump({'sections': sections, 'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes,
           'extra_zh_notes': extra_zh, 'extra_en_notes': extra_en, 'dropped_markers': dropped, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in sections:
    k = s['key']
    print('%-6s zh %3d  en %3d   img zh %d en %d   zh %s | en %s' % (
        k, len(zh[k]), len(en[k]), sum(p['html'].count('<img') for p in zh[k]), sum(p['html'].count('<img') for p in en[k]),
        ''.join(p['kind'][0] for p in zh[k][:8]), ''.join(p['kind'][0] for p in en[k][:8])))
print('notes zh %d en %d; uncited zh %s en %s; glossary %s' % (len(zh_notes), len(en_notes),
      {k: len(v) for k, v in extra_zh.items() if v}, {k: len(v) for k, v in extra_en.items() if v}, dropped))
