"""把靠两种颜色叠出来的九个图形改成一种颜色（主绿）。

    python3 unify_two_tone_20261009.py <03平面素材 的路径> <输出目录>

只读原文件，结果写到输出目录（同样的相对路径）。做法按文件分：
- 浅色只是垫在下面的底（技能图标的圆、相框装饰线的两块、仿 macOS 按钮的圆片）：去掉填色，或者换成很淡的主绿。
- 浅色是从深色上"挖掉"的（邮票的齿孔和中间那块）：并进同一条路径，用奇偶填充变成真的洞，再用邮票外形裁一下。
- 浅色是主体、深色只是垫在洞里的淡淡明暗（花藤、四叶花）：主体换成主绿，明暗层去掉；主体本身的洞原样保留。
- 技能图标中间压在绿色上的四个浅色小圆环：改成从绿色上挖掉。
"""
import os, re, sys
import xml.dom.minidom

G = '#84b403'
PATH = re.compile(r'<path\b[^>]*?/>')
attr = lambda el, k: (re.search(r'\b%s="([^"]*)"' % k, el) or [None, None])[1]


def bbox_area(d):
    n = [float(x) for x in re.findall(r'-?\d+\.?\d*(?:e-?\d+)?', d)]
    xs, ys = n[0::2], n[1::2]
    return (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs and ys else 0


def set_attr(el, k, v):
    return re.sub(r'\b%s="[^"]*"' % k, '%s="%s"' % (k, v), el) if attr(el, k) is not None else el.replace('<path', '<path %s="%s"' % (k, v), 1)


def light_body(s, light=('#f3fece', '#f4fece'), dark='#424b32'):
    """花藤、四叶花：浅色是主体，本身已经带着洞；深色只是垫在洞里的一层淡淡的明暗，去掉就行。"""
    s = PATH.sub(lambda m: '' if attr(m.group(0), 'fill') == dark else m.group(0), s)
    for c in light:
        s = s.replace(c, G)
    return re.sub(r'\n\s*\n', '\n', s)


def stamp(s, with_inside):
    """邮票：齿孔和中间那块变成洞。"""
    els = list(PATH.finditer(s))
    body = next(m for m in els if attr(m.group(0), 'fill') == G)
    holes = [m for m in els if attr(m.group(0), 'fill') == '#f7fce8']
    d0 = attr(body.group(0), 'd')
    d = d0 + ' ' + ' '.join(attr(h.group(0), 'd') for h in holes)
    new = '<path d="%s" fill="%s" fill-rule="evenodd" clip-path="url(#body)"/>' % (d, G)
    s = s[:body.start()] + new + s[body.end():]
    for h in holes:
        s = s.replace(h.group(0), '')
    clip = '<clipPath id="body"><path d="%s"/></clipPath>' % d0
    s = s.replace('<defs>', '<defs>' + clip, 1) if '<defs>' in s else re.sub(r'(<svg\b[^>]*>)', r'\1\n<defs>' + clip + '</defs>', s, 1)
    if with_inside:      # 中间的四叶印原来是由浅到深的渐变：改成同一种绿、由淡到实
        s = s.replace('<stop offset="0" stop-color="#b5d268"/>', '<stop offset="0" stop-color="%s" stop-opacity="0.55"/>' % G)
    return re.sub(r'\n\s*\n', '\n', s)


def skill(s):
    """技能图标：圆底去掉填色；中间四个浅色小圆环是压在绿色上的，改成从绿色上挖掉（裁剪路径里的圆环）。"""
    rings = re.findall(r'<circle\b[^>]*stroke="#fcfdf5"[^>]*/>', s)
    d = 'M0,0H16V16H0Z'
    for c in rings:
        cx, cy, r, w = (float(attr(c, k)) for k in ('cx', 'cy', 'r', 'stroke-width'))
        for rr in (r + w / 2, r - w / 2):
            d += ' M%.4f,%.4f a%.4f,%.4f 0 1,0 %.4f,0 a%.4f,%.4f 0 1,0 %.4f,0Z' % (cx - rr, cy, rr, rr, 2 * rr, rr, rr, -2 * rr)
        s = s.replace(c, '')
    s = s.replace('fill="#fcfdf5"', 'fill="none"')
    s = s.replace('<g id="技能图标">', '<defs><clipPath id="knot"><path clip-rule="evenodd" d="%s"/></clipPath></defs><g id="技能图标" clip-path="url(#knot)">' % d, 1)
    return s


def macos(s):
    s = s.replace('fill:white;', 'fill:%s;fill-opacity:0.16;' % G)
    s = s.replace('fill:rgb(208,231,168);fill-opacity:0.5;', 'fill:%s;fill-opacity:0.16;' % G)
    return s.replace('rgb(118,185,0)', G)


def frame(s):
    return s.replace('fill="#f3fece"', 'fill="none"').replace('#539108', G)


JOBS = {
    '图标图形/仿macOS按钮（矢量）.svg': macos,
    '图标图形/技能图标（矢量）.svg': skill,
    '花藤装饰/四叶花（描边叠层）.svg': light_body,
    '花藤装饰/花藤（单花带茎）.svg': light_body,
    '花藤装饰/花藤（右侧）.svg': light_body,
    '花藤装饰/花藤（左侧）.svg': light_body,
    '边框/相框装饰线.svg': frame,
    '邮票邮戳/邮票齿孔外形.svg': lambda s: stamp(s, False),
    '邮票邮戳/邮票（不带字）.svg': lambda s: stamp(s, True),
}

if __name__ == '__main__':
    root, out = sys.argv[1], sys.argv[2]
    for rel, fn in JOBS.items():
        s = fn(open(os.path.join(root, rel), encoding='utf-8').read())
        s = s.replace('style="mix-blend-mode:hard-light"', '').replace('style="mix-blend-mode:screen"', '')
        xml.dom.minidom.parseString(s.encode('utf-8'))
        cols = {c.lower() for c in re.findall(r'#[0-9a-fA-F]{6}\b', s)} | set(re.findall(r'rgb\([^)]*\)|\b(?:white|black)\b', s))
        dst = os.path.join(out, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='utf-8').write(s)
        print(rel, sorted(cols))
