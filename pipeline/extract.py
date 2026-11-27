"""Extract paragraphs from marxists.org pages.

Principle: never alter characters. We only
  - drop navigation / markup,
  - collapse HTML whitespace the way a browser does (CJK-aware segment-break rule),
  - strip leading/trailing whitespace (incl. U+3000 indentation) of a paragraph/line,
  - keep inline bold/italic, footnote references, and inline editor notes.
"""
import re, html
from bs4 import BeautifulSoup, NavigableString, Tag, Comment

BLOCK = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'div', 'table', 'tr', 'td', 'th',
         'blockquote', 'hr', 'center', 'ul', 'ol', 'li', 'tbody', 'dl', 'dt', 'dd'}
CJK = re.compile(r'[⺀-鿿豈-﫿＀-￯　-〿‐-⁯]')
WS = ' \t\r\n\f'


IMG = None   # optional hook set by an adapter: img src -> site path or None; such an <img> becomes an image token


class Flow:
    def __init__(self, fn_href, ed_test=None, tables=False):
        self.fn_href = fn_href          # href -> footnote id or None
        self.ed_test = ed_test or (lambda tag: False)
        self.tables = tables            # True: a data <table> becomes one paragraph of kind 'tbl' (opt-in)
        self.paras, self.cur, self.pbr, self.kind = [], [], 0, 'p'

    def table(self, tag):
        """one 'tbl' paragraph: <table><tr><td>..</td></tr></table> (cell attributes dropped);
        plain text = the cells in reading order, one per line. Navigation tables (class footer) are skipped."""
        if 'footer' in (tag.get('class') or []) or tag.find(class_='footer') is not None:
            return
        cap = tag.find('caption')
        if cap is not None and cap.find_parent('table') is tag:   # <caption>: its own paragraph before the table
            g = Flow(self.fn_href, self.ed_test)
            g.walk(cap); g.flush()
            self.paras.extend(g.paras)
        rows_h, texts = [], []
        for tr in tag.find_all('tr'):
            if tr.find_parent('table') is not tag:
                continue
            cells = []
            for td in tr.find_all(['td', 'th']):
                if td.find_parent('table') is not tag:
                    continue
                g = Flow(self.fn_href, self.ed_test, True)      # a nested table stays a table
                g.walk(td); g.flush()
                toks = []
                hs, ts = [], []
                for p in g.paras:
                    if 'rendered' in p:                     # nested table
                        if toks:
                            h0, t0 = render(toks); hs.append(h0); ts.append(t0); toks = []
                        hs.append(p['rendered'][0]); ts.append(p['rendered'][1])
                        continue
                    if toks: toks.append(('br',))
                    toks += p['toks']
                if toks or not hs:
                    h0, t0 = render(toks); hs.append(h0); ts.append(t0)
                h, t = ''.join(hs), '\n'.join(x for x in ts if x)
                cells.append(h); texts.append(t)
            if cells:
                rows_h.append('<tr>' + ''.join('<td>%s</td>' % c for c in cells) + '</tr>')
        if any(t.strip() for t in texts):
            self.paras.append({'kind': 'tbl', 'rendered': ('<table>' + ''.join(rows_h) + '</table>', '\n'.join(texts))})

    def flush(self):
        toks = self.cur
        while toks and toks[0][0] == 'br': toks.pop(0)
        while toks and toks[-1][0] == 'br': toks.pop()
        if any((t[0] == 't' and t[1].strip(WS + '　\xa0')) or t[0] in ('fn', 'img') for t in toks):
            self.paras.append({'kind': self.kind, 'toks': toks})
        self.cur, self.pbr, self.kind = [], 0, 'p'

    def _resolve_br(self, s):
        if self.pbr >= 2:
            self.flush()
        elif self.pbr == 1:
            if s.lstrip(WS).startswith('　'):
                self.flush()               # zh: single <br> + fullwidth indent = new paragraph
            else:
                self.cur.append(('br',))
        self.pbr = 0

    def text(self, s, marks):
        if not s.strip(WS):
            if self.pbr == 0:
                self.cur.append(('t', s, marks))
            return
        self._resolve_br(s)
        self.cur.append(('t', s, marks))

    def fn(self, fid, label):
        self._resolve_br('')
        self.cur.append(('fn', fid, label))

    def walk(self, node, marks=frozenset()):
        for ch in list(node.children):
            if isinstance(ch, Comment):
                continue
            if isinstance(ch, NavigableString):
                self.text(str(ch), marks)
                continue
            if not isinstance(ch, Tag):
                continue
            name = ch.name.lower()
            if name == 'img' and IMG is not None and IMG(ch.get('src') or ''):
                self._resolve_br('')
                self.cur.append(('img', IMG(ch.get('src')), ch.get('width'), ch.get('height')))
                continue
            if name in ('script', 'style', 'img', 'meta', 'link', 'title'):
                continue
            if name == 'br':
                self.pbr += 1
                continue
            if name == 'table' and self.tables:
                self.flush()
                self.table(ch)
                continue
            a = ch if name == 'a' else (ch.find('a') if name == 'sup' else None)
            if a is not None and self.fn_href(a.get('href') or ''):
                self.fn(self.fn_href(a.get('href')), a.get_text())
                continue
            m = set(marks)
            if name in ('b', 'strong'): m.add('b')
            if name in ('i', 'em'): m.add('i')
            if self.ed_test(ch): m.add('ed')
            if name == 'x-gl': m.add('gl')       # link marker kept as inert text (see en_page)
            if name in BLOCK:
                self.flush()
                self.kind = 'h' if (re.fullmatch(r'h[1-6]', name) or (name == 'p' and any(c.startswith('title') for c in (ch.get('class') or [])))) else 'p'
                self.walk(ch, frozenset(m))
                self.flush()
            else:
                self.walk(ch, frozenset(m))


