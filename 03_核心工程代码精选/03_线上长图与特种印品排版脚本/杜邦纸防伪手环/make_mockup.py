"""The wristband as worn: Blender renders (mockup_blender.py) and a flat diagram of what ends up underneath.

    python3 make_mockup.py            render (about a minute, CPU) and build the sheet
    python3 make_mockup.py --sheet    rebuild the sheet from the renders that are already there

"loop" = the length of one turn once the band is closed. The adhesive tab (x = 0..27) lies on top; its free edge lands on
x = loop, and everything to the right of that is underneath (first under the tab, then under the band's own beginning).
The loop lengths and the wrist sizes they stand for are my own round numbers (wrist + about 10 mm of ease).
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '工具'))
import kit as K
from kit import f
import make_wristband as B

BASE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(BASE, '输出'); SHOTS = os.path.join(OUT, '佩戴示意')
BLENDER = '/opt/homebrew/bin/blender'; VARIANT = '主绿'; PX = (1500, 1000); SAMPLES = 160
TYPICAL = 165
LOOPS = ((135, '很细，小朋友'), (150, '偏细'), (165, '常见'), (185, '偏粗'))                   # loop length in mm, who that is
ROUND = ((60, '字标和日期'), (121, '座位和写字框'), (TYPICAL - 8, '闭合处：粘贴端压在上面，盖住她的马尾'))   # which point of the band faces the camera
SHUT = (135, 150, 185)

def shot(loop, facing): return os.path.join(SHOTS, '圈长%d_朝向%d.png' % (loop, facing))

def render():
    os.makedirs(SHOTS, exist_ok=True); jobs = [(TYPICAL, a) for a, _ in ROUND] + [(c, c - 8) for c in SHUT]; args = []
    for c, a in jobs: args += [shot(c, a), str(c), str(a), str(PX[0]), str(PX[1])]
    tex = os.path.join(BASE, '印刷稿', '手环_%s_print.png' % VARIANT)
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python', os.path.join(BASE, 'mockup_blender.py'), '--', tex, str(SAMPLES)] + args, capture_output=True, text=True)
    missing = [p for p in args[::5] if not os.path.exists(p)]
    if missing: print(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit('没有渲染出来: %s' % missing)

def flat():
    """the band laid flat, with a bar for each loop length showing what lies underneath"""
    tex = os.path.join(BASE, '印刷稿', '手环_%s_print.png' % VARIANT); W, H, BL = B.W, B.H, B.BLEED; ink = '#4a6301'; S = 3000 / 262.0; top = -17.0
    rows = len(LOOPS); bottom = H + 4.5 + rows * 7.6 + 1
    o = ['<svg viewBox="-6 %s 262 %s" width="3000" height="%d" style="display:block">' % (f(top), f(bottom - top), round((bottom - top) * S)),
         '<image href="%s" x="%s" y="%s" width="%s" height="%s"/>' % (tex, f(-BL), f(-BL), f(W + 2 * BL), f(H + 2 * BL)),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#f7fce8" stroke-width="%s"/>' % (f(-BL / 2), f(-BL / 2), f(W + BL), f(H + BL), f(BL)),   # hide the bleed
         '<rect x="0" y="0" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".3"/>' % (f(W), f(H), ink)]
    def span(x0, x1, y, label):
        return ('<path d="M%s,%s V%s M%s,%s V%s M%s,%s H%s" stroke="%s" stroke-width=".3" fill="none"/>' % (f(x0), f(y - 1.2), f(y + 1.2), f(x1), f(y - 1.2), f(y + 1.2), f(x0), f(y), f(x1), ink)
                + K.text(label, (x0 + x1) / 2, y - 1.7, 'middle', size=3.3, wght=600, fill=ink))
    bx = B.BOX[0] + B.BOX[2]
    o += [span(bx, W, -10.6, '写字框右边到末端 %s mm' % f(W - bx)), span(B.X_TAIL, W, -3.4, '尾段色带 %s mm' % f(W - B.X_TAIL)),
          span(0, B.X_TAB, -3.4, '粘贴端 %s' % f(B.X_TAB))]
    for i, (c, who) in enumerate(LOOPS):
        y = H + 4.5 + i * 7.6
        o.append('<path d="M%s,%s V%s" stroke="%s" stroke-width=".35" stroke-dasharray="1.5 1.1" fill="none"/>' % (f(c), f(-.8), f(y), ink))
        o.append('<rect x="%s" y="%s" width="%s" height="5.6" rx="1" fill="%s" opacity=".17"/>' % (f(c), f(y), f(W - c), ink))
        o.append('<rect x="%s" y="%s" width="%s" height="5.6" rx="1" fill="%s" opacity=".62"/>' % (f(c), f(y), f(B.X_TAB), ink))
        o.append(K.text('粘贴端', c + B.X_TAB / 2, y + 3.95, 'middle', size=3.1, wght=600, fill='#f7fce8'))
        o.append(K.text('圈长 %d mm（%s）：右边 %d mm 在下面' % (c, who, W - c), c - 2.2, y + 4.0, 'end', size=3.3, wght=600, fill=ink))
    return ''.join(o) + '</svg>'

def sheet():
    def card(loop, facing, cap):
        return '<div class="one"><div class="card"><img src="%s"></div><div class="cap">%s</div></div>' % (shot(loop, facing), cap)
    who = dict(LOOPS)
    r1 = ''.join(card(TYPICAL, a, t) for a, t in ROUND)
    r2 = ''.join(card(c, c - 8, '<b>圈长 %d mm</b>%s' % (c, t)) for c, t in zip(SHUT, (
        '写字框被盖住 %s mm，看不到她' % f(B.BOX[0] + B.BOX[2] - 135), '写字框刚好完整，看不到她', '她完整，尾段的字露出半个')))
    body = '''<div class="col"><div class="h">戴上以后转一圈（圈长 %d mm，%s）</div><div class="row">%s</div>
<div class="h" style="margin-top:64px">手腕粗细不同时的闭合处</div><div class="row">%s</div>
<div class="h" style="margin-top:64px">摊平看：粘贴端落在哪里，右边有多少压在下面</div><div class="zones">%s</div></div>''' % (TYPICAL, who[TYPICAL], r1, r2, flat())
    css = '''.col{position:absolute;left:300px;top:610px;width:3000px}.h{font-size:54px;font-variation-settings:'wght' 700,'BEVL' 100;margin-bottom:26px}
.row{display:flex;gap:45px}.card{width:970px;height:647px;border-radius:22px;overflow:hidden;background:linear-gradient(#fbfdf3,#eef4dc);box-shadow:0 0 0 3px rgba(74,99,1,.22)}
.card img{display:block;width:970px;height:647px;-webkit-mask-image:linear-gradient(to bottom,transparent 0,#000 17%,#000 83%,transparent 100%)}
.cap{font-size:38px;color:#4a6301;margin-top:14px;text-align:left}.cap b{color:#84b403;margin-right:22px;font-variation-settings:'wght' 700,'BEVL' 100}
.zones{background:rgba(255,255,255,.55);border-radius:18px;padding:6px 0}'''
    K.preview_sheet('入场手环 · 佩戴示意', body, os.path.join(OUT, '手环_佩戴示意.png'), OUT, w=3600, h=3640, css=css,
                    note='示意图 · 纸的厚度画厚了一倍，手臂只是一个示意的形体 · 圈长和腕围是我取的整数')

if __name__ == '__main__':
    if '--sheet' not in sys.argv: render()
    sheet(); print('ok')
