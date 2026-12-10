"""Marx, Economic and Philosophic Manuscripts of 1844 -> sections.json
zh: one page (gb2312), MECW-zh 2nd ed. vol. 3 (2002). Title block (title, author, date), a contents table (navigation,
    removed), a 〔说明〕 line naming the edition (meta), then the text; each section starts at <a name='N'> (1..18).
    Marx's own footnotes and a few editors' notes are endnotes [n] (_ftnN links) after a grey rule.
en: Lenin/Marx Internet Archive pages, Progress Publishers 1959, translated by Martin Milligan. Marx's own footnotes
    are in the text in square brackets. Editors' notes (Progress) are on a separate page footnote.htm; markers link
    to footnote.htm#fnNN. preface.htm also holds the title, publication information (meta) and a contents list
    (navigation, removed).
work.json sections: [{key, zh_title, en_title, zh_anchor, en_file, part}]"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag, NavigableString, Comment
from extract import zh_body_paras, zh_notes, zh_fn_factory, en_page, paragraphs, en_ed

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
SECS = CFG['sections']
prov = {}

# ---------------------------------------------------------------- zh
ZF = 'zh_1844.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
TOP = "<hr color='#808080' size='1'>"
start = z.index(TOP) + len(TOP)
notes_at = z.index('<hr color="#C0C0C0"')
anchors = [z.index("<a name='%s'></a>" % s['zh_anchor']) for s in SECS]
fn = zh_fn_factory('zh')
zh = {}
for i, s in enumerate(SECS):
    a = start if i == 0 else anchors[i]
    b = anchors[i + 1] if i + 1 < len(SECS) else notes_at
    frag = z[a:b]
    if i == 0:   # contents table: links to the page's own anchors (navigation)
        frag = re.sub(r'<div align="center"><table[^>]*>(?:(?!</table>).)*?href=["\x27]#\d+["\x27](?:(?!</table>).)*</table></div>',
                      '', frag, count=1, flags=re.S)
    ps = zh_body_paras(frag, fn)
    for p in ps:
        if p['text'].strip().startswith('〔说明〕') or re.match(r'^(第一次全文发表于|原文是德文|写于1844年)', p['text'].strip()):
            p['kind'] = 'meta'
    zh[s['key']] = ps
z_notes = zh_notes(z[notes_at:z.lower().rindex('</body>')], 'zh')
prov[ZF] = {'encoding': ZH_ENC, 'pieces': [('zh', p['text']) for s in SECS for p in zh[s['key']]] +
            [x for k, v in z_notes.items() for x in ((k, v['label']), (k, v['text']))]}

# ---------------------------------------------------------------- en
efn = lambda h: (lambda m: m.group(1) if m else None)(re.fullmatch(r'footnote\.htm#(fn\d+)', h or ''))


def en_body(fname):
    soup = BeautifulSoup((RAW / fname).read_bytes().decode(EN_ENC), 'lxml')
    body = soup.body
    head = next((h for h in body.find_all('h4') if h.get_text().strip() == 'Contents'), None)
    if head is not None:                       # preface.htm: contents list up to the next <hr> (navigation)
        nxt = head.find_next_sibling()
        head.decompose()
        while nxt is not None and not (isinstance(nxt, Tag) and nxt.name == 'hr'):
            after = nxt.find_next_sibling(); nxt.decompose(); nxt = after
    return body


en = {}
for s in SECS:
    ps, ns, dr = en_page(en_body(s['en_file']), efn, 'x-')
    assert not ns, (s['en_file'], list(ns))
    en[s['key']] = ps
    prov[s['en_file']] = {'encoding': EN_ENC, 'pieces': [('en', p['text']) for p in ps]}

# footnote.htm: <p class="fst"><a name="fnNN"> </a><span class="term">N.</span> text, continued by plain <p>s
FF = 'en_footnote.htm'
fsoup = BeautifulSoup((RAW / FF).read_bytes().decode(EN_ENC), 'lxml')
en_notes, cur, pending = {}, None, None
for ch in list(fsoup.body.children):
    if isinstance(ch, NavigableString) and not isinstance(ch, Comment):
        if cur is not None and str(ch).strip():   # text left bare by a "<p>" with no content of its own
            for p in paragraphs([ch], lambda h: None, en_ed):
                en_notes[cur]['paras'].append(p['html'])
                en_notes[cur]['text'] += '\n' + p['text']
        continue
    if not isinstance(ch, Tag):
        continue
    if ch.name == 'a' and re.fullmatch(r'fn\d+', ch.get('name') or ''):
        pending = ch['name']                  # the anchor may stand just before its paragraph
        continue
    cls = set(ch.get('class') or [])
    if ch.name != 'p' or cls & {'title', 'footer', 'skip', 'updat'}:
        continue
    a = ch.find('a', attrs={'name': re.compile(r'^fn\d+$')})
    term = ch.find('span', class_='term')
    if (a is not None or pending) and term is not None:
        cur = a['name'] if a is not None else pending
        pending = None
        lab = term.get_text().strip()
        term.extract()
        en_notes[cur] = {'label': lab, 'paras': [], 'text': ''}
    if cur is None:
        continue
    for p in paragraphs([ch], lambda h: None, en_ed):
        en_notes[cur]['paras'].append(p['html'])
        en_notes[cur]['text'] += ('\n' if en_notes[cur]['text'] else '') + p['text']
prov[FF] = {'encoding': EN_ENC, 'pieces': [x for k, v in en_notes.items() for x in ((k, v['label']), (k, v['text']))]}

fnre = re.compile(r'data-fn="([\w-]+)"')
extra_zh, extra_en = {}, {}
for s in SECS:
    k = s['key']
    zc = {x for p in zh[k] for x in fnre.findall(p['html'])}
    ec = {x for p in en[k] for x in fnre.findall(p['html'])}
    missing = sorted((zc - set(z_notes)) | (ec - set(en_notes)))
    assert not missing, (k, missing)
cited_en = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
cited_zh = {x for k in zh for p in zh[k] for x in fnre.findall(p['html'])}
print('uncited: zh', sorted(set(z_notes) - cited_zh), 'en', sorted(set(en_notes) - cited_en))
# a note cited only from a page's running title line (left out as navigation, e.g. third.htm "[28]"):
# listed at the end of the notes of the section whose page cites it
for n in sorted(set(en_notes) - cited_en):
    host = next(s['key'] for s in SECS if ('footnote.htm#%s"' % n) in (RAW / s['en_file']).read_bytes().decode(EN_ENC))
    extra_en.setdefault(host, []).append(n)

json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'], 'part': s.get('part'),
                         'src': {'zh': [CFG['sources']['zh']['url'] + '#' + s['zh_anchor']],
                                 'en': [CFG['sources']['en']['files'][s['en_file']]]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': z_notes, 'en_notes': en_notes, 'extra_en_notes': extra_en, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-8s zh %3d  en %3d   zh %s | en %s' % (k, len(zh[k]), len(en[k]), ''.join(p['kind'][0] for p in zh[k][:8]),
                                                   ''.join(p['kind'][0] for p in en[k][:8])))
print('notes zh %d en %d' % (len(z_notes), len(en_notes)))
