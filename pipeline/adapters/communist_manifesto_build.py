"""Split zh / en Manifesto pages into sections, paragraphs and notes -> sections.json"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from ctx import CFG, RAW, BUILD, SITE, ROOT
import json, re, sys
from bs4 import BeautifulSoup, Tag
from extract import paragraphs, render, Flow


SECTIONS = [(s['key'], s['zh_anchor'], s['zh_title'], s['en_file'], s['en_heading']) for s in CFG['sections']]

# ---------------------------------------------------------------- zh
zh_html = open(RAW / 'zh_01.htm', 'rb').read().decode('gb18030')
zh_fn = lambda h: (lambda m: 'zh' + m.group(1) if m else None)(re.fullmatch(r'#_ftn(\d+)', h))
zh_ed = lambda t: t.name == 'font' and (t.get('color') or '').lower() == '#003e00'


def zh_region(a, b):
    i = zh_html.index("<a name='%s'></a>" % a)
    j = zh_html.index(b, i) if b else len(zh_html)
    return zh_html[i:j]


def zh_paras(fragment):
    soup = BeautifulSoup('<div>' + fragment + '</div>', 'lxml')
    div = soup.div
    # mark publication-info tables (right aligned) as meta
    out = []
    f = Flow(zh_fn, zh_ed)
    for ch in list(div.children):
        is_meta = isinstance(ch, Tag) and ch.name == 'div' and (ch.get('align') or '').lower() == 'right'
        is_sig = isinstance(ch, Tag) and ch.name == 'p' and (ch.get('align') or '').lower() == 'right'
        if is_meta or is_sig:
            f.flush()
            g = Flow(zh_fn, zh_ed)
            g.walk(ch); g.flush()
            for p in g.paras:
                h, t = render(p['toks'])
                if t.strip():
                    f.paras.append({'kind': 'meta' if is_meta else 'sig', 'rendered': (h, t)})
            continue
        wrap = BeautifulSoup('<div></div>', 'lxml').div
        wrap.append(ch)
        f.walk(wrap)
    f.flush()
    for p in f.paras:
        h, t = p['rendered'] if 'rendered' in p else render(p['toks'])
        if t.strip():
            out.append({'kind': p['kind'], 'html': h, 'text': t})
    return out


zh_notes_start = zh_html.index('<hr color="#C0C0C0" width="60%" size="1" align="left">')
zh = {}
for k, (key, anc, title, _, _) in enumerate(SECTIONS):
    nxt = "<a name='%s'></a>" % SECTIONS[k + 1][1] if k + 1 < len(SECTIONS) else None
    frag = zh_region(anc, nxt) if nxt else zh_html[zh_html.index("<a name='12'></a>"):zh_notes_start]
    ps = zh_paras(frag)
    assert ps[0]['text'].startswith(title), (key, ps[0]['text'][:30])
    zh[key] = ps

# zh notes
notes_html = zh_html[zh_notes_start:zh_html.index("<a name='13'></a>")]
zh_notes = {}
parts = re.split(r"(<a name='_ftn\d+' title href='#_ftnref\d+'><sup>\[\d+\]</sup></a>)", notes_html)
for i in range(1, len(parts), 2):
    n = re.search(r"_ftn(\d+)'", parts[i]).group(1)
    ps = paragraphs([BeautifulSoup('<div>' + parts[i + 1] + '</div>', 'lxml').div], lambda h: None)
    zh_notes['zh' + n] = {'label': '[%s]' % n, 'paras': [p['html'] for p in ps], 'text': '\n'.join(p['text'] for p in ps)}

# zh name index (zh-only appendix)
idx_html = zh_html[zh_html.index("<a name='13'></a>"):zh_html.rindex("<hr size='1'>")]
zh_index = paragraphs([BeautifulSoup('<div>' + idx_html + '</div>', 'lxml').div], lambda h: None)

# ---------------------------------------------------------------- en
en = {}
en_notes = {}
for fname in ['preface', 'ch01', 'ch02', 'ch03', 'ch04']:
    soup = BeautifulSoup(open(RAW / ('en_%s.htm' % fname), encoding='utf-8').read(), 'lxml')
    border = soup.find('div', class_='border')
    fn = lambda h, f=fname: (lambda m: '%s-%s' % (f, m.group(1)) if m else None)(re.fullmatch(r'#([ae]\d+)', h))
    ed = lambda t: t.name == 'span' and ('inote' in (t.get('class') or []) or 'context' in (t.get('class') or []))
    content, cur_note = [], None
    for ch in list(border.children):
        if not isinstance(ch, Tag):
            content.append(ch); continue
        cls = ch.get('class') or []
        if cur_note is not None and re.fullmatch(r'h[1-6]', ch.name) and ch.get_text().strip() == '* * *':
            # separator inside the notes area: following paragraphs are a separate, unnumbered MIA note
            cur_note = '%s-x' % fname
            en_notes[cur_note] = {'label': '* * *', 'paras': [], 'text': ''}
            continue
        if ch.name == 'p' and 'information' in cls:
            info = ch.find('span', class_='info') or ch.find('sup', class_='enote')
            a = info.find('a') if info else None
            if a is not None and a.get('name'):
                cur_note = '%s-%s' % (fname, a['name'])
                lab = a.get_text().strip()
                info.extract()
                en_notes[cur_note] = {'label': lab, 'paras': [], 'text': ''}
            ps = paragraphs([ch], lambda h: None, ed)
            for p in ps:
                en_notes[cur_note]['paras'].append(p['html'])
                en_notes[cur_note]['text'] += ('\n' if en_notes[cur_note]['text'] else '') + p['text']
            continue
        if ch.name == 'p' and ('title' in cls or 'footer' in cls or 'skip' in cls or 'next' in cls):
            continue
        if ch.name == 'hr':
            content.append(ch); continue
        content.append(ch)
    ps = []
    for ch in content:
        if isinstance(ch, Tag):
            kind_override = 'sig' if (ch.name == 'p' and 'sig' in (ch.get('class') or [])) else None
            for p in paragraphs([ch], fn, ed):
                if kind_override: p['kind'] = kind_override
                ps.append(p)
        else:
            if str(ch).strip():
                ps.extend(paragraphs([ch], fn, ed))
    # assign to sections by heading
    heads = [s for s in SECTIONS if s[3] == fname]
    cur = None
    for p in ps:
        hit = [s for s in heads if p['kind'] == 'h' and p['text'].strip().startswith(s[4])]
        if hit:
            cur = hit[0][0]
            en[cur] = []
        if cur is None:
            continue   # e.g. "Preface" h1 / toc
        en[cur].append(p)

for s in SECTIONS:
    assert s[0] in en, s

json.dump({'sections': [{'key': s[0], 'zh_title': s[2], 'en_title': s[4]} for s in SECTIONS],
           'zh': zh, 'en': en, 'zh_notes': zh_notes, 'en_notes': en_notes, 'zh_index': zh_index,
           'extra_en_notes': {'ch4': [k for k in en_notes if k == 'ch04-x']}},
          open(BUILD / 'sections.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in SECTIONS:
    print('%-6s zh %3d  en %3d' % (s[0], len(zh[s[0]]), len(en[s[0]])))
print('notes zh', len(zh_notes), 'en', len(en_notes), 'index paras', len(zh_index))
