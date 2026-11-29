"""Shared drawing kit for the flat pieces of the 「旅叶知微」 travel set (same style as the cup sleeve).
All geometry is in millimetres; SVGs use a mm viewBox and are rendered with headless Chrome.
"""
import datetime, json, math, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
GREEN, GREEN_D, CREAM, CREAM_D = '#84b403', '#7bae02', '#f7fce8', '#f0f7de'
RULE_L, OLIVE, GOLD = '#e2ecc6', '#4a6402', '#eec55a'
FONT = "'Alimama FangYuanTi VF'"
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
ASSETS = json.load(open(os.path.join(ROOT, '杯套', '素材', '字标与签名_路径.json')))
STICKER = os.path.join(ROOT, '杯套', '素材', '表情包_贴纸.png')
ICON = os.path.join(ROOT, '杯套', '素材', '须弥图标.png')

def f(v): return ('%.3f' % v).rstrip('0').rstrip('.')

def style(size, wght=500, bevl=100, ls=0, fill=GREEN):
    return "font-family:%s;font-size:%spx;font-variation-settings:'wght' %d,'BEVL' %d;letter-spacing:%spx;fill:%s" % (FONT, f(size), wght, bevl, f(size * ls), fill)

def text(s, x, y, anchor='start', **kw):
    return '<text x="%s" y="%s" text-anchor="%s" style="%s">%s</text>' % (f(x), f(y), anchor, style(**kw), s)

# ---- self-drawn shapes -------------------------------------------------------
_OGEE = [(0, .5), (0, .7), (.27, .695), (.27, .81), (.42, .81), (.5, .935), (.5, 1), (.5, .935), (.58, .81), (.73, .81),
         (.73, .695), (1, .7), (1, .5), (1, .3), (.73, .305), (.73, .19), (.58, .19), (.5, .065), (.5, 0), (.5, .065),
         (.42, .19), (.27, .19), (.27, .305), (0, .3), (0, .5)]

def ogee(x, y, w, h):
    q = ['%s,%s' % (f(x + u * w), f(y + v * h)) for u, v in _OGEE]
    return 'M' + q[0] + ''.join('C' + ' '.join(q[i:i + 3]) for i in range(1, len(q), 3)) + 'Z'

def pattern(x0, y0, x1, y1, w=7.0, cx=None):
    """ogee lattice covering the box; cx centres a column on that x"""
    h = w / 0.776
    if cx is not None: x0 = cx - w / 2 - math.ceil((cx - w / 2 - x0) / w) * w
    return ''.join(ogee(x0 + i * w, y0 + j * h, w, h) for j in range(int((y1 - y0) / h) + 2) for i in range(int((x1 - x0) / w) + 2))

def seal(R, notch=.31, hollow=None):
    def one(R):
        d = []
        for k in range(4):
            c, s_ = math.cos(math.radians(90 * k)), math.sin(math.radians(90 * k))
            pts = [(-notch, -notch), (-notch, -notch - .33), (-.045, -.855), (0, -1), (.045, -.855), (notch, -notch - .33), (notch, -notch)]
            pts = ['%s,%s' % (f(R * (x * c - y * s_)), f(R * (x * s_ + y * c))) for x, y in pts]
            d.append(('M' if k == 0 else 'L') + pts[0] + 'C' + ' '.join(pts[1:4]) + 'C' + ' '.join(pts[4:7]))
        return ''.join(d) + 'Z'
    return one(R) + (one(R * hollow) if hollow else '')

def xmark(size):
    a, g = size / 2, size * .14
    return ''.join('M%s,%s L%s,%s' % (f(sx * g), f(sy * g), f(sx * a), f(sy * a)) for sx in (-1, 1) for sy in (-1, 1))

def xrow(x, y, n=5, size=2.15, pitch=3.2, colour=GREEN, sw=.42):
    return ''.join('<path transform="translate(%s,%s)" d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"%s/>'
                   % (f(x + i * pitch), f(y), xmark(size), colour, f(sw), ' opacity=".35"' if i == n - 1 else '') for i in range(n))

def leaf(L):
    return 'M%s,0 C%s,%s %s,%s %s,0 C%s,%s %s,%s %s,0 Z' % (f(-L / 2), f(-L * .2), f(-L * .34), f(L * .22), f(-L * .3), f(L / 2),
                                                           f(L * .22), f(L * .3), f(-L * .2), f(L * .34), f(-L / 2))

