"""Lenin, Imperialism, the Highest Stage of Capitalism -> sections.json
zh: one page (gb2312, Word-exported markup). The title block sits before the contents table; sections start
    at <a name='a'> (preface), '0' (French/German preface), '1'..'10' (chapters). Data tables are kept as
    tables. The page carries NO notes at all (stated on the site).
en: Lenin Internet Archive pages pref01, pref02, ch01-ch10 (utf-8). Every page repeats a header (author,
    title, "A POPULAR OUTLINE") before the first <hr>; it is kept only on pref01, where it pairs with the zh
    title block. Note markers: <a href="#fwV22...">; notes: a paragraph opening with <sup><a id/name="fwV22...">
    (ids are page-numbered, so unique across the book). MIA footer tables are navigation."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag, NavigableString, Comment
from extract import zh_body_paras, paragraphs, en_ed

ZH_ENC, EN_ENC = 'gb18030', 'utf-8'
SECS = CFG['sections']
prov = {}


def add(fname, enc, pieces):
    prov.setdefault(fname, {'encoding': enc, 'pieces': []})['pieces'] += pieces


# ---------------------------------------------------------------- zh
ZF = 'zh_15.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
start = z.index("<hr color='#808080' size='1'>") + len("<hr color='#808080' size='1'>")
toc = z.index('<table', start)
no_links = lambda h: None
zh = {}
anchors = [z.index("<a name='%s'></a>" % s['zh_anchor']) for s in SECS]
end = z.rindex('</body>')
for i, s in enumerate(SECS):
    frag = z[anchors[i]:anchors[i + 1] if i + 1 < len(SECS) else end]
    if i == 0:
        frag = z[start:toc] + frag            # title block of the work, before the contents table
    zh[s['key']] = zh_body_paras(frag, no_links, tables=True)
    add(ZF, ZH_ENC, [(s['key'], p['text']) for p in zh[s['key']]])

# ---------------------------------------------------------------- en
fn = lambda h: (lambda m: m.group(1) if m else None)(re.fullmatch(r'#(fw\w+)', h or ''))
NAV = {'footer', 'skip', 'updat', 'margin-bottom', 'title', 'subtitle'}


def note_start(p):
    """(label, note id) when paragraph p opens with <sup><a id|name="fw..."></sup> (or <sup><a class=anote>)"""
    first = next((x for x in p.children if not (isinstance(x, (NavigableString, Comment)) and not str(x).strip())
                  or isinstance(x, Tag)), None)
    while isinstance(first, Comment) or (isinstance(first, NavigableString) and not str(first).strip()):
        first = first.next_sibling
    if isinstance(first, Tag) and first.name in ('sup', 'a'):
        a = first if first.name == 'a' else first.find('a')
        nid = a and (a.get('id') or a.get('name'))
        if nid and nid.startswith('fw'):
            return first, nid
    return None


en, en_notes = {}, {}
for s in SECS:
    fname = s['en_file']
    soup = BeautifulSoup((RAW / fname).read_bytes().decode(EN_ENC), 'lxml')
    body = soup.body
    kids = list(body.children)
    hr = next(i for i, x in enumerate(kids) if isinstance(x, Tag) and x.name == 'hr')
    paras, cur = [], None
    for j, ch in enumerate(kids):
        if j < hr and s['key'] != SECS[0]['key']:
            continue                                   # repeated page header
        if isinstance(ch, Comment) or not isinstance(ch, (Tag, NavigableString)):
            continue
        if isinstance(ch, NavigableString):
            if str(ch).strip():
                paras += paragraphs([ch], fn, en_ed, tables=True)
            continue
        cls = set(ch.get('class') or [])
        if ch.name == 'p' and cls & NAV:
            continue
        if ch.name == 'table' and ('footer' in cls or ch.find(class_='footer') is not None):
            continue
        if re.fullmatch(r'h[1-6]', ch.name) and ch.get_text().strip() == 'Notes':
            continue
        if ch.name == 'p':
            ns = note_start(ch)
            if ns:
                lab_tag, cur = ns
                lab = lab_tag.get_text().strip()
                lab_tag.extract()
                assert cur not in en_notes, cur
                en_notes[cur] = {'label': lab, 'paras': [], 'text': ''}
            if cur is not None:
                for p in paragraphs([ch], lambda h: None, en_ed):
                    en_notes[cur]['paras'].append(p['html'])
                    en_notes[cur]['text'] += ('\n' if en_notes[cur]['text'] else '') + p['text']
                continue
        kind = 'sig' if (ch.name == 'p' and cls & {'sig', 'placedate'}) else ('meta' if j < hr and ch.name == 'h2' else None)
        for p in paragraphs([ch], fn, en_ed, tables=True):
            if kind: p['kind'] = kind
            paras.append(p)
    en[s['key']] = paras
    pieces = [(s['key'], p['text']) for p in paras]
    for k, n in en_notes.items():
        if k.startswith('fw') and n.get('_f') is None:
            n['_f'] = fname
            pieces += [(k, n['label']), (k, n['text'])]
    add(fname, EN_ENC, pieces)
for n in en_notes.values():
    n.pop('_f', None)

fnre = re.compile(r'data-fn="([\w-]+)"')
cited = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
missing = sorted(cited - set(en_notes)); uncited = sorted(set(en_notes) - cited)
assert not missing, missing
extra = {}
for k in uncited:
    sec = next(s['key'] for s in SECS if prov[s['en_file']]['pieces'] and any(x[0] == k for x in prov[s['en_file']]['pieces']))
    extra.setdefault(sec, []).append(k)

json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'],
                         'src': {'zh': [CFG['sources']['zh']['url'] + '#' + s['zh_anchor']],
                                 'en': [CFG['sources']['en']['files'][s['en_file']]]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': {}, 'en_notes': en_notes, 'extra_en_notes': extra, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-6s zh %3d (tbl %d)  en %3d (tbl %d)  kinds zh %s | en %s' % (
        k, len(zh[k]), sum(p['kind'] == 'tbl' for p in zh[k]), len(en[k]), sum(p['kind'] == 'tbl' for p in en[k]),
        ''.join(p['kind'][0] for p in zh[k][:6]), ''.join(p['kind'][0] for p in en[k][:6])))
print('en notes', len(en_notes), 'uncited', uncited)
