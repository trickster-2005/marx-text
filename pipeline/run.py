"""Build one work end to end:
    python pipeline/run.py <slug>            # build from raw snapshots
    python pipeline/run.py <slug> --fetch    # download missing raw files first
Steps: fetch? -> adapter build (extract) -> align -> adapter verify -> tradify -> bundle.
Stops at the first failing step."""
import sys, os, json, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
if len(sys.argv) < 2:
    sys.exit(__doc__)
slug = sys.argv[1]
cfg = json.load(open(ROOT / 'works' / slug / 'work.json', encoding='utf-8'))
ad = cfg['adapter']
steps = ([['fetch.py']] if '--fetch' in sys.argv else []) + [
    ['adapters/%s_build.py' % ad], ['align.py'],
    ['adapters/%s_verify.py' % ad] if (ROOT / 'pipeline' / 'adapters' / ('%s_verify.py' % ad)).exists() else ['verify.py'],
    ['tradify.py'], ['bundle.py']]
for st in steps:
    print('\n>>>', st[0])
    r = subprocess.run([sys.executable, str(ROOT / 'pipeline' / st[0]), slug], cwd=ROOT,
                       env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
    if r.returncode:
        sys.exit('step failed: %s' % st[0])
print('\nDone. Review pairs with:  python pipeline/review.py %s [section-key ...]' % slug)