def halftone(x0, x1, y0, y1, pitch=.62, rmax=.235, fade=10.5):
    out = []; step = pitch / math.sqrt(2); k = 0; y = y0
    while y < y1:
        x = x0 + (step if k % 2 else 0); depth = max(0.0, min(1.0, (y - y0) / fade))
        while x < x1:
            r = rmax * (1 - .8 * depth) * (.45 + .55 * (.5 + .5 * math.sin(x / 9.0 + 1.1)))
            if r > .045: out.append('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(r)))
            x += 2 * step
        y += step; k += 1
    return ''.join(out)

def ean13(digits12):
    Lc = ['0001101', '0011001', '0010011', '0111101', '0100011', '0110001', '0101111', '0111011', '0110111', '0001011']
    Rc = [''.join('1' if c == '0' else '0' for c in s) for s in Lc]; Gc = [s[::-1] for s in Rc]
    par = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL']
    d = [int(c) for c in digits12]; d.append((10 - (sum(d[0::2]) + 3 * sum(d[1::2])) % 10) % 10)
    bits = '101' + ''.join((Lc if p == 'L' else Gc)[n] for n, p in zip(d[1:7], par[d[0]])) + '01010' + ''.join(Rc[n] for n in d[7:]) + '101'
    return bits, ''.join(map(str, d))

def bars(bits, mod, height):
    out, i = [], 0
    while i < len(bits):
        if bits[i] == '1':
            j = i
            while j < len(bits) and bits[j] == '1': j += 1
            out.append('<rect x="%s" y="0" width="%s" height="%s"/>' % (f(i * mod), f((j - i) * mod), f(height))); i = j
        else: i += 1
    return ''.join(out)

def outlined(which, cx, cy, width, rot=0, inner=GREEN, ring=CREAM, ring_w=.48, hair=None, hair_w=.17):
    """the user's wordmark ('wordmark') or signature ('signature') with the backing-card outline treatment"""
    a = ASSETS[which]; k = width / a['w']; d = a['d']
    g = ['<g transform="translate(%s,%s) rotate(%s) scale(%s) translate(%s,%s)" fill-rule="evenodd" stroke-linejoin="round">' % (f(cx), f(cy), f(rot), f(k), f(-a['w'] / 2), f(-a['h'] / 2))]
    if hair: g.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (d, hair, f(2 * (ring_w + hair_w) / k)))
    g.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (d, ring, f(2 * ring_w / k)))
    g.append('<path d="%s" fill="%s"/></g>' % (d, inner))
    return ''.join(g)

def image(path, cx, cy, w, h, rot=0):
    return '<image href="file://%s" transform="translate(%s,%s) rotate(%s)" x="%s" y="%s" width="%s" height="%s"/>' % (path, f(cx), f(cy), f(rot), f(-w / 2), f(-h / 2), f(w), f(h))

# ---- composite pieces shared by the set ----------------------------------------
def rect(x, y, w, h, fill, extra=''):
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>' % (f(x), f(y), f(w), f(h), fill, extra)

def hline(x0, x1, y, colour=GREEN, w=.2):
    return '<path d="M%s,%s H%s" stroke="%s" stroke-width="%s"/>' % (f(x0), f(y), f(x1), colour, f(w))

def route(x0, x1, y, size, colour, vein=CREAM, labels=True, sub=True):
    """SMR ..... leaf  ETH, codes sitting on baseline y, spanning x0..x1"""
    o = [text('SMR', x0, y, size=size, wght=700, fill=colour), text('ETH', x1, y, 'end', size=size, wght=700, fill=colour)]
    a = x0 + 2.2 * size + .16 * size; b = x1 - 2.14 * size - .16 * size; L = min(.48 * size, (b - a) * .42); ym = y - .36 * size
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-dasharray=".05 %s"/>' % (f(a), f(ym + .05 * size), f(b - L - .22 * size), colour, f(max(.3, .04 * size)), f(max(.95, .125 * size))))
    o.append('<g transform="translate(%s,%s) rotate(-24)"><path d="%s" fill="%s"/><path d="M%s,0 H%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/></g>' % (f(b - L / 2), f(ym - .02 * size), leaf(L), colour, f(-L * .28), f(L * .36), vein, f(max(.2, .028 * size))))
    ls = max(1.7, .21 * size)
    if labels:
        o.append(text('FROM', x0 + .04 * size, y - .98 * size, size=ls, wght=600, ls=.16, fill=colour)); o.append(text('TO', x1, y - .98 * size, 'end', size=ls, wght=600, ls=.16, fill=colour))
    if sub:
        o.append(text('须弥', x0 + .04 * size, y + .46 * size, size=max(2.0, .26 * size), wght=500, ls=.08, fill=colour)); o.append(text('地球', x1 - .02 * size, y + .46 * size, 'end', size=max(2.0, .26 * size), wght=500, ls=.08, fill=colour))
    return ''.join(o)

def barcode(x, y, colour, h=6.6, mod=.262, digits=True, anchor='start', digit_colour=None):
    bits, d = ean13('202610270000'); w = 95 * mod
    if anchor == 'end': x -= w
    elif anchor == 'middle': x -= w / 2
    o = '<g transform="translate(%s,%s)" fill="%s">%s</g>' % (f(x), f(y), colour, bars(bits, mod, h))
    if digits: o += text(d, x + w / 2 + .3, y + h + 2.45, 'middle', size=1.75, wght=500, ls=.34, fill=digit_colour or colour)
    return o

