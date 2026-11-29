"""Helpers for the flat postcards (branch session 线F). Everything is drawn in millimetres on a card lying on its side:
148 x 100 mm (a standard size of YZ/T 0190-2023; the first draft was A6, 148 x 105, kept in 归档_A6版_20261009/), origin at the
top-left corner of the trimmed card, 3 mm bleed all round.

Only flat material is used: the user's 妲猫猫 vectors, their wordmark, signature and easter-egg barcode, the birthday
lettering, and shapes drawn here (lattice, four-leaf seal, bands and their edges). No illustration.
Shared code (工具/kit.py, 信封信纸/素材/图形.json, 标题字_纳西妲生日快乐/) is only read.
"""
import json, math, os, re, subprocess, sys
ME = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ME); sys.path.insert(0, os.path.join(ROOT, '工具'))
import kit as K
from kit import f

W, H, BLEED, SAFE = 148.0, 100.0, 3.0, 5.0
G, PALE, CREAM, DEEP, INK, WHITE = '#84b403', '#e2ecc6', '#f7fce8', '#539108', '#4a6301', '#ffffff'
LAT = {G: '#7bae02', PALE: '#d8e4b8', CREAM: '#f0f7de', DEEP: '#4c8607', WHITE: '#f5f9ea'}     # the lattice, one step from its ground
RING = '#cfe58f'                                    # the thick outline of a cat that stands on green
TONE = '#93bf22'                                    # cream at about 12 % over the green: very large lettering that lies behind something
LINE, GAP = .6, .8                                  # the "gap + hairline" that edges a colour band
# the soft palette of the 妲猫猫 set (sticker sheet, envelope 四)
PAPER, SAGE, SAGE2, MID, PANEL, SINK, ROSE, DOT = '#fbf8ef', '#8fa772', '#a3bb88', '#c3d1a6', '#eef3e2', '#6c8453', '#eeb9b6', '#e1e9d2'

SYM = json.load(open(os.path.join(ROOT, '信封信纸', '素材', '图形.json'), encoding='utf-8'))
_T = open(os.path.join(ROOT, '标题字_纳西妲生日快乐', '纳西妲生日快乐.svg'), encoding='utf-8').read()
_T = _T[_T.index('>') + 1:_T.rindex('</svg>')]      # the lettering 纳西妲生日快乐: 1774 x 887, what is drawn spans x 157..1616, y 171..731, all #000000

# ---------------------------------------------------------------- text
def T(s, x, y, size, fill=G, anchor='start', wght=500, ls=0, extra=''):
    t = K.text(s, x, y, anchor, size=size, wght=wght, ls=ls, fill=fill); return t if not extra else t.replace('<text ', '<text %s ' % extra, 1)

_WC = os.path.join(ME, '输出', '_字宽.json'); _W = json.load(open(_WC)) if os.path.exists(_WC) else {}
def tw(s, size, wght=500, ls=0):
    """width in mm of a string set with T(): measured once in headless Chrome and remembered"""
    key = '%s|%d|%s' % (s, wght, f(ls))
    if key not in _W:
        page = os.path.join(ME, '输出', '_measure_%d.html' % os.getpid())
        open(page, 'w', encoding='utf-8').write('<!doctype html><meta charset="utf-8"><body><pre id="o"></pre><script>document.fonts.load("%d 100px \'Alimama FangYuanTi VF\'").then(()=>{const s=document.createElement("span");'
            's.textContent=%s;s.style.cssText="font-family:\'Alimama FangYuanTi VF\';font-size:100px;font-variation-settings:\'wght\' %d,\'BEVL\' 100;letter-spacing:%spx;white-space:pre;position:absolute";'
            'document.body.appendChild(s);document.getElementById("o").textContent="W="+(s.getBoundingClientRect().width/100).toFixed(4);});</script>' % (wght, json.dumps(s), wght, f(ls * 100)))
        out = subprocess.run([K.CHROME, '--headless=new', '--disable-gpu', '--virtual-time-budget=4000', '--dump-dom', 'file://' + page], capture_output=True, text=True, timeout=120).stdout; os.unlink(page)
        _W[key] = float(re.search(r'W=([\d.]+)', out).group(1)) - ls                 # letter-spacing is also added after the last letter: take it off
        json.dump(_W, open(_WC, 'w'), ensure_ascii=False, indent=0)
    return _W[key] * size

