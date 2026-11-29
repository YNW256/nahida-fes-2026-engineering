"""Turn raw shape dumps (one 'ELEM {json}' line per element, read from Affinity through its scripting
interface) into plain SVG files that contain only vector paths with their fill and stroke.

usage: shapes_to_svg.py <dump.txt> <out_dir>
"""
import json, os, sys

BLEND = {'Screen': 'screen', 'HardLight': 'hard-light', 'Multiply': 'multiply', 'Overlay': 'overlay', 'SoftLight': 'soft-light',
         'Add': 'plus-lighter', 'ColourDodge': 'color-dodge', 'Lighten': 'lighten', 'Darken': 'darken'}

def fnum(v):
    s = '%.3f' % v
    return s.rstrip('0').rstrip('.') if '.' in s else s

def path_d(curves, ox, oy):
    out = []
    for c in curves:
        p = c['p']
        out.append('M%s,%s' % (fnum(p[0] - ox), fnum(p[1] - oy)))
        for i in range(2, len(p), 6):
            out.append('C' + ' '.join('%s,%s' % (fnum(p[i + k] - ox), fnum(p[i + k + 1] - oy)) for k in (0, 2, 4)))
        if c['z']:
            out.append('Z')
    return ''.join(out)

def paint(info):
    """-> (css colour or None, opacity, note)"""
    if not info:
        return None, 1, None
    if info.get('t') == 'Solid' and info.get('c'):
        r, g, b, a = info['c']
        a = 255 if a is None else a
        return '#%02x%02x%02x' % (r, g, b), a / 255, None
    if info.get('t') == 'Gradient' and info.get('stops'):
        stops = [s for s in info['stops'] if s[1]]
        if stops:
            r, g, b, a = stops[len(stops) // 2][1]
            a = 255 if a is None else a
            return '#%02x%02x%02x' % (r, g, b), a / 255, 'gradient:' + json.dumps(info['stops'])
    return None, 1, info.get('t')

def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;')

def build(elem, origin=None, fragment=False, uid=''):
    items = [it for it in elem['items'] if it.get('curves')]
    shown = [it for it in items if it.get('vis', 1)]
    if not shown:
        return None, {'paths': 0}
    xs, ys, pad = [], [], 0
    for it in shown:
        for c in it['curves']:
            xs += c['p'][0::2]; ys += c['p'][1::2]
        if it.get('stroke'):
            pad = max(pad, it.get('sw', 0))
    x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    if origin is not None: x0, y0 = origin
    w, h = x1 - x0, y1 - y0
    body, defs, stats = [], [], {'paths': 0, 'strokes': 0, 'gradients': 0, 'hidden': len(items) - len(shown),
                                 'text': sum(1 for it in elem['items'] if it.get('skip') == 'text'),
                                 'raster': sum(1 for it in elem['items'] if it.get('skip') == 'raster')}
    for k, it in enumerate(shown):
        d = path_d(it['curves'], x0, y0)
        attrs = ['d="%s"' % d]
        fc, fo, fnote = paint(it.get('fill'))
        attrs.append('fill="%s"' % (fc or 'none'))
        if fc and fo < 0.999: attrs.append('fill-opacity="%s"' % fnum(fo))
        if it.get('wind') == 'OddEven': attrs.append('fill-rule="evenodd"')
        if fnote and fnote.startswith('gradient'):
            stats['gradients'] += 1; attrs.append("data-fill='%s'" % fnote)
        sc, so, _ = paint(it.get('stroke'))
        if sc and it.get('sw', 0) > 0:
            stats['strokes'] += 1
            sw, sa = it['sw'], it.get('sa', 'Centre')
            if sa == 'Inside':
                defs.append('<clipPath id="c%s%d"><path d="%s"%s/></clipPath>' % (uid, k, d, ' clip-rule="evenodd"' if it.get('wind') == 'OddEven' else ''))
                attrs += ['stroke="%s"' % sc, 'stroke-width="%s"' % fnum(sw * 2), 'clip-path="url(#c%s%d)"' % (uid, k)]
            elif sa == 'Outside':
                attrs += ['stroke="%s"' % sc, 'stroke-width="%s"' % fnum(sw * 2), 'paint-order="stroke"']
            else:
                attrs += ['stroke="%s"' % sc, 'stroke-width="%s"' % fnum(sw)]
            if so < 0.999: attrs.append('stroke-opacity="%s"' % fnum(so))
            attrs += ['stroke-linejoin="%s"' % {'Round': 'round', 'Bevel': 'bevel'}.get(it.get('join'), 'miter'),
                      'stroke-linecap="%s"' % {'Round': 'round', 'Square': 'square'}.get(it.get('cap'), 'butt'),
                      'data-stroke-align="%s"' % sa]
        if it.get('op', 1) < 0.999: attrs.append('opacity="%s"' % fnum(it['op']))
        if it.get('bm', 'Normal') != 'Normal':
            attrs.append('style="mix-blend-mode:%s"' % BLEND.get(it['bm'], 'normal')); attrs.append('data-blend="%s"' % it['bm'])
        body.append('  <path %s/>' % ' '.join(attrs)); stats['paths'] += 1
    if fragment:
        return ('    <defs>' + ''.join(defs) + '</defs>\n' if defs else '') + '\n'.join('  ' + b for b in body), stats
    svg = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s" data-source-origin="%s,%s">' % (fnum(w), fnum(h), fnum(w), fnum(h), fnum(x0), fnum(y0))]
    if defs: svg.append('  <defs>' + ''.join(defs) + '</defs>')
    g_open = '  <g%s>' % (' opacity="%s"' % fnum(elem['op']) if elem.get('op', 1) < 0.999 else '')
    svg += [g_open] + body + ['  </g>', '</svg>']
    stats['size'] = (round(w, 1), round(h, 1))
    return '\n'.join(svg) + '\n', stats

def main(dump, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    report = []
    for line in open(dump, encoding='utf-8'):
        if not line.startswith('ELEM '): continue
        elem = json.loads(line[5:])
        svg, stats = build(elem)
        if svg is None:
            report.append((elem['name'], 'no visible vector shapes', stats)); continue
        open(os.path.join(out_dir, elem['name'] + '.svg'), 'w', encoding='utf-8').write(svg)
        report.append((elem['name'], 'ok', stats))
    return report

if __name__ == '__main__':
    for name, status, stats in main(sys.argv[1], sys.argv[2]):
        print('%-26s %-8s %s' % (name, status, json.dumps(stats, ensure_ascii=False)))