def rules(x, y, lines, colour, size=2.35, pitch=4.1, num_w=5.2):
    return ''.join(text('%02d' % (i + 1), x, y + i * pitch, size=1.95, wght=700, ls=.1, fill=colour) + text(t, x + num_w, y + i * pitch, size=size, wght=500, ls=.04, fill=colour) for i, t in enumerate(lines))

FINE_1, FINE_2 = '本活动为非营利性玩家同人企划', '与「原神」官方无关，不代表官方立场'

# ---- output ------------------------------------------------------------------
def xmlns(*parts):
    """namespace declarations for the root <svg>, for prefixes the content uses. The user's 妲猫猫 drawings (图形.json) come from an Affinity export and keep its
    affinity:id attributes; inside an HTML page that is harmless, but an .svg FILE without the declaration is not valid XML: no thumbnail, and it will not open."""
    s = ''.join(parts)
    return ''.join(' xmlns:%s="%s"' % (p, u) for p, u in (('affinity', 'https://www.affinity.studio/'), ('serif', 'http://www.serif.com/')) if p + ':' in s)

def svg_doc(body, x0, y0, w, h, dpi=600, defs=''):
    px = dpi / 25.4
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"%s width="%d" height="%d" viewBox="%s %s %s %s">\n<defs>%s</defs>\n%s\n</svg>\n'
            % (xmlns(defs, body), round(w * px), round(h * px), f(x0), f(y0), f(w), f(h), defs, body)), round(w * px), round(h * px)

def shoot(html_text, png, w, h, base_dir, scale=1):
    """render a page to a PNG with headless Chrome. Several sessions render at the same time, so the temporary page has a unique name and a failed launch
    (two Chromes starting together: one of them can exit with status 2) is simply tried again. Do NOT give each launch its own --user-data-dir: with a fresh profile Chrome hangs here."""
    import time
    page = os.path.join(base_dir, '_page_%d_%s.html' % (os.getpid(), os.urandom(4).hex())); open(page, 'w', encoding='utf-8').write(html_text)
    try:
        last = None
        for attempt in range(6):
            try:
                last = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--default-background-color=00000000',
                                       '--force-device-scale-factor=%d' % scale, '--window-size=%d,%d' % (w, h), '--screenshot=' + png, 'file://' + page], capture_output=True, timeout=240)
            except subprocess.TimeoutExpired as e:
                last = e
            if getattr(last, 'returncode', 1) == 0: return
            time.sleep(1.0 + 1.5 * attempt)
        raise RuntimeError('Chrome could not render %s after 6 tries: %r' % (png, getattr(last, 'stderr', last)))
    finally:
        os.unlink(page)

def render_svg(svg_text, png, w, h, base_dir):
    shoot('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:transparent}svg{display:block}</style>' + svg_text, png, w, h, base_dir)

def preview_sheet(subtitle, body_html, png, base_dir, w=3600, h=2700, css='', note='风格练习稿 · 未定稿'):
    """presentation page in the PREVIEW format (gingham ground, header, footer band) drawn from scratch"""
    html = '''<!doctype html><meta charset="utf-8"><style>
:root{--g:#84b403;--c:#f7fce8;--o:#4a6402}*{box-sizing:border-box}html,body{margin:0}
body{width:%(w)dpx;height:%(h)dpx;position:relative;overflow:hidden;background:var(--c);font-family:'Alimama FangYuanTi VF';font-variation-settings:'wght' 500,'BEVL' 100;color:var(--g)}
.gingham{position:absolute;inset:0;background:repeating-linear-gradient(90deg,rgba(132,180,3,.075) 0 112px,transparent 112px 225px),repeating-linear-gradient(0deg,rgba(132,180,3,.075) 0 112px,transparent 112px 225px)}
h1{position:absolute;left:340px;top:268px;margin:0;font-size:150px;line-height:1;font-variation-settings:'wght' 700,'BEVL' 100;letter-spacing:4px}
.sub{position:absolute;left:342px;top:444px;font-size:62px}
.tr{position:absolute;right:340px;top:330px;text-align:right;font-size:62px;line-height:1.55}
.tr .l{display:flex;align-items:center;justify-content:flex-end;gap:22px}.tr i{display:block;width:330px;height:3px;background:var(--g)}.tr svg{width:86px;height:86px}
.cap{font-size:42px;color:var(--o);text-align:center;margin-top:20px}
footer{position:absolute;left:0;right:0;bottom:0;height:150px;background:var(--g);color:var(--c)}
footer .d{position:absolute;left:78px;top:38px;font-size:66px;font-variation-settings:'wght' 600,'BEVL' 100}
footer .sq{position:absolute;left:520px;top:52px;display:flex;gap:29px}footer .sq b{width:47px;height:47px;border-radius:9px;background:var(--c)}
footer .r{position:absolute;right:78px;top:30px;text-align:right;font-size:33px;line-height:1.45;opacity:.92}
%(css)s</style><div class="gingham"></div><h1>PREVIEW</h1><div class="sub">%(subtitle)s</div>
<div class="tr"><div class="l"><svg viewBox="-1.1 -1.1 2.2 2.2"><path fill="#84b403" fill-rule="evenodd" d="%(seal)s"/></svg><i></i>「旅叶知微」</div>2026第四届纳西妲生日会</div>
%(body)s
<footer><div class="d">%(day)s</div><div class="sq"><b></b><b></b><b style="opacity:.55"></b><b style="opacity:.3"></b><b style="background:#4a6402"></b></div>
<div class="r">%(note)s<br>本设计与「原神」官方无关，其中涉及的「原神」游戏内容，其知识产权及相关权益归米哈游所有</div></footer>''' % {
        'w': w, 'h': h, 'css': css, 'subtitle': subtitle, 'seal': seal(1.0, hollow=.5), 'body': body_html, 'day': datetime.date.today().strftime('%Y.%m.%d'), 'note': note}
    shoot(html, png, w, h, base_dir)


