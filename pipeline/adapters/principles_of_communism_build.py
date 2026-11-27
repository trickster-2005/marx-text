"""Engels, The Principles of Communism -> sections.json (one section: the 25 questions)
zh: one standard page (gb2312), notes [1] [2]; no bottom navigation rule.
en: one MIA page (iso-8859-1). Questions are h4 ("— 1 — / What is Communism?").
    Markers [1]-[4] link to notes nb..ne. Notes 5 and 6 are linked from the words "Chartists" and
    "National Reformers": those links are unwrapped (the words stay plain text) and the two notes are
    listed at the end of the section. The "Document Introduction" link at the top is navigation; the
    editors' introduction itself (after the Footnotes heading, label "Introduction") becomes note "intro".
    Q9 / Q22 / Q23: the zh has no answer / "保留原案"; the en prints the June 1847 draft's answers."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD
import json, re
from bs4 import BeautifulSoup
from extract import zh_page, en_page

ZH_ENC, EN_ENC = 'gb18030', 'cp1252'
s = CFG['sections'][0]
k = s['key']
prov = {}

zh, zh_notes = zh_page((RAW / s['zh_file']).read_bytes().decode(ZH_ENC), 'zh')
prov[s['zh_file']] = {'encoding': ZH_ENC, 'pieces': [(k, p['text']) for p in zh] +
                      [x for n, v in zh_notes.items() for x in ((n, v['label']), (n, v['text']))]}

soup = BeautifulSoup((RAW / s['en_file']).read_bytes().decode(EN_ENC), 'lxml')
body = soup.body
word_links = []
for a in body.find_all('a', href=True):
    if re.fullmatch(r'#(n[b-f]|6)', a['href']) and not re.fullmatch(r'\s*\[\d+\]\s*', a.get_text()):
        word_links.append((a.get_text(), a['href'][1:])); a.unwrap()
for a in body.find_all('a', href='#intro'):          # "Document Introduction" navigation link
    a.find_parent('p').decompose()
intro = body.find('a', href='#1.1')                  # label of the editors' introduction
intro['name'] = 'intro'
fn = lambda h: (lambda m: m.group(1) if m else None)(re.fullmatch(r'#(n[b-f]|6)', h or ''))
en, en_notes, dropped = en_page(body, fn, '')
assert not dropped, dropped
prov[s['en_file']] = {'encoding': EN_ENC, 'pieces': [(k, p['text']) for p in en] +
                      [x for n, v in en_notes.items() for x in ((n, v['label']), (n, v['text']))]}

fnre = re.compile(r'data-fn="([\w-]+)"')
cited = {x for p in en for x in fnre.findall(p['html'])}
uncited = [n for n in en_notes if n not in cited]
json.dump({'sections': [{'key': k, 'zh_title': s['zh_title'], 'en_title': s['en_title']}],
           'zh': {k: zh}, 'en': {k: en}, 'zh_notes': zh_notes, 'en_notes': en_notes,
           'extra_en_notes': {k: uncited}, 'provenance': prov},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('zh %d paras (%s)  en %d paras (%s)' % (len(zh), ''.join(p['kind'][0] for p in zh[:8]), len(en), ''.join(p['kind'][0] for p in en[:8])))
print('notes zh %s  en %s; word links unwrapped %s; listed at end %s' % (list(zh_notes), list(en_notes), word_links, uncited))
