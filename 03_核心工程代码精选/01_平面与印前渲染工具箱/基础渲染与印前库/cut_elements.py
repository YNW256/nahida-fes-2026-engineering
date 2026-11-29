"""Cut single elements out of a dump made by af_elements.py (no Affinity involved).

  python3 cut_elements.py candidates <name> <out_dir>     one SVG per plausible group, for looking through
  from cut_elements import Dump; Dump(name).svg(paths)     an editable SVG of everything under the given tree paths
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shapes_to_svg as S

def _tp(M, x, y): return M[0] * x + M[1] * y + M[2], M[3] * x + M[4] * y + M[5]
def _paint(info, it, defs, ox, oy):
    """-> (svg paint or None, opacity). Linear gradients are written out as such: the fill's own transform puts the unit axis into
    the shape's space, the shape's matrix puts that on the page"""
    if not info: return None, 1
    if info.get('t') == 'Solid' and info.get('c'):
        r, g, b, a = info['c']; return '#%02x%02x%02x' % (r, g, b), (255 if a is None else a) / 255
    if info.get('t') == 'Gradient' and info.get('stops'):
        stops = [st for st in info['stops'] if st[1]]
        if not stops: return None, 1
        if info.get('gt') == '0' and info.get('ft') and it.get('m') and len(stops) >= 2:
            p0, p1 = _tp(info['ft'], 0, 0), _tp(info['ft'], 1, 0)
            if not info.get('anch'): p0, p1 = _tp(it['m'], *p0), _tp(it['m'], *p1)
            gid = 'grad%d' % (len(defs) + 1)
            defs.append('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>' % (
                gid, S.fnum(p0[0] - ox), S.fnum(p0[1] - oy), S.fnum(p1[0] - ox), S.fnum(p1[1] - oy),
                ''.join('<stop offset="%s" stop-color="#%02x%02x%02x"%s/>' % (S.fnum(pos), c[0], c[1], c[2], '' if (c[3] is None or c[3] >= 255) else ' stop-opacity="%s"' % S.fnum(c[3] / 255)) for pos, c in stops)))
            return 'url(#%s)' % gid, 1
        r, g, b, a = stops[len(stops) // 2][1]; return '#%02x%02x%02x' % (r, g, b), (255 if a is None else a) / 255      # other gradient kinds: the middle colour
    return None, 1

def build(groups, title=None):
    """groups = [(items, clip box or None), ...] -> (svg, stats). The size comes from the first group; plain paths with fill, stroke, opacity"""
    base = [it for it in groups[0][0] if it.get('curves')]
    if not base: return None, {'paths': 0}
    xs, ys, pad = [], [], 0
    for it in base:
        for c in it['curves']: xs += c['p'][0::2]; ys += c['p'][1::2]
        if it.get('stroke') and (it['stroke'].get('c') or it['stroke'].get('stops')): pad = max(pad, it.get('sw', 0) / (1 if it.get('sa') == 'Outside' else 2))
    x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad; defs, out, n, grads = [], [], 0, 0
    for gi, (items, cbox) in enumerate(groups):
        body = []
        for it in items:
            if not it.get('curves'): continue
            d = S.path_d(it['curves'], x0, y0); at = ['d="%s"' % d]; k0 = len(defs)
            fc, fo = _paint(it.get('fill'), it, defs, x0, y0); at.append('fill="%s"' % (fc or 'none'))
            if fc and fo < .999: at.append('fill-opacity="%s"' % S.fnum(fo))
            if it.get('wind') == 'OddEven': at.append('fill-rule="evenodd"')
            sc, so = _paint(it.get('stroke'), it, defs, x0, y0) if it.get('sw', 0) > 0 else (None, 1)
            if sc:
                sw, sa = it['sw'], it.get('sa', 'Centre')
                if sa == 'Inside':
                    defs.append('<clipPath id="in%d"><path d="%s"%s/></clipPath>' % (n, d, ' clip-rule="evenodd"' if it.get('wind') == 'OddEven' else '')); at += ['stroke="%s"' % sc, 'stroke-width="%s"' % S.fnum(sw * 2), 'clip-path="url(#in%d)"' % n]
                elif sa == 'Outside': at += ['stroke="%s"' % sc, 'stroke-width="%s"' % S.fnum(sw * 2), 'paint-order="stroke"']
                else: at += ['stroke="%s"' % sc, 'stroke-width="%s"' % S.fnum(sw)]
                if so < .999: at.append('stroke-opacity="%s"' % S.fnum(so))
                at += ['stroke-linejoin="%s"' % {'Round': 'round', 'Bevel': 'bevel'}.get(it.get('join'), 'miter'), 'stroke-linecap="%s"' % {'Round': 'round', 'Square': 'square'}.get(it.get('cap'), 'butt')]
            if it.get('op', 1) < .999: at.append('opacity="%s"' % S.fnum(it['op']))
            if it.get('bm', 'Normal') != 'Normal': at.append('style="mix-blend-mode:%s"' % S.BLEND.get(it['bm'], 'normal'))
            grads += sum(1 for dd in defs[k0:] if dd.startswith('<linearGradient')); body.append('    <path %s/>' % ' '.join(at)); n += 1
        if not body: continue
        if cbox:
            if isinstance(cbox, dict): defs.append('<clipPath id="cut%d"><path d="%s"/></clipPath>' % (gi, S.path_d(cbox['curves'], x0, y0)))
            else: defs.append('<clipPath id="cut%d"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>' % (gi, S.fnum(cbox[0] - x0), S.fnum(cbox[1] - y0), S.fnum(cbox[2]), S.fnum(cbox[3])))
            out.append('  <g clip-path="url(#cut%d)">\n%s\n  </g>' % (gi, '\n'.join(body)))
        else: out.append('  <g>\n%s\n  </g>' % '\n'.join(body))
    w, h = x1 - x0, y1 - y0
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg"%s viewBox="0 0 %s %s" width="%s" height="%s">\n%s%s\n</svg>\n'
           % (' data-title="%s"' % S.esc(title) if title else '', S.fnum(w), S.fnum(h), S.fnum(w), S.fnum(h), ('  <defs>%s</defs>\n' % ''.join(defs)) if defs else '', '\n'.join(out)))
    return svg, {'paths': n, 'size': (round(w, 1), round(h, 1)), 'gradients': grads}

class Dump:
    def __init__(self, name, spread=0):
        j = json.load(open(os.path.join(ROOT, '素材_矢量', '元素_' + name, '_dump.json'), encoding='utf-8')); self.name = name
        self.sp = j['spreads'][str(spread)]; self.leaves = [it for it in j['leaves'].get(str(spread), []) if it.get('curves')]; self.tree = self.sp['tree']; self.texts = j['texts']['list']
        self.info = {t[0]: t for t in self.tree}
    def under(self, paths, skip=()):
        if isinstance(paths, str): paths = [paths]
        ok = lambda p, q: p == q or p.startswith(q + '/')
        return [it for it in self.leaves if any(ok(it['path'], q) for q in paths) and not any(ok(it['path'], q) for q in skip)]
    def svg(self, paths, skip=(), title=None, clip=None):
        """clip = dict(paths=[...], box='tree path' or shape='leaf path'): those parts are cut off by that node's box or outline"""
        groups = [(self.under(paths, skip), None)]
        if clip: groups.append((self.under(clip['paths']), self.under(clip['shape'])[0] if clip.get('shape') else self.info[clip['box']][4]))
        return build(groups, title)
    def candidates(self, lo=1, hi=900, max_share=.4):
        page = self.sp['box'] or [0, 0, 1, 1]; area = page[2] * page[3]; n = {}
        for it in self.leaves:
            parts = it['path'].split('/')
            for k in range(1, len(parts) + 1): n['/'.join(parts[:k])] = n.get('/'.join(parts[:k]), 0) + 1
        out, seen = [], set()
        for path, tag, nm, vis, bx, nk in self.tree:
            c = n.get(path, 0)
            if not vis or not bx or c < lo or c > hi: continue
            if bx[2] * bx[3] > max_share * area and c < 3: continue                       # a plain ground
            if c == 1:                                                                   # a single shape: only if it is an ornament, not a bar, a rule or one letter
                segs = sum((len(cv['p']) - 2) // 6 for it in self.under(path) for cv in it['curves'])
                if segs < 14 or min(bx[2], bx[3]) < .012 * page[2]: continue
            par = path.rsplit('/', 1)[0] if '/' in path else None
            if par and n.get(par, 0) == c and par in {o[0] for o in out}: continue      # same content as its parent
            sig = (c, round(bx[2]), round(bx[3]), tag)
            if sig in seen: continue                                                     # a repeat (lattice tiles, rows of crosses)
            seen.add(sig); out.append((path, tag, nm, bx, c))
        return out

if __name__ == '__main__' and len(sys.argv) > 3 and sys.argv[1] == 'candidates':
    d = Dump(sys.argv[2]); out = sys.argv[3]; os.makedirs(out, exist_ok=True); k = 0
    for path, tag, nm, bx, c in d.candidates():
        svg, st = d.svg(path)
        if not svg: continue
        k += 1; open(os.path.join(out, '%03d  %s  %s  %d.svg' % (k, path.replace('/', '-'), (nm or tag)[:14].replace('/', '_'), c)), 'w', encoding='utf-8').write(svg)
    print(sys.argv[2], k, 'candidates')
