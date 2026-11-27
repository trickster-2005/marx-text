"""Theses on Feuerbach -> sections.json: two sections, each pairing the SAME version on both sides.
    marx1845   : zh part 1 (马克思1845年稿本)        <-> en original.htm (1938 translation of Marx's original, MECW 5)
    engels1888 : zh part 2 (恩格斯1888年发表的稿本)  <-> en engels.htm (Engels' 1888 version)
zh: one page holding both versions, separated by <hr size="1">; one note [1] after the grey rule, written
    as plain text; its marker in the title is plain "[1]" in a <font>. The marker is turned into a link
    (markup only, the characters stay) so the reader can open the note. Closing publication lines -> meta.
en original.htm: notes [1] [2] live on the MECW volume 5 notes page (footnote.htm#1, #2).
en engels.htm: content inside div.border; no notes."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup, Tag
from extract import zh_body_paras, en_page, paragraphs, ZH_META

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
prov = {}

# ---------------------------------------------------------------- zh
ZF = 'zh_1845.htm'
z = (RAW / ZF).read_bytes().decode(ZH_ENC)
top = z.index("<hr color='#808080' size='1'>") + len("<hr color='#808080' size='1'>")
mid = z.index('<hr size="1">', top)
notes_hr = z.index('<hr color="#C0C0C0"')
# title marker [1]: plain text in <font size="3"> -> link to the note (markup change only)
title_end = z.index('</p>', top)
head = z[top:title_end].replace('<font size="3">[1]</font>', '<a href="#zh-note-1">[1]</a>')
part1 = head + z[title_end:mid]
part2 = z[mid + len('<hr size="1">'):notes_hr]
fn = lambda h: 'zh1' if h == '#zh-note-1' else None


def zh_part(frag):
    ps = zh_body_paras(frag, fn)
    # publication lines after the last thesis (写于… / 卡·马克思写于… / 选自…) are metadata
    last_h = max(i for i, p in enumerate(ps) if p['kind'] == 'h')
    k = last_h + 2                            # thesis 十一 heading + its text
    for p in ps[k:]:
        p['kind'] = 'meta'
    return ps


zh = {'marx1845': zh_part(part1), 'engels1888': zh_part(part2)}
nsoup = BeautifulSoup('<div>' + z[notes_hr:z.lower().rindex('</body>')] + '</div>', 'lxml')
nps = paragraphs([nsoup.div], lambda h: None)
nps = [p for p in nps if p['text'].strip() != '注释：']
assert nps[0]['text'].startswith('[1]'), nps[0]['text'][:20]
first_h = nps[0]['html'].replace('[1]', '', 1)
zh_notes = {'zh1': {'label': '[1]', 'paras': [first_h] + [p['html'] for p in nps[1:]],
                    'text': '\n'.join([nps[0]['text'].replace('[1]', '', 1)] + [p['text'] for p in nps[1:]])}}
prov[ZF] = {'encoding': ZH_ENC, 'pieces': [(k, p['text']) for k in ('marx1845', 'engels1888') for p in zh[k]] +
            [('zh1', '[1]'), ('zh1', zh_notes['zh1']['text'])]}

# ---------------------------------------------------------------- en
en, en_notes = {}, {}
efn = lambda h: (lambda m: 'mecw5-' + m.group(1) if m else None)(re.search(r'footnote\.htm#(\d+)$', h or ''))
soup = BeautifulSoup((RAW / 'en_original.htm').read_bytes().decode(EN_ENC), 'lxml')
ps, ns, dr = en_page(soup.body, efn, 'original-')
assert not ns and not dr, (ns, dr)
en['marx1845'] = ps
prov['en_original.htm'] = {'encoding': EN_ENC, 'pieces': [('marx1845', p['text']) for p in ps]}

fsoup = BeautifulSoup((RAW / 'en_v5_footnote.htm').read_bytes().decode(EN_ENC), 'lxml')
pieces = []
for n in ('1', '2'):
    a = fsoup.find('a', attrs={'name': n})
    paras = []
    for sib in a.next_siblings:
        if isinstance(sib, Tag) and sib.name == 'a' and sib.get('name'):
            break
        if isinstance(sib, Tag) and sib.name == 'p':
            paras.append(sib)
    lab = paras[0].find('span', class_='term')
    label = lab.get_text().strip(); lab.extract()
    out = [p for x in paras for p in paragraphs([x], lambda h: None)]
    en_notes['mecw5-' + n] = {'label': label, 'paras': [p['html'] for p in out], 'text': '\n'.join(p['text'] for p in out)}
    pieces += [('mecw5-' + n, label), ('mecw5-' + n, en_notes['mecw5-' + n]['text'])]
prov['en_v5_footnote.htm'] = {'encoding': EN_ENC, 'pieces': pieces}

soup = BeautifulSoup((RAW / 'en_engels.htm').read_bytes().decode(EN_ENC), 'lxml')
ps, ns, dr = en_page(soup.find('div', class_='border'), lambda h: None, 'engels-')
assert not ns and not dr, (ns, dr)
en['engels1888'] = ps
prov['en_engels.htm'] = {'encoding': EN_ENC, 'pieces': [('engels1888', p['text']) for p in ps]}

S = CFG['sections']
json.dump({'sections': [{'key': s['key'], 'zh_title': s['zh_title'], 'en_title': s['en_title'],
                         'src': {'zh': [CFG['sources']['zh']['url']], 'en': [CFG['sources']['en']['files'][s['en_file']]]}} for s in S],
           'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k in ('marx1845', 'engels1888'):
    print('%-10s zh %2d (%s)  en %2d (%s)' % (k, len(zh[k]), ''.join(p['kind'][0] for p in zh[k]), len(en[k]), ''.join(p['kind'][0] for p in en[k])))
print('notes zh', list(zh_notes), 'en', list(en_notes))
