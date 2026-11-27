"""Write manual anchors for one section from a compact mapping (each item zh:en, ranges allowed):
    python pipeline/set_anchors.py <slug> <section> "0:0 1:1 18-29:18 36,37:25 5:" "note text"
An empty side (e.g. "5:" or ":7") marks a zh-only / en-only paragraph. Existing anchors of the section
are replaced. Use only after reading both texts (see CLAUDE.md, rule 4)."""
import sys, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
slug, sec, spec = sys.argv[1], sys.argv[2], sys.argv[3]
note = sys.argv[4] if len(sys.argv) > 4 else None


def nums(s):
    out = []
    for part in filter(None, s.split(',')):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


pairs = []
for item in spec.split():
    z, _, e = item.partition(':')
    pairs.append([nums(z), nums(e)])
assert all(p[0] for p in pairs), 'en-only items cannot be anchors; leave them between anchors'
p = ROOT / 'works' / slug / 'work.json'
c = json.load(open(p, encoding='utf-8'))
c.setdefault('anchors', {})[sec] = pairs
if note:
    c.setdefault('anchor_notes', {})[sec] = note
json.dump(c, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(sec, len(pairs), 'anchors')
