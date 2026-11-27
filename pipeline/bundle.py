"""Write the static site data for one work.

    site/<slug>/manifest.json      work info, sources, table of contents, counts
    site/<slug>/s/<key>.json       one file per section (rows, paragraphs, the notes it cites)
    site/works.json                shelf: every work whose work.json has status "published"

Generic input (build/<slug>/sections.json, written by the adapter):
    sections        [{key, zh_title, en_title, en_label?, part?}]
    zh / en         {key: [{kind, html, text}]}
    zh_notes / en_notes   {id: {label, paras, text}}
    extra_zh_notes / extra_en_notes  {key: [note ids listed at the end of a section without a marker]}
    appendices      [{key, zh_title, en_title?, paras}]   (zh-only material such as a name index)
    zh_index        legacy form of a single appendix (Manifesto)
work.json may add:  notices {key: text}  (source gap, shown with a warning at the top of a section and in the TOC),
                    remarks {key: text}  (neutral note at the top of a section),
                    parts [{key, zh, en}], status
Only b / i / br / span.ed / sup.fn / sup.gl (inert link marker) markup is allowed through."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import CFG, BUILD, SITE, ROOT, RAW
import json, re, os, shutil

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
A = json.load(open(BUILD / 'alignment.json', encoding='utf-8'))
T = json.load(open(BUILD / 'trad.json', encoding='utf-8'))
MISC = T.get('misc', {})

ALLOWED = re.compile(r'</?(b|i|br|table|tr|td)>|<span class="ed">|</span>|<sup class="fn" data-fn="[\w-]+">|<sup class="gl">|</sup>|'
                     r'<img class="f" src="[\w./-]+"(?: width="\d+")?(?: height="\d+")? alt="">')


def chk(h):
    h = h.replace('</span><span class="ed">', '')   # merge adjacent editor-note spans (markup only)
    rest = ALLOWED.sub('', h)
    assert '<' not in rest and '>' not in rest.replace('&gt;', ''), h[:200]
    return h


def tr(s):
    """traditional form of a short UI string produced by tradify.py"""
    return MISC.get(s, s)


K = lambda k: {'p': 'p', 'h': 'h', 'sig': 's', 'meta': 'm', 'note': 'n', 'tbl': 't'}[k]
fnre = re.compile(r'data-fn="([\w-]+)"')
zh_notes, en_notes = d.get('zh_notes', {}), d.get('en_notes', {})
appendices = list(d.get('appendices', []))
if d.get('zh_index'):
    appendices.append({'key': 'idx', 'zh_title': '人名索引（仅中文版）', 'en_title': 'Name index (Chinese edition only)',
                       'paras': d['zh_index'], 'trad': T['index'],
                       'src': {'zh': [CFG['sources']['zh']['url'] + '#13']}})   # Manifesto: index is anchor 13 of the zh page

out_dir = SITE / 's'
if out_dir.exists():
    shutil.rmtree(out_dir)
out_dir.mkdir(parents=True)
# images the pages show (work.json "assets", kept in raw/<slug>/<subfolder>/): copied to site/<slug>/img/
if CFG.get('assets'):
    img_dir = SITE / 'img'
    if img_dir.exists():
        shutil.rmtree(img_dir)
    for rel in CFG['assets']:
        dst = img_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAW / rel, dst)
for old in ('data.json',):           # single-file format of the first site version
    if (SITE / old).exists():
        os.remove(SITE / old)

notices = CFG.get('notices', {})
remarks = CFG.get('remarks', {})


def zh_note(x):
    n = {'l': zh_notes[x]['label'], 's': [chk(h) for h in zh_notes[x]['paras']], 't': [chk(h) for h in T['notes'][x]]}
    if zh_notes[x].get('group'):      # e.g. Marx's own notes vs editors' notes on the same page
        n['g'] = {'s': zh_notes[x]['group'], 't': tr(zh_notes[x]['group'])}
    return n




def section_sources(s):
    """original web pages of a section, for the reader's source links: {zh: [urls], en: [urls]}.
    Taken from sections.json ('src', written by the adapter) or worked out from work.json:
    zh_file / en_file name a raw file in sources.*.files; the Manifesto style uses zh_anchor / en_file."""
    if s.get('src'):
        return s['src']
    c = next((x for x in CFG.get('sections', []) if x['key'] == s['key']), {})
    out = {}
    for lang in ('zh', 'en'):
        files = CFG['sources'][lang].get('files', {})
        urls = []
        f = c.get(lang + '_file')
        if f:
            for name in (f if isinstance(f, list) else [f]):
                key = name if name in files else '%s_%s.htm' % (lang, name)
                if key in files: urls.append(files[key])
        elif lang == 'zh' and c.get('zh_anchor'):
            urls.append(CFG['sources']['zh']['url'] + '#' + c['zh_anchor'])
        if urls: out[lang] = urls
    return out


toc, used_zn, used_en = [], set(), set()
stats = {'rows': 0, 'non': 0, 'zo': 0, 'eo': 0, 'zp': 0, 'ep': 0}
for s in d['sections']:
    k = s['key']
    zh = [{'k': K(p['kind']), 's': chk(p['html']), 't': chk(T['zh'][k][i])} for i, p in enumerate(d['zh'][k])]
    en = [{'k': K(p['kind']), 'h': chk(p['html'])} for p in d['en'][k]]
    zn = []
    [zn.append(x) for p in zh for x in fnre.findall(p['s']) if x not in zn]
    zn += [x for x in d.get('extra_zh_notes', {}).get(k, []) if x not in zn]
    enn = []
    [enn.append(x) for p in en for x in fnre.findall(p['h']) if x not in enn]
    enn += [x for x in d.get('extra_en_notes', {}).get(k, []) if x not in enn]
    for x in zn: assert x in zh_notes, (k, x)
    for x in enn: assert x in en_notes, (k, x)
    used_zn.update(zn); used_en.update(enn)
    rows = [[b[0], b[1]] for b in A[k]]
    for r in rows:
        stats['rows'] += 1
        if len(r[0]) != 1 or len(r[1]) != 1: stats['non'] += 1
        if not r[1]: stats['zo'] += len(r[0])
        if not r[0]: stats['eo'] += len(r[1])
    stats['zp'] += len(zh); stats['ep'] += len(en)
    sec = {'key': k, 'zt': s['zh_title'], 'ztt': tr(s['zh_title']), 'et': s.get('en_title', ''),
           'rows': rows, 'zh': zh, 'en': en, 'zn': zn, 'enn': enn,
           'zhNotes': {x: zh_note(x) for x in zn},
           'enNotes': {x: {'l': en_notes[x]['label'], 'h': [chk(h) for h in en_notes[x]['paras']]} for x in enn}}
    if k in notices:
        sec['notice'] = {'s': notices[k], 't': tr(notices[k])}
    if k in remarks:
        sec['remark'] = {'s': remarks[k], 't': tr(remarks[k])}
    json.dump(sec, open(out_dir / (k + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    item = {'key': k, 'zt': s['zh_title'], 'ztt': tr(s['zh_title']), 'et': s.get('en_title', ''),
            'n': len(rows)}
    for f in ('en_label', 'part'):
        if s.get(f): item[f] = s[f]
    if k in notices: item['gap'] = 1
    src = section_sources(s)
    if src: item['src'] = src
    toc.append(item)

for i, a in enumerate(appendices):
    trad = a.get('trad') or T.get('appendices', {}).get(a['key'])
    paras = [{'k': K(p['kind']), 's': chk(p['html']), 't': chk(trad[j])} for j, p in enumerate(a['paras'])]
    json.dump({'key': a['key'], 'appendix': 1, 'zt': a['zh_title'], 'ztt': tr(a['zh_title']), 'et': a.get('en_title', ''),
               'paras': paras}, open(out_dir / (a['key'] + '.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    item = {'key': a['key'], 'zt': a['zh_title'], 'ztt': tr(a['zh_title']), 'et': a.get('en_title', ''), 'appendix': 1}
    if a.get('src'): item['src'] = a['src']
    toc.append(item)

parts = [{'key': p['key'], 's': p['zh'], 't': tr(p['zh']), 'en': p.get('en', '')} for p in CFG.get('parts', [])]
manifest = {'slug': CFG['slug'], 'title': {'s': CFG['title']['zh'], 't': tr(CFG['title']['zh']), 'en': CFG['title']['en']},
            'authors': {'s': CFG['authors']['zh'], 't': tr(CFG['authors']['zh']), 'en': CFG['authors']['en']},
            'year': CFG.get('year'), 'retrieved': CFG['retrieved'],
            'sources': {l: {'label': v['label'], 'labelt': tr(v['label']) if l == 'zh' else v['label'], 'url': v['url']}
                        for l, v in CFG['sources'].items()},
            'langs': ['zh', 'en'], 'toc': toc, 'parts': parts, 'stats': stats}
if CFG.get('work_notice'):
    manifest['notice'] = {'s': CFG['work_notice'], 't': tr(CFG['work_notice'])}
json.dump(manifest, open(SITE / 'manifest.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

size = sum(f.stat().st_size for f in out_dir.iterdir()) // 1024
big = max(out_dir.iterdir(), key=lambda f: f.stat().st_size)
print('sections %d (+%d appendices), %d KB total, largest %s %d KB' % (len(d['sections']), len(appendices), size, big.name, big.stat().st_size // 1024))
print('rows %(rows)d, non-1:1 %(non)d, zh-only paras %(zo)d, en-only paras %(eo)d' % stats)
print('unreferenced zh notes:', sorted(set(zh_notes) - used_zn))
print('unreferenced en notes:', sorted(set(en_notes) - used_en))

# ---------------------------------------------------------------- shelf
shelf = []
for wj in sorted((ROOT / 'works').glob('*/work.json')):
    c = json.load(open(wj, encoding='utf-8'))
    m = ROOT / 'site' / c['slug'] / 'manifest.json'
    if c.get('status') != 'published' or not m.exists():
        continue
    mm = json.load(open(m, encoding='utf-8'))
    shelf.append({'slug': c['slug'], 'title': mm['title'], 'authors': mm['authors'], 'year': mm['year'],
                  'sections': sum(1 for t in mm['toc'] if not t.get('appendix')), 'rows': mm['stats']['rows'],
                  'gaps': sum(1 for t in mm['toc'] if t.get('gap'))})
shelf.sort(key=lambda w: w['year'] or 0)
json.dump(shelf, open(ROOT / 'site' / 'works.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('works.json:', [w['slug'] for w in shelf])