def vellum(shapes, uid, op=.66, line='#84b403', lw=.2):
    """a sheet of tracing paper the way print can do it: a flat white tint over whatever lies beneath, and a hairline round it.
    No blur and no soft shadow: frosted glass is a screen habit, not for printed pieces (user, 2026-10-05).
    shapes = svg shapes filled #fff; several shapes together are treated as one outline. line=None leaves the hairline out"""
    o = []
    if line:
        o.append('<mask id="vo%s"><rect x="-400" y="-400" width="1000" height="1000" fill="#fff"/>%s</mask><g mask="url(#vo%s)">%s</g>' % (
            uid, shapes.replace('#fff', '#000'), uid, shapes.replace('fill="#fff"', 'fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"' % (line, f(2 * lw)))))
    o.append('<g opacity="%s">%s</g>' % (f(op), shapes.replace('#fff', '#ffffff')))
    return ''.join(o)


# ---- 2026-10-12 线 A 追加：给矢量小人垫一圈粗描边，带缩放的嵌套零件也一样粗 ----
def _tf_scale(t):
    import re as _re
    k = 1.0
    for name, args in _re.findall(r'(matrix|scale)\(([^)]*)\)', t or ''):
        v = [float(x) for x in _re.split(r'[\s,]+', args.strip()) if x]
        if name == 'matrix' and len(v) == 6: k *= abs(v[0] * v[3] - v[1] * v[2]) ** .5
        elif name == 'scale' and v: k *= abs(v[0] * (v[1] if len(v) > 1 else v[0])) ** .5
    return k or 1.0

def ring_copy(svg, colour, width):
    """一份只有一个颜色的副本，每个形状都加同色的圆头粗线：垫在原图下面就是一圈粗描边。width = 描边线宽（svg 最外层的单位，等于露出来的宽度的两倍）。
    形状外面套着带缩放的 <g transform> 时，线宽按累计缩放折回去，各处描边才一样粗。
    （以前各脚本是用正则给每个形状同一个 stroke-width：妲猫猫"抱胸""手机""思考"里有放大过好几倍的小零件，会描出一大团。）"""
    import re as _re
    out = []; stack = [1.0]; pos = 0
    for m in _re.finditer(r'<(/?)(g|path)\b([^>]*)>', svg):
        out.append(svg[pos:m.start()]); pos = m.end(); close, tag, attrs = m.groups()
        t = _re.search(r'transform="([^"]*)"', attrs); k = _tf_scale(t.group(1)) if t else 1.0
        if tag == 'g':
            if close:
                if len(stack) > 1: stack.pop()
            elif not attrs.rstrip().endswith('/'): stack.append(stack[-1] * k)
            out.append(m.group(0)); continue
        if close: out.append(m.group(0)); continue                     # </path> 原样留着
        paint = 'fill:%s;stroke:%s;stroke-width:%s;stroke-linejoin:round' % (colour, colour, f(width / (stack[-1] * k)))
        a2, n = _re.subn(r'fill:[^;"]+', paint, attrs, count=1)
        if not n:
            if 'style="' in attrs: a2 = attrs.replace('style="', 'style="%s;' % paint, 1)
            else:
                slash = attrs.rstrip().endswith('/'); a2 = attrs.rstrip().rstrip('/') + ' style="%s"' % paint + ('/' if slash else '')
        out.append('<path%s>' % a2)
    out.append(svg[pos:]); return ''.join(out)
