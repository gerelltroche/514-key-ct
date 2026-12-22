#!/usr/bin/env python3
"""Write the file list inside app/v2/sw.js, so the app works without internet and every deploy is noticed.

    python3 tools/v2/offline.py          run it last, after everything under app/ is final
    python3 tools/v2/offline.py --check  exit 1 if the list is out of date (app/v2/ui/test/offline.test.mjs checks the same)

Each entry is  path: [group, first 12 hex digits of sha256, bytes].  Groups are explained at the top of sw.js.
"""
import hashlib, json, pathlib, re, sys
V2 = pathlib.Path(__file__).resolve().parents[2] / 'app' / 'v2'
SW = V2 / 'sw.js'
SKIP = re.compile(r'(^|/)(test|\.\w[^/]*)/|^(sw\.js|dev\.html|ui/stub\.js)$|package\.json$|\.(txt|md|py|map)$|LICENSE$|(^|/)\.[^./]')

def group(p):
    """Which set a file belongs to, or None to leave it to the network. The first match wins; new folders under assets/ join the 3D set."""
    if SKIP.search(p): return None
    if p.startswith('../photos/'): return 'p'
    if p.startswith('assets/lm/') and p.endswith('.webp'): return 'l' if p.endswith('_s.webp') else 'h'
    if p.startswith('assets/dogs/'): return 'd'
    if p.startswith('assets/items/'): return 'f'
    # The panels import these two from the engine folder.
    if p in ('engine/layout.js', 'engine/dogs-coats.js'): return 's'
    if p.startswith(('assets/', 'engine/', 'vendor/', 'catalog/')): return 'e'
    return 's'

def files():
    out = {}
    found = [(f, f.relative_to(V2).as_posix()) for f in V2.rglob('*') if f.is_file()]
    found += [(V2.parent / n, '../' + n) for n in ('data.js', 'data2.js')]
    found += [(f, '../photos/' + f.name) for f in (V2.parent / 'photos').iterdir() if f.is_file()]
    for f, p in sorted(found, key=lambda x: x[1]):
        g = group(p)
        if g:
            b = f.read_bytes()
            out[p] = [g, hashlib.sha256(b).hexdigest()[:12], len(b)]
    return out

def main():
    s = SW.read_text()
    F = files()
    body = '{\n' + ',\n'.join(json.dumps(k) + ':' + json.dumps(v, separators=(',', ':')) for k, v in F.items()) + '\n}'
    new, n = re.subn(r'(/\* files:[^*]*\*/)\{.*?\}(/\* end \*/)', lambda m: m[1] + body + m[2], s, flags=re.S)
    assert n == 1, 'the markers in sw.js are gone'
    if '--check' in sys.argv:
        print('offline list is current' if new == s else 'offline list is OUT OF DATE: run python3 tools/v2/offline.py')
        sys.exit(new != s)
    SW.write_text(new)
    t = {}
    for g, _, b in F.values():
        t.setdefault(g, [0, 0]); t[g][0] += 1; t[g][1] += b
    print('  '.join(f'{g}: {n} files {b / 1e6:.1f} MB' for g, (n, b) in sorted(t.items())))

if __name__ == '__main__':
    main()