C1 = {c: bytes([c]).decode('cp1252', 'ignore') or chr(c) for c in range(0x80, 0xA0)}


def browser_char(c):
    """numeric references &#128;-&#159; mean the windows-1252 characters in every browser (HTML spec);
    the parser leaves them as C1 control characters, so map them the way a browser displays them"""
    o = ord(c)
    return C1[o] if 0x80 <= o < 0xA0 else c


def render(toks):
    seq = []
    for t in toks:
        if t[0] == 't':
            seq.extend(('c', browser_char(c), t[2]) for c in t[1])
        else:
            seq.append(t)
    n = len(seq)
    out, i = [], 0
    isch = lambda k: 0 <= k < n and seq[k][0] == 'c'
    while i < n:
        it = seq[i]
        if it[0] == 'c' and it[1] in WS:
            j = i
            while j < n and seq[j][0] == 'c' and seq[j][1] in WS: j += 1
            run = ''.join(seq[k][1] for k in range(i, j))
            before = seq[i - 1] if i > 0 else None
            after = seq[j] if j < n else None
            if before is None or after is None or before[0] == 'br' or after[0] == 'br':
                pass                                    # edge of line: drop
            elif ('\n' in run and before[0] == 'c' and after[0] == 'c'
                  and CJK.match(before[1]) and CJK.match(after[1])):
                pass                                    # CJK segment break: drop
            else:
                out.append(('c', ' ', it[2]))
            i = j
            continue
        out.append(it)
        i += 1
    # strip indentation (U+3000 / nbsp) at paragraph start/end and after each <br>
    cleaned, at_line_start = [], True
    for it in out:
        if at_line_start and it[0] == 'c' and it[1] in '　\xa0 ':
            continue
        at_line_start = (it[0] == 'br')
        cleaned.append(it)
    while cleaned and cleaned[-1][0] == 'c' and cleaned[-1][1] in '　\xa0 ':
        cleaned.pop()
    # emit html + plain text
    h, t, cur = [], [], frozenset()
    def op(ms): return ('<span class="ed">' if 'ed' in ms else '') + ('<b>' if 'b' in ms else '') + ('<i>' if 'i' in ms else '') + ('<sup class="gl">' if 'gl' in ms else '')
    def cl(ms): return ('</sup>' if 'gl' in ms else '') + ('</i>' if 'i' in ms else '') + ('</b>' if 'b' in ms else '') + ('</span>' if 'ed' in ms else '')
    for it in cleaned:
        if it[0] == 'c':
            if it[2] != cur:
                h.append(cl(cur)); h.append(op(it[2])); cur = it[2]
            h.append(html.escape(it[1], quote=False)); t.append(it[1])
        elif it[0] == 'fn':
            h.append(cl(cur)); cur = frozenset()
            lab = it[2].strip()
            h.append('<sup class="fn" data-fn="%s">%s</sup>' % (html.escape(it[1]), html.escape(lab)))
            t.append(lab)
        elif it[0] == 'img':                     # a picture of a formula on the page: no text
            h.append(cl(cur)); cur = frozenset()
            size = ''.join(' %s="%s"' % (a, v) for a, v in (('width', it[2]), ('height', it[3])) if v and str(v).isdigit())
            h.append('<img class="f" src="%s"%s alt="">' % (html.escape(it[1]), size))
        else:
            h.append(cl(cur)); cur = frozenset()
            h.append('<br>'); t.append('\n')
    h.append(cl(cur))
    return ''.join(h), ''.join(t)


