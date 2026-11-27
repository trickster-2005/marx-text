"""Compact head/tail listing of paragraph ranges: python pipeline/ht.py <slug> <section> zh 3-9 en 4-12"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import BUILD
import json, re
d = json.load(open(BUILD / 'sections.json', encoding='utf-8'))
t = lambda p: re.sub(r'\s+', ' ', re.sub(r'<sup class="fn"[^>]*>.*?</sup>|<[^>]+>', '', p['html'])).strip()
k, args = sys.argv[2], sys.argv[3:]
for lang, spec in zip(args[::2], args[1::2]):
    a, _, b = spec.partition('-')
    n = 24 if lang == 'zh' else 50
    for i in range(int(a), int(b or a) + 1):
        s = t(d[lang][k][i])
        print('%s%d %s %4d | %s …… %s' % (lang.upper(), i, d[lang][k][i]['kind'][:3], len(s), s[:n], s[-n:]))
