"""Generic independent check, for adapters that record provenance in sections.json:
    provenance: {raw file name: {"encoding": enc, "pieces": [[label, text], ...in page order]}}
Every piece must be found verbatim (whitespace-insensitive) and in order in the raw page's plain text;
every piece of raw text NOT included is listed for manual confirmation (navigation, TOC, thanks, ...)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import RAW, BUILD
import json, re, html

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))


def rawtext(h):
    h = re.sub(r'(?is)<(script|style|title)\b.*?</\1>', '', h)
    h = re.sub(r'(?s)<!--.*?-->', '', h)
    # strip real tags only: like a browser, '<' followed by a non-ASCII letter (e.g. <假装的>) is text
    t = html.unescape(re.sub(r'<[A-Za-z/!?][^>]*>', '', h))
    return re.sub(r'\s+', '', t.replace('　', ' ').replace('\xa0', ' '))


def strip(s): return re.sub(r'\s+', '', s.replace('　', ' ').replace('\xa0', ' '))


FAIL = []
quiet = '--quiet' in sys.argv
for fname, pv in d['provenance'].items():
    raw = rawtext((RAW / fname).read_bytes().decode(pv['encoding']))
    pos, left, total = 0, [], 0
    for lab, p in pv['pieces']:
        s = strip(p)
        if not s: continue
        k = raw.find(s, pos)
        if k < 0:
            print('!! NOT FOUND', fname, lab, s[:80]); FAIL.append(fname); break
        if k > pos: left.append(raw[pos:k])
        pos = k + len(s); total += len(s)
    else:
        if pos < len(raw): left.append(raw[pos:])
        print(f'== {fname}: {len(pv["pieces"])} pieces, {total} chars matched verbatim; {sum(map(len, left))} chars of raw text not included:')
        for x in left:
            if not quiet or len(x) > 0: print('   -', x[:200] + ('…' if len(x) > 200 else ''))
if FAIL:
    sys.exit('VERIFY FAILED: ' + ', '.join(FAIL))
print('VERIFY OK (%d files)' % len(d['provenance']))