PT = 25.4 / 72
def song(s, x, y, pt, fill, anchor='start', ls=0):
    """wording the postal standard wants in 宋体; pt = type size in points (小四 = 12, 小五 = 9)"""
    return '<text x="%s" y="%s" text-anchor="%s" style="font-family:\'Songti SC\',\'STSong\',\'SimSun\',serif;font-size:%spx;fill:%s;letter-spacing:%spx">%s</text>' % (f(x), f(y), anchor, f(pt * PT), fill, f(ls), s)

# ---------------------------------------------------------------- grounds, bands and their edges
def rect(x, y, w, h, fill, rx=0, extra=''):
    return '<rect x="%s" y="%s" width="%s" height="%s"%s fill="%s"%s/>' % (f(x), f(y), f(w), f(h), ' rx="%s"' % f(rx) if rx else '', fill, extra)
def circle(x, y, r, fill='none', stroke=None, sw=0, extra=''):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s%s/>' % (f(x), f(y), f(r), fill, ' stroke="%s" stroke-width="%s"' % (stroke, f(sw)) if stroke else '', extra)
def line(x0, y0, x1, y1, colour, w, dash=None, cap='round'):
    return '<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="%s" fill="none" stroke-linecap="%s"%s/>' % (f(x0), f(y0), f(x1), f(y1), colour, f(w), cap, ' stroke-dasharray="%s"' % dash if dash else '')

_uid = [0]
def uid(): _uid[0] += 1; return 'u%d' % _uid[0]
def clip(shape, content):
    u = uid(); return '<clipPath id="%s">%s</clipPath><g clip-path="url(#%s)">%s</g>' % (u, shape, u, content)
def panel(x0, y0, x1, y1, colour, lat=None, w=7.0, cx=None, y_lat=None, rx=0):
    """a flat area with the lattice tone on tone. cx centres a column of the lattice on that x, y_lat puts the top of a row there"""
    lat = lat or LAT.get(colour); shape = rect(x0, y0, x1 - x0, y1 - y0, '#000', rx); o = rect(x0, y0, x1 - x0, y1 - y0, colour, rx)
    if lat:
        h = w / .776; ya = y0 - h if y_lat is None else y_lat - math.ceil((y_lat - y0) / h + 1) * h
        o += clip(shape, '<path d="%s" fill="%s"/>' % (K.pattern(x0 - w, ya, x1 + w, y1 + h, w, cx=(x0 + x1) / 2 if cx is None else cx), lat))
    return o
def hedge(y, x0, x1, dark, light, dark_above=True):
    """the edge between two areas at height y: the darker one keeps a hairline of itself, detached by a gap in the lighter colour"""
    if dark_above: return rect(x0, y, x1 - x0, GAP, light) + rect(x0, y + GAP, x1 - x0, LINE, dark)
    return rect(x0, y - GAP - LINE, x1 - x0, LINE, dark) + rect(x0, y - GAP, x1 - x0, GAP, light)
def vedge(x, y0, y1, dark, light, dark_left=True):
    if dark_left: return rect(x, y0, GAP, y1 - y0, light) + rect(x + GAP, y0, LINE, y1 - y0, dark)
    return rect(x - GAP - LINE, y0, LINE, y1 - y0, dark) + rect(x - GAP, y0, GAP, y1 - y0, light)
def scallop(y, x0, x1, colour, r=1.0, pitch=2.7):
    """a row of round bites along an edge (the user's perforation), centred on the stretch"""
    n = int((x1 - x0) / pitch); a = (x0 + x1) / 2 - (n - 1) * pitch / 2
    return '<g fill="%s">%s</g>' % (colour, ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(a + i * pitch), f(y), f(r)) for i in range(n)))
def dots(x0, y0, x1, y1, colour, w=.45, gap=1.5):
    return '<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-dasharray=".05 %s" fill="none"/>' % (f(x0), f(y0), f(x1), f(y1), colour, f(w), f(gap))

# ---------------------------------------------------------------- the user's own material
def ucat(name, cx, top, full_h, ring=WHITE, ring_mm=1.2, rot=0):
    """one of the user's 妲猫猫, whole, colours untouched. cx = middle of the drawing's box, top = its top, full_h = height of the whole figure in mm.
    The thick outline is the same drawing underneath in one colour with a round stroke (ring=None leaves it out).
    抱胸 hides an oversized shape behind the arms, so its outline balloons at the chest: use it without a ring or keep the chest covered."""
    c = SYM['猫_' + name]; w, h = float(c['w']), float(c['h']); k = full_h / h
    under = '' if not ring else re.sub(r'fill:[^;"]+', 'fill:%s;stroke:%s;stroke-width:%s;stroke-linejoin:round' % (ring, ring, f(2 * ring_mm / k)), c['svg'])
    return '<g transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,0)">%s%s</g>' % (f(cx), f(top), f(rot), k, f(-w / 2), under, c['svg'])
