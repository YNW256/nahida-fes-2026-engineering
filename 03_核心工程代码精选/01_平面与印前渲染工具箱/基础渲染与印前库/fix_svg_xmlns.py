"""Repair SVG files that are not valid XML because they use affinity: / serif: attributes without declaring the namespace
(the user's 妲猫猫 drawings carry Affinity's ids; files written before kit.svg_doc declared them, 2026-10-09, are affected).
Only the root <svg ...> tag is touched; the drawing is not changed.

    python3 fix_svg_xmlns.py <file or folder> [...]        repair
    python3 fix_svg_xmlns.py --check <file or folder> ...   only list what is broken
"""
import os, re, sys, xml.etree.ElementTree as ET
NS = (('affinity', 'https://www.affinity.studio/'), ('serif', 'http://www.serif.com/'))

def broken(p):
    try: ET.parse(p); return None
    except ET.ParseError as e: return str(e)

def repair(p):
    s = open(p, encoding='utf-8').read(); m = re.search(r'<svg\b[^>]*>', s)
    if not m: return False
    tag = m.group(0); add = ''.join(' xmlns:%s="%s"' % (k, u) for k, u in NS if k + ':' in s and 'xmlns:' + k not in tag)
    if not add: return False
    open(p, 'w', encoding='utf-8').write(s[:m.start()] + tag[:4] + add + tag[4:] + s[m.end():]); return broken(p) is None

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--check']; check = '--check' in sys.argv; files = []
    for a in args:
        if os.path.isdir(a): files += [os.path.join(r, x) for r, d, f in os.walk(a) for x in f if x.lower().endswith('.svg')]
        else: files.append(a)
    bad = [p for p in files if broken(p)]
    for p in bad: print(('坏  ' if check else ('已修 ' if repair(p) else '没修好 ')) + p)
    print('%d 个 SVG，%d 个有问题' % (len(files), len(bad)))
