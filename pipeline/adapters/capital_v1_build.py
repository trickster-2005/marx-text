"""Capital, Volume One -> sections.json, built part by part.
work.json:
    build_chapters  [chapter keys from chapter_map] built so far (the book is added one 篇 / part at a time)
    chapter_map     [{key, zh: [zh chapter], en: [en chapters]}]  (zh follows the German edition, en the 1887 English)
    chapter_titles  {key: [zh title, en title, part key]}
zh: one page per chapter (zh_NN.htm). Title lines (卷 / 篇 / 章) then a contents table (navigation, removed),
    sections at h3/h4, translator notes ① in place (p.intr, kind note). Two note series on the same page:
    [n]  Marx's own notes          (ids _ftnN,      group 马克思原注)
    【n】 editors' notes (全集)      (ids _ftn10NN,   group 编者注); some are cited only from inside a [n] note.
en: MIA page per chapter; contents block after p.toc (navigation, removed); Marx's notes after "Footnotes"."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag
from extract import zh_body_paras, zh_fn_factory, en_page, paragraphs, ZH_TOPNAV, ZH_NOTES_HR, ZH_BOTTOM

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
CMAP = {c['key']: c for c in CFG['chapter_map']}
TITLES = CFG['chapter_titles']
prov = {}
# note ids may carry a letter (_ftn10a: notes added in later editions, [10a])
LABEL = re.compile(r"(<a name='_ftn(\d+[a-z]?)'[^>]*>\s*<sup>((?:\[|【)\d+[a-z]?(?:\]|】))</sup>\s*</a>)")
zh_fn = lambda pre: (lambda h: (lambda m: pre + m.group(1) if m else None)(re.fullmatch(r'#_ftn(\d+[a-z]?)', h or '')))


def zh_chapter(fname):
    h = (RAW / fname).read_bytes().decode(ZH_ENC)
    start = h.index(ZH_TOPNAV) + len(ZH_TOPNAV)
    m = ZH_NOTES_HR.search(h, start)
    # some pages (ch. 10-16, 21-25) have no notes at all: no grey rule, no bottom bar, no markers in the text
    end = h.rindex(ZH_BOTTOM) if m else h.lower().rindex('</body>')
    body = h[start:m.start() if m else end]
    # contents table: a centred table made of links to the page's own anchors (navigation)
    body = re.sub(r'<div align="center"><table[^>]*>(?:(?!</table>).)*?href=["\x27]#\d+["\x27](?:(?!</table>).)*</table></div>', '', body, count=1, flags=re.S)
    pg = re.sub(r'\D', '', fname)                     # notes are numbered per page: ids zh04-12
    paras = zh_body_paras(body, zh_fn('zh%s-' % pg), tables=True)
    notes = {}
    parts = LABEL.split(h[m.end():end]) if m else []
    for i in range(1, len(parts), 4):
        n, label, rest = parts[i + 1], parts[i + 2], parts[i + 3]
        ps = paragraphs([BeautifulSoup('<div>' + rest + '</div>', 'lxml').div], lambda x: None)
        nid = 'zh%s-%s' % (pg, n)
        assert nid not in notes, nid
        notes[nid] = {'label': label, 'paras': [p['html'] for p in ps], 'text': '\n'.join(p['text'] for p in ps),
                      'group': '编者注' if label.startswith('【') else '马克思原注'}
    prov[fname] = {'encoding': ZH_ENC, 'pieces': [('zh', p['text']) for p in paras] +
                   [x for k, v in notes.items() for x in ((k, v['label']), (k, v['text']))]}
    return paras, notes


def en_chapter(fname):
    g = fname.replace('en_', '').replace('.htm', '')
    raw = (RAW / fname).read_bytes()
    enc = 'utf-8' if re.search(rb'charset=\W?utf-8', raw[:2000], re.I) else EN_ENC   # by the page's declared charset
    # '</' + a non-letter (e.g. a stray '</[>' in ch06 note 9) is a bogus comment in HTML: browsers do not show it
    text = re.sub(r'</(?![A-Za-z])[^>]*>', '', raw.decode(enc))

    def body():
        soup = BeautifulSoup(text, 'lxml')
        toc = soup.body.find('p', class_='toc')
        if toc is not None:                      # contents block: p.toc .. next <hr>
            nxt = toc.find_next_sibling()
            toc.decompose()
            while nxt is not None and not (isinstance(nxt, Tag) and nxt.name == 'hr'):
                after = nxt.find_next_sibling(); nxt.decompose(); nxt = after
        for p in soup.body.find_all('p', class_='transcriber'):     # credits line: page metadata like p.information
            p['class'] = p['class'] + ['information']
        return soup.body
    link = lambda h: (lambda m: '%s-%s' % (g, m.group(1)) if m else None)(re.fullmatch(r'#(\w+)', h or ''))
    # a link is a note marker only if the page has that note (ch17 also links to a passage, #assumptions, and to an
    # MIA remark after the notes, #note); first pass finds the notes
    known = set(en_page(body(), link, g + '-', tables=True)[1])
    fn = lambda h: link(h) if link(h) in known else None
    ps, ns, dr = en_page(body(), fn, g + '-', tables=True)
    # page order: body, notes, then the material after <hr class="end"> (kind meta at the end of ps)
    t = len(ps)
    while ns and t and (ps[t - 1]['kind'] == 'meta' or (ps[t - 1]['kind'] == 'h' and ps[t - 1]['text'].strip() == 'Note')):
        t -= 1
        ps[t]['kind'] = 'meta'          # ch17: MIA's own "Note" (a correction it made) after the credits
    prov[fname] = {'encoding': enc, 'pieces': [('en', p['text']) for p in ps[:t]] +
                   [x for k, v in ns.items() for x in ((k, v['label']), (k, v['text']))] +
                   [('en', p['text']) for p in ps[t:]]}
    return ps, ns, dr


def zh_front():
    """zh_00.htm: all prefaces and afterwords on one page, each after <a name='k'><hr>; one set of notes
    (Marx's and the editors' both labelled [n], not told apart on the page: no group).
    The dedication is the left-hand cell of the contents page zh_index.htm."""
    h = (RAW / 'zh_00.htm').read_bytes().decode(ZH_ENC)
    m = ZH_NOTES_HR.search(h)
    end = h.rindex(ZH_BOTTOM)
    marks = [h.index("<a name='%s'>" % k) for k in range(1, 8)] + [m.start()]
    fn = zh_fn('zh00-')
    out = {}
    for i, f in enumerate(CFG['front'][1:]):
        out[f['key']] = zh_body_paras(h[marks[i]:marks[i + 1]], fn, tables=True)
    notes = {}
    parts = LABEL.split(h[m.end():end])
    for i in range(1, len(parts), 4):
        n, label, rest = parts[i + 1], parts[i + 2], parts[i + 3]
        ps = paragraphs([BeautifulSoup('<div>' + rest + '</div>', 'lxml').div], lambda x: None)
        nid = 'zh00-%s' % n
        assert nid not in notes, nid
        notes[nid] = {'label': label, 'paras': [p['html'] for p in ps], 'text': '\n'.join(p['text'] for p in ps)}
    prov['zh_00.htm'] = {'encoding': ZH_ENC, 'pieces': [('zh', p['text']) for f in CFG['front'][1:] for p in out[f['key']]] +
                         [x for k, v in notes.items() for x in ((k, v['label']), (k, v['text']))]}
    # dedication: the first cell of the contents page's table (title page); the closing line names the edition
    z = (RAW / 'zh_index.htm').read_bytes().decode(ZH_ENC)
    a = z.index(ZH_TOPNAV)
    cell = re.search(r'<td[^>]*>(.*?)</td>', z[a:], re.S).group(1)
    ded = zh_body_paras(cell, lambda x: None)
    for p in ded:
        if p['text'].strip().startswith('《资本论》第一卷内容根据'):
            p['kind'] = 'meta'
    prov['zh_index.htm'] = {'encoding': ZH_ENC, 'pieces': [('zh', p['text']) for p in ded]}
    out[CFG['front'][0]['key']] = ded
    return out, notes


zh, en, zh_notes, en_notes, dropped, sections = {}, {}, {}, {}, {}, []
extra_zh, extra_en = {}, {}
fnre = re.compile(r'data-fn="([\w-]+)"')
front, fnotes = zh_front()
zh_notes.update(fnotes)
for f in CFG['front']:
    k = f['key']
    zh[k], en[k] = front[k], []
    for e in f['en']:
        ps, ns, dr = en_chapter('en_%s.htm' % e)
        assert not set(ns) & set(en_notes), e
        en[k] += ps; en_notes.update(ns)
        if dr: dropped.setdefault(k, []).extend(dr)
    sections.append({'key': k, 'zh_title': f['zh_title'], 'en_title': f['en_title'], 'part': 'p0', 'en_label': '',
                     'src': {'zh': [f['zh_src']], 'en': [CFG['sources']['en']['files']['en_%s.htm' % e] for e in f['en']]}})
# uncited zh notes of the preface page (cited inside another note): listed with the section that cites that note
cited = {k: {x for p in zh[k] for x in fnre.findall(p['html'])} for k in front}
for n in fnotes:
    if any(n in c for c in cited.values()):
        continue
    host = next((k for k in cited for m in cited[k] if fnotes[n]['label'] in fnotes[m]['text']), CFG['front'][-1]['key'])
    extra_zh.setdefault(host, []).append(n)
for k in front:
    ec = {x for p in en[k] for x in fnre.findall(p['html'])}
    extra_en[k] = [n for f in CFG['front'] if f['key'] == k for e in f['en']
                   for n in dict.fromkeys(x[0] for x in prov['en_%s.htm' % e]['pieces'] if x[0] in en_notes) if n not in ec]
    missing = sorted((cited[k] - set(zh_notes)) | (ec - set(en_notes)))
    assert not missing, (k, missing)
for key in CFG['build_chapters']:
    c = CMAP[key]
    zt, et, part = TITLES[key]
    zh[key], en[key] = [], []
    for z in c['zh']:
        ps, ns = zh_chapter('zh_%s.htm' % z.replace('ch', ''))
        assert not set(ns) & set(zh_notes), z
        zh[key] += ps; zh_notes.update(ns)
    for e in c['en']:
        ps, ns, dr = en_chapter('en_%s.htm' % e)
        assert not set(ns) & set(en_notes), e
        en[key] += ps; en_notes.update(ns)
        if dr: dropped.setdefault(key, []).extend(dr)
    sections.append({'key': key, 'zh_title': zt, 'en_title': et, 'part': part,
                     'en_label': 'Chapter ' + ', '.join(e.replace('ch', '').lstrip('0') for e in c['en']) if c['en'] != [key] else '',
                     'src': {'zh': ['https://www.marxists.org/chinese/marx/capital/%s.htm' % z.replace('ch', '') for z in c['zh']],
                             'en': [CFG['sources']['en']['files']['en_%s.htm' % e] for e in c['en']]}})

for s in sections:
    k = s['key']
    if k not in CMAP:
        continue
    zc = {x for p in zh[k] for x in fnre.findall(p['html'])}
    ec = {x for p in en[k] for x in fnre.findall(p['html'])}
    # notes of this chapter's pages that the body does not cite (editors' notes cited inside Marx's notes)
    for z in CMAP[k]['zh']:
        f = 'zh_%s.htm' % z.replace('ch', '')
        mine = [x[0] for x in prov[f]['pieces'] if x[0] in zh_notes]
        extra_zh.setdefault(k, []).extend(n for n in dict.fromkeys(mine) if n not in zc)
    for e in CMAP[k]['en']:
        f = 'en_%s.htm' % e
        mine = [x[0] for x in prov[f]['pieces'] if x[0] in en_notes]
        extra_en.setdefault(k, []).extend(n for n in dict.fromkeys(mine) if n not in ec)
    missing = sorted((zc - set(zh_notes)) | (ec - set(en_notes)))
    assert not missing, (k, missing)

json.dump({'sections': sections, 'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes,
           'extra_zh_notes': extra_zh, 'extra_en_notes': extra_en, 'dropped_markers': dropped, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in sections:
    k = s['key']
    print('%-5s zh %3d  en %3d   zh %s | en %s' % (k, len(zh[k]), len(en[k]), ''.join(p['kind'][0] for p in zh[k][:8]), ''.join(p['kind'][0] for p in en[k][:8])))
print('notes zh %d (编者注 %d)  en %d; uncited listed at end: zh %s en %s; glossary %s' % (
    len(zh_notes), sum(1 for v in zh_notes.values() if v.get('group') == '编者注'), len(en_notes),
    {k: len(v) for k, v in extra_zh.items()}, {k: len(v) for k, v in extra_en.items()}, dropped))