def sym(name, x, y, h=None, w=None, rot=0, rc=None, op=None):
    """one of the small shapes of the 妲猫猫 sticker set (爪, 心, 气泡, 四叶草 ...), centred on (x, y); rc recolours by exact hex"""
    s = SYM[name]; k = (h / s['h']) if h else (w / s['w']); rc = rc or {}
    g = '<g transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,%s)"%s>' % (f(x), f(y), f(rot), k, f(-s['w'] / 2), f(-s['h'] / 2), '' if op is None else ' opacity="%s"' % f(op))
    for p in s['paths']:
        a = ['d="%s"' % p['d'], 'fill="%s"' % (rc.get(p['fill'], p['fill']) if p.get('fill') else 'none')]
        if p.get('rule'): a.append('fill-rule="evenodd"')
        if p.get('stroke'): a += ['stroke="%s"' % rc.get(p['stroke'], p['stroke']), 'stroke-width="%s"' % f(p['sw']), 'stroke-linecap="%s"' % p['cap'], 'stroke-linejoin="%s"' % p['join']]
        g += '<path %s/>' % ' '.join(a)
    return g + '</g>'
def wordmark(cx, cy, w, fill, rot=0):
    a = K.ASSETS['wordmark']; k = w / a['w']
    return '<path transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(cx), f(cy), f(rot), k, f(-a['w'] / 2), f(-a['h'] / 2), a['d'], fill)
WM_RATIO = K.ASSETS['wordmark']['h'] / K.ASSETS['wordmark']['w']
def signature(cx, cy, w, fill, rot=0):
    a = K.ASSETS['signature']; k = w / a['w']
    return '<path transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(%s,%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(cx), f(cy), f(rot), k, f(-a['w'] / 2), f(-a['h'] / 2), a['d'], fill)
def title(cx, cy, w, fill, rot=0):
    """the lettering 纳西妲生日快乐 with its own swashes, w = width of what is drawn; its height is .384 w"""
    k = w / 1459.0; return '<g transform="translate(%s,%s) rotate(%s) scale(%.5f) translate(-886.5,-451)">%s</g>' % (f(cx), f(cy), f(rot), k, _T.replace('#000000', fill))
def seal(x, y, r, colour, hollow=.5, rot=0, stroke=None, sw=.3):
    if stroke: return '<path transform="translate(%s,%s) rotate(%s)" d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (f(x), f(y), f(rot), K.seal(r), stroke, f(sw))
    return '<path transform="translate(%s,%s) rotate(%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x), f(y), f(rot), K.seal(r, hollow=hollow) if hollow else K.seal(r), colour)
def xrow(x, y, colour, n=5, size=2.15, pitch=3.2, sw=.42, anchor='start'):
    if anchor == 'end': x -= (n - 1) * pitch
    return K.xrow(x, y, n=n, size=size, pitch=pitch, colour=colour, sw=sw)

_BARS = None
def egg_bars():
    """the user's easter-egg barcode (素材库 03平面素材/图标图形/彩蛋条形码.svg, a copy is in 素材/): list of (x, width) in its own modules, and the total"""
    global _BARS
    if _BARS is None:
        s = open(os.path.join(ME, '素材', '彩蛋条形码.svg'), encoding='utf-8').read()
        b = [(float(x), float(w)) for x, w in re.findall(r'<rect x="([\d.]+)" y="0" width="([\d.]+)"', s)]; _BARS = (b, max(x + w for x, w in b))
    return _BARS
def barcode(x, y, w, h, colour, vertical=False):
    """the easter-egg barcode filling w x h at (x, y). vertical=True turns it a quarter (bars lie across, it reads upwards)"""
    b, tot = egg_bars()
    if vertical: return '<g fill="%s">%s</g>' % (colour, ''.join(rect(x, y + h - (bx + bw) / tot * h, w, bw / tot * h, colour) for bx, bw in b))
    return '<g fill="%s">%s</g>' % (colour, ''.join(rect(x + bx / tot * w, y, bw / tot * w, h, colour) for bx, bw in b))