def paragraphs(nodes, fn_href, ed_test=None, tables=False):
    f = Flow(fn_href, ed_test, tables)
    wrap = BeautifulSoup('<div></div>', 'lxml').div
    for nd in nodes:
        wrap.append(nd)
    f.walk(wrap)
    f.flush()
    res = []
    for p in f.paras:
        h, t = p['rendered'] if 'rendered' in p else render(p['toks'])
        if t.strip() or '<img' in h:
            res.append({'kind': p['kind'], 'html': h, 'text': t})
    return res


# ---------------------------------------------------------------- shared page readers
# Chinese marxists.org pages (gb2312, <br>-separated paragraphs, [n] endnotes after a grey <hr>)

ZH_META = re.compile(r'^(载于|原文是|俄文|来源|写于|发表于|选自|译自|根据|按照|中文)')


def zh_fn_factory(prefix='zh'):
    return lambda h: (lambda m: prefix + m.group(1) if m else None)(re.fullmatch(r'#_ftn(\d+)', h or ''))


def zh_ed(tag):
    return tag.name == 'font' and (tag.get('color') or '').lower() == '#003e00'


def split_lines(toks):
    """split a token list on <br> tokens"""
    out, cur = [], []
    for t in toks:
        if t[0] == 'br':
            out.append(cur); cur = []
        else:
            cur.append(t)
    out.append(cur)
    return out


