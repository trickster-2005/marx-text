"""Traditional-character version of every zh paragraph/note, with OpenCC s2tw (glyphs only, no
vocabulary changes; never s2twp). Fails if any conversion changes a string's length."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import CFG, BUILD
import json, re, opencc
from collections import Counter
s2tw = opencc.OpenCC('s2tw.json'); tw2s = opencc.OpenCC('tw2s.json')
d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
bad_len, nonround = [], Counter()


def conv_text(part):
    t = s2tw.convert(part)
    if len(t) != len(part): bad_len.append((part[:40], t[:40]))
    back = tw2s.convert(t)
    for a, b, c in zip(part, t, back):
        if a != c: nonround[(a, b, c)] += 1
    return t


def conv_html(h):
    return ''.join(p if p.startswith('<') else conv_text(p) for p in re.split(r'(<[^>]+>)', h))


zh_t = {k: [conv_html(p['html']) for p in ps] for k, ps in d['zh'].items()}
notes_t = {k: [conv_html(h) for h in n['paras']] for k, n in d.get('zh_notes', {}).items()}
index_t = [conv_html(p['html']) for p in d.get('zh_index', [])]
app_t = {a['key']: [conv_html(p['html']) for p in a['paras']] for a in d.get('appendices', [])}
# short strings of our own or from the config (titles, part names, source labels, notices)
misc_src = [s['zh_title'] for s in d['sections']] + [a['zh_title'] for a in d.get('appendices', [])]
misc_src += ['人名索引（仅中文版）', CFG['title']['zh'], CFG['authors']['zh'], CFG['sources']['zh']['label']]
misc_src += [p['zh'] for p in CFG.get('parts', [])] + list(CFG.get('notices', {}).values()) + list(CFG.get('remarks', {}).values())
if CFG.get('work_notice'): misc_src.append(CFG['work_notice'])
misc_src += sorted({n['group'] for n in d.get('zh_notes', {}).values() if n.get('group')})
misc = {s: s2tw.convert(s) for s in misc_src}
json.dump({'zh': zh_t, 'notes': notes_t, 'index': index_t, 'appendices': app_t, 'misc': misc},
          open(BUILD / 'trad.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('length mismatches:', len(bad_len), bad_len[:5])
print('chars where simplified->tw->simplified differs from source:')
for (a, b, c), n in nonround.most_common(): print(f'  source {a} -> 繁 {b} -> back {c}  ×{n}')
if bad_len:
    sys.exit('TRADIFY FAILED: length changed')
