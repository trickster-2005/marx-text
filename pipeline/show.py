"""Print whole paragraphs for manual checking:
    python pipeline/show.py <slug> <section> zh 3-5 en 4,7"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import BUILD
import json, re, html

d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
k = sys.argv[2]
args = sys.argv[3:]


def idx(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-')
        out += list(range(int(a), int(b or a) + 1))
    return out


for lang, spec in zip(args[::2], args[1::2]):
    for i in idx(spec):
        p = d[lang][k][i]
        t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', p['html']))).strip()
        print(f'{lang.upper()}{i} [{p["kind"]}] {t}\n')