def zh_body_paras(fragment, fn_href, ed_test=zh_ed, center_table_meta=False, tables=False):
    """paragraphs of a zh page body. kinds: h (title0-3 / h*), meta (author/date lines, publication info),
    sig (signature lines in the right-aligned block), note (p.intr: a footnote printed right after its
    paragraph; kept in place, never paired), p.
    center_table_meta: a centred <div> holding a <table> is a publication-info block (split into lines)"""
    soup = BeautifulSoup('<div>' + fragment + '</div>', 'lxml')
    f = Flow(fn_href, ed_test, tables)
    for ch in list(soup.div.children):
        if isinstance(ch, Tag):
            cls = ' '.join(ch.get('class') or [])
            right = (ch.get('align') or '').lower() == 'right'
            if center_table_meta and ch.name == 'div' and (ch.get('align') or '').lower() == 'center' and ch.find('table'):
                right = True
            if ch.name == 'p' and cls == 'intr':
                f.flush()
                g = Flow(fn_href, ed_test); g.walk(ch); g.flush()
                for p in g.paras:
                    h, t = render(p['toks'])
                    if t.strip():
                        f.paras.append({'kind': 'note', 'rendered': (h, t)})
                continue
            if ch.name == 'div' and right:
                f.flush()
                g = Flow(fn_href, ed_test); g.walk(ch); g.flush()
                toks = [t for p in g.paras for t in p['toks'] + [('br',)]]
                for line in split_lines(toks):
                    h, t = render(line)
                    if t.strip():
                        f.paras.append({'kind': 'meta' if ZH_META.match(t.strip()) else 'sig', 'rendered': (h, t)})
                continue
            if ch.name == 'p' and (cls in ('author', 'date') or right):
                f.flush()
                g = Flow(fn_href, ed_test); g.walk(ch); g.flush()
                for p in g.paras:
                    h, t = render(p['toks'])
                    if t.strip():
                        f.paras.append({'kind': 'sig' if right else 'meta', 'rendered': (h, t)})
                continue
        wrap = BeautifulSoup('<div></div>', 'lxml').div
        wrap.append(ch)
        f.walk(wrap)
    f.flush()
    out = []
    for p in f.paras:
        h, t = p['rendered'] if 'rendered' in p else render(p['toks'])
        if t.strip() or '<img' in h:
            out.append({'kind': p['kind'], 'html': h, 'text': t})
    return out


ZH_NOTE_LABEL = re.compile(r"(<a name='_ftn(\d+)'[^>]*>\s*(?:<sup>)?(\[\d+\])(?:</sup>)?\s*</a>)")   # <sup> optional


def zh_notes(fragment, prefix='zh'):
    """{id: {label, paras, text}} from the notes block of a zh page"""
    notes = {}
    parts = ZH_NOTE_LABEL.split(fragment)
    # parts: [head, full, num, label, body, full, num, label, body, ...]
    for i in range(1, len(parts), 4):
        n, label, body = parts[i + 1], parts[i + 2], parts[i + 3]
        ps = paragraphs([BeautifulSoup('<div>' + body + '</div>', 'lxml').div], lambda h: None)
        nid = prefix + n
        assert nid not in notes, nid
        notes[nid] = {'label': label, 'paras': [p['html'] for p in ps], 'text': '\n'.join(p['text'] for p in ps)}
    return notes


ZH_TOPNAV = "<hr color='#808080' size='1'>"
ZH_NOTES_HR = re.compile(r'<hr color="#C0C0C0"[^>]*>', re.I)
ZH_BOTTOM = "<hr size='1'>"


def zh_page(html_text, prefix='zh', fn_href=None):
    """whole zh page -> (paragraphs, notes)"""
    start = html_text.index(ZH_TOPNAV) + len(ZH_TOPNAV)
    end = html_text.rindex(ZH_BOTTOM) if ZH_BOTTOM in html_text else html_text.lower().rindex('</body>')   # some pages have no bottom nav
    m = ZH_NOTES_HR.search(html_text, start)
    body_end = m.start() if m and m.start() < end else end
    paras = zh_body_paras(html_text[start:body_end], fn_href or zh_fn_factory(prefix))
    notes = zh_notes(html_text[m.end():end], prefix) if m and m.start() < end else {}
    return paras, notes


# English MIA pages (p / h* paragraphs, p.information footnotes, p.title / p.footer navigation)
EN_NAV_P = {'title', 'footer', 'skip', 'next', 'toc', 'index', 'pagenote', 'updat', 'linkback'}


def en_ed(tag):
    return tag.name == 'span' and bool({'inote', 'context'} & set(tag.get('class') or []))