_PLANE = 'M50,0 C50,-3.6 44.5,-5.6 38,-5.6 L11,-5.6 L-19,-42 L-30,-42 L-13,-5.6 L-35,-5.6 L-46,-17.5 L-54,-17.5 L-46.5,-5.2 C-50.5,-4.4 -53,-2.2 -53,0 C-53,2.2 -50.5,4.4 -46.5,5.2 L-54,17.5 L-46,17.5 L-35,5.6 L-13,5.6 L-30,42 L-19,42 L11,5.6 L38,5.6 C44.5,5.6 50,3.6 50,0Z'
def plane(cx, cy, length, colour, rot=0):
    """an airliner seen from above, nose to the right; corners rounded by a stroke of its own colour"""
    k = length / 107.0; return '<path transform="translate(%s,%s) rotate(%s) scale(%.5f)" d="%s" fill="%s" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (f(cx), f(cy), f(rot), k, _PLANE, colour, colour)

def label(cn, en, x, y, colour, anchor='start', size=2.3):
    """the user's label: Chinese, then small letter-spaced capitals (持证人 HOLDER)"""
    if anchor == 'end': return T(en, x, y, size, colour, 'end', 700, .2) + T(cn, x - tw(en, size, 700, .2) - size * .55, y, size * 1.06, colour, 'end', 600, .08)
    return T(cn, x, y, size * 1.06, colour, 'start', 600, .08) + T(en, x + tw(cn, size * 1.06, 600, .08) + size * .62, y, size, colour, 'start', 700, .2)

# ---------------------------------------------------------------- halftone (after the user's key-visual promo pictures; same idea as on the envelopes)
def halftone(box, pitch, weight, k=1.05, rmin=.1, colour=None):
    """dots on a 45-degree grid, radius by weight(x, y) in 0..1; with k > 1 they merge into a solid where the weight is 1.
    colour=None gives the bare circles (for a mask)"""
    x0, y0, x1, y1 = box; s = pitch / math.sqrt(2); o = []
    for j in range(int(y0 / s) - 1, int(y1 / s) + 2):
        for i in range(int(x0 / s) - 1, int(x1 / s) + 2):
            if (i + j) % 2: continue
            x, y = i * s, j * s; r = s * k * weight(x, y)
            if r >= rmin: o.append('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(r)))
    return ''.join(o) if colour is None else '<g fill="%s">%s</g>' % (colour, ''.join(o))
def through_dots(box, pitch, weight, content):
    """content that only shows through halftone dots"""
    u = uid(); x0, y0, x1, y1 = box
    return ('<mask id="%s" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="#000"/><g fill="#fff">%s</g></mask><g mask="url(#%s)">%s</g>'
            % (u, f(x0), f(y0), f(x1 - x0), f(y1 - y0), f(x0), f(y0), f(x1 - x0), f(y1 - y0), halftone(box, pitch, weight), u, content))
def gingham(x0, y0, x1, y1, p, colour, op):
    v, h = [], []; x = p * math.floor(x0 / p)
    while x < x1: v.append('M%s,%sh%sv%sh%sz' % (f(x), f(y0), f(p / 2), f(y1 - y0), f(-p / 2))); x += p
    y = p * math.floor(y0 / p)
    while y < y1: h.append('M%s,%sh%sv%sh%sz' % (f(x0), f(y), f(x1 - x0), f(p / 2), f(-(x1 - x0)))); y += p
    return '<path d="%s" fill="%s" fill-opacity="%s"/><path d="%s" fill="%s" fill-opacity="%s"/>' % (''.join(v), colour, f(op), ''.join(h), colour, f(op))

# ---------------------------------------------------------------- output
def doc(body, dpi=600, bleed=BLEED):
    return K.svg_doc(body, -bleed, -bleed, W + 2 * bleed, H + 2 * bleed, dpi=dpi)
def shoot(body, png, px_per_mm=12.0, bleed=BLEED, box=None):
    """render a card (or a part of it: box = x, y, w, h in mm) to a PNG"""
    x, y, w, h = box or (-bleed, -bleed, W + 2 * bleed, H + 2 * bleed)
    svg, pw, ph = K.svg_doc(body, x, y, w, h, dpi=px_per_mm * 25.4); os.makedirs(os.path.dirname(png), exist_ok=True); K.render_svg(svg, png, pw, ph, ME); return png
