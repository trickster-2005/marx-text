"""Download the raw source pages of a work into raw/<slug>/ and record SHA256SUMS.
Raw files are snapshots: existing files are NOT re-downloaded unless --refresh is given,
so a rebuild always uses exactly the text that was verified.
work.json "assets" ({"zh_img/003-2.jpg": url}) lists images the pages show (formulas); they are part of the
snapshot too (kept in subfolders of raw/<slug>/ and hashed with the pages).
    python pipeline/fetch.py <slug> [--refresh]"""
import sys, hashlib, time, urllib.request, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ctx import CFG, RAW

RAW.mkdir(parents=True, exist_ok=True)
refresh = '--refresh' in sys.argv
jobs = [(fname, url) for src in CFG['sources'].values() for fname, url in src['files'].items()]
jobs += list(CFG.get('assets', {}).items())
for fname, url in jobs:
    dest = RAW / fname
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not refresh:
        print('keep    ', fname); continue
    req = urllib.request.Request(url, headers={'User-Agent': 'marx-parallel/1.0 (personal study site)'})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    print('fetched ', fname, len(data), 'bytes')
    time.sleep(1)  # be polite to marxists.org
files = sorted(RAW.glob('*.htm*')) + sorted(p for p in RAW.rglob('*') if p.is_file() and p.parent != RAW)
with open(RAW / 'SHA256SUMS', 'w', encoding='utf-8', newline='\n') as f:
    for p in files:
        f.write('%s  %s\n' % (hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(RAW).as_posix()))
print('SHA256SUMS written')