def en_page(root, fn_href, note_prefix, ed_test=en_ed, nav_p=EN_NAV_P, skip_headings=('Footnotes', 'Notes'), tables=False):
    """MIA English page -> (paras, notes, dropped)
    paras    [{kind, html, text}]  kinds: h, p, sig, meta (p.information before the first footnote)
    notes    {id: {label, paras, text}}: a note starts with span.info/.term/.note holding (or held by) an
             a[name], or (after a Footnotes/Notes heading) with a leading <sup><a name>; following paragraphs
             without a label continue it
    dropped  marker texts of <sup class=enote> links that are not footnotes (glossary links); their text is
             kept as an inert <sup class="gl"> marker, since it is part of the page text"""
    dropped = []
    for sup in root.find_all('sup'):
        a = sup.find('a')
        if a is not None and a.get('href') and not fn_href(a.get('href')) and 'enote' in (sup.get('class') or []):
            dropped.append(sup.get_text())
            sup.name = 'x-gl'; sup.attrs = {}
            a.unwrap()
    paras, notes, cur, in_notes = [], {}, None, False
    for ch in list(root.children):
        if not isinstance(ch, Tag):
            if isinstance(ch, NavigableString) and not isinstance(ch, Comment) and str(ch).strip():
                paras.extend(paragraphs([ch], fn_href, ed_test))
            continue
        cls = set(ch.get('class') or [])
        if ch.name == 'p' and cls & nav_p:
            continue
        if ch.name == 'hr' and 'end' in cls:
            # <hr class="end"> closes the footnote area: the p.information after it (transcriber credits) is page
            # metadata, not the last note's continuation
            cur, in_notes = None, False
            continue
        if re.fullmatch(r'h[1-6]', ch.name) and ch.get_text().strip() in skip_headings:
            in_notes = True
            continue
        if ch.name == 'p' and (in_notes or 'information' in cls or 'note' in cls):
            # footnote area. A note starts with its label: span.info / span.term / span.note holding (or held by)
            # an a[name], or a leading <sup><a name=..></sup>. Paragraphs without a label continue the current note;
            # p.information before the first note is page metadata (kind meta).
            lab_tag = ch.find('span', class_=('info', 'term', 'note'))
            anchor = None
            if lab_tag is not None:
                anchor = lab_tag.find('a', attrs={'name': True}) or lab_tag.find_parent('a', attrs={'name': True})
            if anchor is None and (in_notes or 'note' in cls):
                first = next((x for x in ch.children if not (isinstance(x, NavigableString) and not str(x).strip())), None)
                if isinstance(first, Tag) and first.name == 'sup' and first.find('a', attrs={'name': True}) is not None:
                    lab_tag, anchor = first, first.find('a', attrs={'name': True})
            if anchor is not None and lab_tag is not None:
                cur = note_prefix + anchor['name']
                lab = lab_tag.get_text().strip()
                if lab_tag.parent is anchor:
                    anchor.extract()
                else:
                    lab_tag.extract()
                assert cur not in notes, cur
                notes[cur] = {'label': lab, 'paras': [], 'text': ''}
                in_notes = True
            if cur is not None:
                for p in paragraphs([ch], lambda h: None, ed_test):
                    notes[cur]['paras'].append(p['html'])
                    notes[cur]['text'] += ('\n' if notes[cur]['text'] else '') + p['text']
                continue
            if 'information' in cls:
                for p in paragraphs([ch], fn_href, ed_test):
                    p['kind'] = 'meta'; paras.append(p)
                continue
        if in_notes and cur is not None and ch.name in ('table', 'blockquote', 'div', 'ul', 'ol', 'pre'):
            # a table or block inside the footnote area belongs to the current note (e.g. a table of figures)
            for p in paragraphs([ch], lambda h: None, ed_test, tables=True):
                notes[cur]['paras'].append(p['html'])
                notes[cur]['text'] += ('\n' if notes[cur]['text'] else '') + p['text']
            continue
        kind = 'sig' if (ch.name == 'p' and 'sig' in cls) else None
        for p in paragraphs([ch], fn_href, ed_test, tables):
            if kind: p['kind'] = kind
            paras.append(p)
    return paras, notes, dropped
