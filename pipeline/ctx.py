"""Shared paths/config. Every pipeline script is run as:  python pipeline/<script>.py <work-slug>"""
import json, sys, pathlib
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding='utf-8')   # Windows consoles default to cp950/cp936
    except Exception: pass
ROOT = pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv) < 2:
    sys.exit('usage: python pipeline/<script>.py <work-slug>')
SLUG = sys.argv[1]
CFG = json.load(open(ROOT / 'works' / SLUG / 'work.json', encoding='utf-8'))
RAW = ROOT / 'raw' / SLUG
BUILD = ROOT / 'build' / SLUG
SITE = ROOT / 'site' / SLUG
BUILD.mkdir(parents=True, exist_ok=True)
SITE.mkdir(parents=True, exist_ok=True)
