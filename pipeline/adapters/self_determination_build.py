"""Lenin, The Right of Nations to Self-Determination (1914) -> sections.json
zh: one page (gb2312). Title block (title, dates) + an untitled introduction, then ten sections at <h3>; a
    postscript after <hr width=50%> at the end of section 10, then the source lines (写于… 选自《列宁选集》第2卷…,
    kind meta). Notes [n] (no <sup>), ids _ftnN / _ftnNa, after a grey rule; all are editors' notes (Lenin's own
    footnotes are printed in the text in square brackets). One entry is labelled "[53]、[53a]" (one text for both).
en: Lenin Internet Archive ch01..ch10 (utf-8, CW vol. 20). Every page repeats a header (author, title) before the
    first <hr>; it is kept only on ch01, where it pairs with the zh title block. ch01 opens with the introduction,
    then <h4>1. ...</h4>. Note markers <sup class=endnote><a href="#fwV20...">; notes p.endnote after "Notes"
    (ids are page-numbered, unique across the work: ...P452F01 Lenin's own footnotes, ...E178 editors' notes)."""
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
ZF = 'zh_191402-05.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
TOP = "<hr color='#808080' size='1'>"
start = z.index(TOP) + len(TOP)
notes_at = z.index('<hr color="#C0C0C0"')
h3 = [m.start() for m in re.finditer(r'<h3[^>]*>', z)]
assert len(h3) == len(SECS), len(h3)
zfn = lambda h: (lambda m: 'zh' + m.group(1) if m else None)(re.fullmatch(r'#_ftn(\d+[a-z]?)', h or ''))
META = re.compile(r'^(写于|载于|按.{0,6}原文刊印|选自|署名)')
zh = {}
for i, s in enumerate(SECS):
    a = start if i == 0 else h3[i]
    b = h3[i + 1] if i + 1 < len(SECS) else notes_at
    ps = zh_body_paras(z[a:b], zfn)
    for p in ps:
        if META.match(p['text'].strip()):
            p['kind'] = 'meta'
    zh[s['key']] = ps
    add(ZF, ZH_ENC, [(s['key'], p['text']) for p in ps])

LABEL = re.compile(r"(<a name='_ftn(\d+[a-z]?)'[^>]*>\s*(\[\d+[a-z]?\])\s*</a>)")
end = z.rindex('</span>')
head = z[notes_at:end]
parts = LABEL.split(head)
zh_notes, order, pending = {}, [], []
for i in range(1, len(parts), 4):
    n, label, rest = parts[i + 1], parts[i + 2], parts[i + 3]
    ps = paragraphs([BeautifulSoup('<div>' + rest + '</div>', 'lxml').div], lambda x: None)
    nid = 'zh' + n
    assert nid not in zh_notes, nid
    text = '\n'.join(p['text'] for p in ps)
    zh_notes[nid] = {'label': label, 'paras': [p['html'] for p in ps], 'text': text}
    order += [(nid, label), (nid, text)]
    if text.strip() == '、':                # "[53]、[53a] text": the text belongs to both
        pending.append(nid)
    elif pending:
        for q in pending:
            zh_notes[q]['paras'] = zh_notes[nid]['paras']
            zh_notes[q]['label'] = zh_notes[q]['label'] + '、' + label
        pending = []
add(ZF, ZH_ENC, order)

# ---------------------------------------------------------------- en
fn = lambda h: (lambda m: m.group(1) if m else None)(re.fullmatch(r'#(fw\w+)', h or ''))
NAV = {'footer', 'skip', 'updat', 'margin-bottom', 'title', 'subtitle'}


def note_start(p):
    """(label tag, note id) when paragraph p opens with <sup><a id|name="fw..."></sup>"""
    first = next((x for x in p.children if isinstance(x, Tag) or (isinstance(x, NavigableString)
                  and not isinstance(x, Comment) and str(x).strip())), None)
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
    kids = list(soup.body.children)
    hr = next(i for i, x in enumerate(kids) if isinstance(x, Tag) and x.name == 'hr')
    paras, cur, mine = [], None, []
    for j, ch in enumerate(kids):
        if j < hr and s['key'] != SECS[0]['key']:
            continue                                   # repeated page header
        if isinstance(ch, Comment) or not isinstance(ch, (Tag, NavigableString)):
            continue
        if isinstance(ch, NavigableString):
            if str(ch).strip():
                paras += paragraphs([ch], fn, en_ed)
            continue
        cls = set(ch.get('class') or [])
        if ch.name == 'p' and cls & NAV:
            continue
        if ch.name == 'table' and ('footer' in cls or ch.find(class_='footer') is not None):
            continue
        if ch.name == 'hr' and 'end' in cls:
            cur = None                                 # end of the notes area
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
                mine.append(cur)
            if cur is not None:
                for p in paragraphs([ch], lambda h: None, en_ed):
                    en_notes[cur]['paras'].append(p['html'])
                    en_notes[cur]['text'] += ('\n' if en_notes[cur]['text'] else '') + p['text']
                continue
        kind = 'meta' if (j < hr and ch.name == 'h2') or (ch.name == 'p' and 'information' in cls) else None
        for p in paragraphs([ch], fn, en_ed):
            if kind: p['kind'] = kind
            paras.append(p)
    en[s['key']] = paras
    add(fname, EN_ENC, [(s['key'], p['text']) for p in paras] +
        [x for k in mine for x in ((k, en_notes[k]['label']), (k, en_notes[k]['text']))])

fnre = re.compile(r'data-fn="([\w-]+)"')
ec = {x for k in en for p in en[k] for x in fnre.findall(p['html'])}
zc = {x for k in zh for p in zh[k] for x in fnre.findall(p['html'])}
missing = sorted((ec - set(en_notes)) | (zc - set(zh_notes)))
assert not missing, missing
print('uncited: en', sorted(set(en_notes) - ec), 'zh', sorted(set(zh_notes) - zc))
# notes cited only inside another note: listed at the end of the section whose page holds them
extra_en = {}
for s in SECS:
    for k, _ in prov[s['en_file']]['pieces']:
        if k in en_notes and k not in ec and k not in extra_en.get(s['key'], []):
            extra_en.setdefault(s['key'], []).append(k)

json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'],
                         'src': {'zh': [CFG['sources']['zh']['url']],
                                 'en': [CFG['sources']['en']['files'][s['en_file']]]}} for s in SECS],
           'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes, 'extra_en_notes': extra_en, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECS:
    k = s['key']
    print('%-4s zh %3d  en %3d   kinds zh %s | en %s' % (k, len(zh[k]), len(en[k]),
          ''.join(p['kind'][0] for p in zh[k][:6]), ''.join(p['kind'][0] for p in en[k][:6])))
print('notes zh %d en %d' % (len(zh_notes), len(en_notes)))
