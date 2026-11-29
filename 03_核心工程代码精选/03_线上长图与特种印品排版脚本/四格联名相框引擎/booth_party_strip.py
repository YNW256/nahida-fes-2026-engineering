# -*- coding: utf-8 -*-
"""合作自拍机品牌相框 ·「贴纸派对」竖条（第四版）：以芙宁娜「Dream Journey」那张为参考（拆解见 参考/芙宁娜拆解笔记.md），不是照抄。
第四版（用户 10-19：第三版右边的字还小——图占不满这一长条，就把字放大，一举两得）：
  · 背面舞台窗缩到刚好装下人物（下沿 101 → 89.5 mm），空出来的高度给标题；标题只取手写字的「字」那一组（去掉两边的弧线），
    同样宽度下字大约 1.6 倍，两色交替；横幅字、日期丝带、底部小字、字标都放大；妲猫猫挪到窗的左下（人物的脚在右下）。
  · 照片条：顶上挂牌里的签名塞不下（N 的长笔画压到内线），改成 HAPPY BIRTHDAY 字牌并放大；底部小字放大。
第三版的脚本留在 pai_party_strip_v3.py。
    python3 pai_party_strip.py
用户 10-19 对第二版的意见（摘要）：照片间距拥挤（芙宁娜把边框加粗、照片被挡掉一点，间距才舒服）；贴纸层级不对；左半边间距难受、外围单调、顶部没内容；
底下 HAPPY BIRTHDAY 和 10.27 敷衍、形状草率、线条粗细不规范；背面图形草率（圆里的四叶印顶到圆边、圆角框线和四叶印叠在一起）；
中线不明（PSD 是带出血的，裁完后中线在哪）；标题字后面的云形底板太丑；日期丝带左边做反了；礼物盒这类自己画的图形要统一样式；底部英文偏离中线；
标题字要以「日」「快」之间的缝（或「西」的中心）为中线对称放。
这一版的规矩：
  · 中线：PSD 参考线——中裁线 x 600 px，出血线离边 30 px。照片条以照片中线 x 321.5 px 为轴，背面以 (600 + 1170) / 2 = 885 px 为轴，各自所有结构对称于自己的轴。
  · 照片格（拍摄框）照 PSD 不动；洞缩小到 471 × 330 px 并在框里稍往下放，格间 46 px（≈ 芙宁娜的 13%），第一格上面留出挂牌的位置。
  · 层级：照片和框是同一层；贴纸要么整个压在上面（Q 版趴在窗沿上，平切口落在框的外沿），要么整个在后面（从框后面露出来的纸）。
  · 一套线宽和颜色：贴纸 = 填色 + 0.28 mm 绿描边 + 0.75 mm 白晕（+ 很淡的平涂影子）；装饰细线 0.25 mm；窗框是色带 + 0.18 mm 同色系细边。"""
import math, os, re, sys, json
import cv2
import numpy as np
from PIL import Image
import pai_common as P
import pai_parts as Q
from pai_common import Face, Slot, W, H, CUT, DATE, FLAT, f, mm, px
K, CC, M3 = P.K, P.CC, P.M3
import pai_paidui as PD
CS = PD.CS

# ---- 规范 ------------------------------------------------------------------------------------
OUT, HALO, SHC = '#6aa50a', '#fcffee', '#2f6205'          # 贴纸描边、白晕、影子色
LW, HW, SHO, SHD = .28, .75, .14, (.35, .5)                # 描边宽、白晕宽、影子不透明度、影子错开
ORN = .25                                                  # 装饰细线
GOLD_F, GOLD_D, LIME_F, LIME_D, PINK_F = '#ffe57a', '#f2c94c', '#cfe78c', '#a9d04a', '#ffc9d2'
CR_B, CR_L = '#f8f0c6', '#d6c98a'                          # 奶油色窗框带 / 细边
LT_B, LT_L = '#f6fbe4', '#bcdc76'                          # 浅色窗框带 / 细边
BG_T, BG_B = '#ebf5d0', '#dbeeb0'
AX_L = mm(321.5)                                           # 照片条的轴（照片中线）
AX_R = mm(885.0)                                           # 背面的轴（中裁线到右出血线的正中）

def sticker(shape, fill, extra='', lw=LW, hw=HW, shadow=True, out=OUT):
    """任意路径做成贴纸：白晕 + 描边 + 填色（+ 平涂影子）。shape 是若干 <path>/<circle>…（不带填色）"""
    g = lambda col, wd, more='': '<g fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s>%s</g>' % (col, col, f(wd), more, shape)
    o = []
    if shadow: o.append(g(SHC, 2 * (lw + hw), ' opacity="%s" transform="translate(%s %s)"' % (SHO, f(SHD[0]), f(SHD[1]))))
    if hw: o.append(g(HALO, 2 * (lw + hw)))
    o.append(g(out, 2 * lw)); o.append('<g fill="%s">%s</g>' % (fill, shape)); o.append(extra)
    return ''.join(o)

def tr(cx, cy, rot=0, k=1, body=''):
    return '<g transform="translate(%s %s) rotate(%s) scale(%s)">%s</g>' % (f(cx), f(cy), f(rot), f(k), body)

# ---- 零件（都用上面那套线宽） ----------------------------------------------------------------------
_SP = None
def star(cx, cy, s, fill=GOLD_F, rot=0, out=None):
    """四叶星（素材库「四叶印（空心）」外轮廓），s = 外接宽"""
    global _SP
    if _SP is None: CS.spark(0, 0, 1); _SP = CS._SPARK
    k = s / 139.66
    shape = '<path d="%s" transform="translate(%s %s) rotate(%s) scale(%s) translate(-69.83 -69.83)"/>' % (_SP, f(cx), f(cy), f(rot), f(k))
    return sticker(shape, fill, out=out or (GOLD_D if fill == GOLD_F else OUT))

def balloon(cx, cy, r, fill=GOLD_F, rot=0, string=6.0, dots='#e9c64a'):
    """半透明气球：椭圆身子 + 小结 + 右下一片网点 + 左上一道高光 + 细线"""
    rx, ry = r, r * 1.16
    body = '<ellipse cx="0" cy="0" rx="%s" ry="%s"/><path d="M%s,%s L%s,%s L0,%s Z"/>' % (f(rx), f(ry), f(-r * .17), f(ry + r * .2), f(r * .17), f(ry + r * .2), f(ry - r * .06))
    uid = 'bd%d' % (abs(hash((cx, cy, r))) % 100000)
    halftone = ('<clipPath id="%s"><ellipse cx="0" cy="0" rx="%s" ry="%s"/></clipPath><g clip-path="url(#%s)" fill="%s" opacity=".55">%s</g>'
                % (uid, f(rx), f(ry), uid, dots, ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x * .55), f(y * .55), f(.09 + .07 * max(0, (x + y) / 9)))
                                                           for x in range(-6, 7) for y in range(-6, 7) if (x + y) % 2 == 0 and x + y > 1)))
    hl = '<path d="M%s,%s A%s,%s 0 0 1 %s,%s" fill="none" stroke="#ffffff" stroke-width="%s" stroke-linecap="round" opacity=".9"/>' % (f(-rx * .58), f(-ry * .12), f(rx * .72), f(ry * .72), f(-rx * .12), f(-ry * .7), f(r * .15))
    s_ = '<path d="M0,%s C%s,%s %s,%s %s,%s" fill="none" stroke="%s" stroke-width=".2" stroke-linecap="round"/>' % (f(ry + r * .2), f(r * .7), f(ry + string * .35), f(-r * .6), f(ry + string * .7), f(r * .25), f(ry + string), OUT)
    return tr(cx, cy, rot, 1, s_ + sticker(body, fill, halftone + hl))

def streamer(x, y, s, fill=LIME_F, rot=0, flip=False):
    """一条扁扁的卷曲彩带（芙宁娜第二格右下那条）：带宽 0.9 s，绕一个圈"""
    d = 'M0,0 C1.2,-1.1 2.8,-1.0 3.0,.3 C3.2,1.5 1.8,2.0 1.5,1.0 C1.2,.0 2.6,-.9 4.0,-.5 C5.0,-.2 5.6,.6 6.4,.4'
    sx = -1 if flip else 1; t = 'translate(%s %s) rotate(%s) scale(%s %s)' % (f(x), f(y), f(rot), f(sx * s), f(s))
    band = .62
    g = lambda col, wd, op=1: '<path d="%s" transform="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round" opacity="%s"/>' % (d, t, col, f(wd / s), op)
    return g(HALO, band * s + 2 * (LW + HW)) + g(OUT, band * s + 2 * LW) + g(fill, band * s)

def puffy_hearts(cx, cy, s, rot=0):
    """两颗胖胖的点点爱心叠在一起（芙宁娜第四格左下）"""
    c = PD.SYM['心_绿']; d = c['paths'][0]['d']
    def one(x, y, w, fill, dot, r_):
        k = w / c['w']; uid = 'ph%d' % (abs(hash((x, y, w))) % 100000)
        dots = ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(i * 30 + (15 if j % 2 else 0)), f(j * 26), f(5.0)) for i in range(-1, 8) for j in range(0, 8))
        shape = '<path d="%s"/>' % d
        body = sticker(shape, fill, '<clipPath id="%s">%s</clipPath><g clip-path="url(#%s)" fill="%s" opacity=".55">%s</g>' % (uid, shape, uid, dot, dots), lw=LW / k, hw=HW / k)
        return '<g transform="translate(%s %s) rotate(%s) scale(%s) translate(%s %s)">%s</g>' % (f(x), f(y), f(r_), f(k), f(-c['w'] / 2), f(-c['h'] / 2), body)
    return one(cx - s * .22, cy - s * .24, s * .9, LIME_F, '#9cc93a', rot - 10) + one(cx + s * .16, cy + s * .26, s, GOLD_F, '#e2b43a', rot + 8)

def arc_word(text, cx, cy, R, size, start, step):
    """沿弧排的气泡字：浅色字 + 0.45 绿描边 + 白晕，每个字转到切线方向"""
    o1, o2, o3, o4 = [], [], [], []
    for i, ch in enumerate(text):
        a = math.radians(start + i * step); x, y = cx + R * math.cos(a), cy + R * math.sin(a); rot = start + i * step + 90
        t = lambda st: '<g transform="translate(%s %s) rotate(%s)"><text x="0" y="%s" text-anchor="middle" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 800,\'BEVL\' 100;%s">%s</text></g>' % (
            f(x), f(y), f(rot), f(size * .36), K.FONT, f(size), st, ch)
        o1.append(t('fill:%s;stroke:%s;stroke-width:%spx;stroke-linejoin:round;opacity:%s' % (SHC, SHC, f(2 * (.45 + HW)), SHO)))
        o2.append(t('fill:%s;stroke:%s;stroke-width:%spx;stroke-linejoin:round' % (HALO, HALO, f(2 * (.45 + HW)))))
        o3.append(t('fill:%s;stroke:%s;stroke-width:%spx;stroke-linejoin:round' % (OUT, OUT, f(.9))))
        o4.append(t('fill:#f3fae0'))
    return '<g transform="translate(%s %s)">%s</g>%s%s%s' % (f(SHD[0]), f(SHD[1]), ''.join(o1), ''.join(o2), ''.join(o3), ''.join(o4))

def notched(q, n=2.6, r=1.0):
    """四角被一个小圆角方块咬掉的票签（芙宁娜第四格）：每个角往里缩一个 n × n 的台阶，台阶的拐角带 r 圆角"""
    a, b, c, e = q
    pts = [(a + n, b), (c - n, b), (c - n, b + n), (c, b + n), (c, e - n), (c - n, e - n), (c - n, e), (a + n, e), (a + n, e - n), (a, e - n), (a, b + n), (a + n, b + n)]
    # 每个拐点做圆角：外凸的角和内凹的角都用 r
    d = []; N = len(pts)
    for i in range(N):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % N]
        v1 = ((p0[0] - p1[0]), (p0[1] - p1[1])); v2 = ((p2[0] - p1[0]), (p2[1] - p1[1]))
        l1, l2 = math.hypot(*v1), math.hypot(*v2); a1 = (p1[0] + v1[0] / l1 * r, p1[1] + v1[1] / l1 * r); a2 = (p1[0] + v2[0] / l2 * r, p1[1] + v2[1] / l2 * r)
        d.append(('M' if i == 0 else 'L') + '%s,%s Q%s,%s %s,%s' % (f(a1[0]), f(a1[1]), f(p1[0]), f(p1[1]), f(a2[0]), f(a2[1])))
    return ' '.join(d) + ' Z'

def frame_rim(d, band, line, bw, lw=.18):
    """窗框：一圈色带 + 外面一道同色系细边 + 很淡的影子（只描边、往外）。
    10-20 用户批注"各种边框都再精细一点，增加设计丰富度完成度" → 色带里再加一道装饰线：奶油框是一圈缝线（虚线），浅色框是一串小珍珠点；
    照片边上一道同色细线（把照片和框分开）。装饰线 = 一根粗虚线垫底、上面再盖一道稍细的实色带，剩下一圈细虚线（单根曲线的画法，不用两条轮廓夹）"""
    g = lambda col, wd, more='': '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s/>' % (d, col, col, f(wd), more)
    o = g(SHC, 2 * (bw + lw), ' opacity=".10" transform="translate(.3 .45)"') + g(line, 2 * (bw + lw)) + g(band, 2 * bw)
    st = lambda col, wd, more='': '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"%s/>' % (d, col, f(wd), more)
    if band == CR_B:          # 奶油框：一圈缝线（色带中间偏外）
        r_ = bw * .58
        o += st(line, 2 * r_ + .16, ' stroke-dasharray=".55 .42"') + st(band, 2 * r_ - .16)
    else:                     # 浅色框：一串白色小珍珠
        o += pearl_ring(d, bw * .58, band, line)
    o += st(line, .26)          # 照片边上一道细线（一半在洞里、会被挖掉，露出 0.13）
    return o

_PEARL = {}
def offset_points(d, r_, spacing, res=20.0):
    """沿洞的外形往外 r_ mm 的一圈上、每隔 spacing mm 取一个点（把形状渲染成位图 → 距离场取等值线 → 按弧长等距取点）。结果缓存"""
    key = (d, r_, spacing)
    if key in _PEARL: return _PEARL[key]
    import hashlib
    cp = os.path.join(P.CACHE, '_pearl_%s.json' % hashlib.md5(repr(key).encode()).hexdigest()[:12])
    if os.path.exists(cp): _PEARL[key] = json.load(open(cp)); return _PEARL[key]
    Wp, Hp = int(W * res), int(H * res); tmp = os.path.join(P.CACHE, '_pearl_tmp.png')
    K.render_svg('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %s %s"><rect width="100%%" height="100%%" fill="#fff"/><path d="%s" fill="#000"/></svg>' % (Wp, Hp, f(W), f(H), d), tmp, Wp, Hp, P.CACHE)
    m = (np.asarray(Image.open(tmp).convert('L')) < 128).astype(np.uint8)
    dist = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    ring = (dist <= r_ * res).astype(np.uint8)
    cs, _ = cv2.findContours(ring, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)[:, 0, :].astype(float)
    seg = np.hypot(*np.diff(np.vstack([c, c[:1]]), axis=0).T); cum = np.r_[0, np.cumsum(seg)]; L = cum[-1]
    n = max(4, int(round(L / (spacing * res)))); pts = []
    for t in np.arange(n) * L / n:
        i = np.searchsorted(cum, t) - 1; i = max(0, min(i, len(c) - 1)); u = (t - cum[i]) / max(seg[i], 1e-9); j = (i + 1) % len(c)
        pts.append(((c[i][0] + (c[j][0] - c[i][0]) * u) / res, (c[i][1] + (c[j][1] - c[i][1]) * u) / res))
    _PEARL[key] = pts; json.dump(pts, open(cp, 'w')); return pts

def pearl_ring(d, r_, band, line):
    """浅色框色带里的一串小珍珠：洞外 r_ 处一圈小白点（细线外描一圈同色系浅边）"""
    return ''.join('<circle cx="%s" cy="%s" r=".21" fill="#ffffff" stroke="%s" stroke-width=".07"/>' % (f(x), f(y), line) for x, y in offset_points(d, r_, 1.2))

def plaque(cx, cy, w, h, text='HAPPY BIRTHDAY', size=1.8, pegs=True):
    """挂牌（芙宁娜顶上的 Dream Journey 牌子）：上沿微微拱起的圆角牌，绿底、里面一道浅色细线，一行浅色大写字，两侧小闪光；底下两颗小钉"""
    a, b, c, e = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2; r = h * .32; bump = h * .16
    d = ('M%s,%s Q%s,%s %s,%s Q%s,%s %s,%s Q%s,%s %s,%s V%s Q%s,%s %s,%s H%s Q%s,%s %s,%s Z'
         % (f(a), f(b + r), f(a), f(b), f(a + r), f(b), f(cx), f(b - 2 * bump), f(c - r), f(b), f(c), f(b), f(c), f(b + r), f(e - r), f(c), f(e), f(c - r), f(e), f(a + r), f(a), f(e), f(a), f(e - r)))
    shape = '<path d="%s"/>' % d
    inner = '<path d="%s" fill="none" stroke="%s" stroke-width="%s" transform="translate(%s %s) scale(%s %s) translate(%s %s)" opacity=".85"/>' % (
        d, HALO, f(ORN / .9), f(cx), f(cy), f((w - 1.3) / w), f((h - 1.1) / h), f(-cx), f(-cy))
    sig, box = M3.T(text, size, HALO, 800, .16, cx=cx, cy=cy + .05)
    sparks = ''.join(Q.sparkle(cx + sx * ((box[2] - box[0]) / 2 + 1.6), cy + .05, h * .13, HALO) for sx in (-1, 1))
    pegs_on = pegs; pegs = ''.join(sticker('<rect x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (f(cx + sx * w * .3 - .45), f(e - .2), f(.9), f(1.4), f(.45)), HALO, lw=.2, hw=0, shadow=False) for sx in (-1, 1))
    return (pegs if pegs_on else '') + sticker(shape, '#8cc21c', inner + sig + sparks)

def plaque2(cx, cy, w, h, text='HAPPY BIRTHDAY', size=1.6):
    """挂牌第二版（10-20 用户批注"再优化一下这个小组件"）：四角内凹的票签形（和第四格、背面面板同一个语言），绿底；
    里面一道奶油缝线（同样四角内凹）、中间一条浅一档的字带；奶油色大写字距拉开，两侧米金四角星；上沿两角各一个小金属扣，两根虚线绳从纸外吊下来扣住它"""
    q = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2); r = h * .26
    d = Q.ticket(q, r)
    qi = (q[0] + .55, q[1] + .5, q[2] - .55, q[3] - .5); di = Q.ticket(qi, r * .8)
    inner = '<path d="%s" fill="none" stroke="%s" stroke-width=".16" stroke-dasharray=".5 .36"/>' % (di, CR_B)
    band = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#94c62a"/>' % (f(q[0] + 1.6), f(cy - h * .23), f(w - 3.2), f(h * .46), f(h * .23))
    t, box = M3.T(text, size, '#fdfbe6', 800, .2, cx=cx, cy=cy + .04)
    tw = (box[2] - box[0]) / 2
    stars = ''.join(Q.sparkle(cx + sx * (tw + 1.2), cy + .04, .6, '#f3e3a0') for sx in (-1, 1))
    rings = ''.join('<circle cx="%s" cy="%s" r=".42" fill="none" stroke="#d8c27a" stroke-width=".22"/>' % (f(cx + sx * (w / 2 - 2.2)), f(q[1] - .05)) for sx in (-1, 1))
    ropes = ''.join('<path d="M%s,-1 V%s" stroke="#b8db5c" stroke-width="%s" stroke-dasharray=".7 .55"/>' % (f(cx + sx * (w / 2 - 2.2)), f(q[1] - .45), f(ORN)) for sx in (-1, 1))
    return ropes, sticker('<path d="%s"/>' % d, '#76ad12', band + inner + t + stars, lw=.24, hw=.75) + rings          # (吊绳, 牌子)：吊绳伸到纸外，单独登记成底

def washi(cx, cy, w, h, rot, col='#fbf0b8', pat='#ead68a', op=.9):
    """一截纸胶带（10-20 用户批注第一格右上角那条"不知道是什么的东西" → 换成一眼认得出的纸胶带）：半透明奶黄、两头锯齿撕口、
    上面印一排小圆点和两道细线，压住照片一角；很淡的影子"""
    n = max(4, int(round(h / .55))); zz = lambda x, sgn: ['%s,%s' % (f(x + sgn * (.28 if i % 2 else 0)), f(-h / 2 + h * i / n)) for i in range(n + 1)]
    d = 'M' + ' L'.join(zz(-w / 2, -1) + zz(w / 2, 1)[::-1]) + 'Z'
    cid = 'wsh%d' % (abs(hash((cx, cy, w, h, rot))) % 10 ** 6)
    dots = ''.join('<circle cx="%s" cy="0" r=".24" fill="%s"/>' % (f(-w / 2 + .9 + i * 1.15), pat) for i in range(int((w - 1.2) / 1.15) + 1))
    lines = ''.join('<path d="M%s,%s H%s" stroke="%s" stroke-width=".12"/>' % (f(-w / 2), f(y), f(w / 2), pat) for y in (-h * .32, h * .32))
    return ('<g transform="translate(%s %s) rotate(%s)"><path d="%s" fill="%s" opacity="%s" transform="translate(%s %s)"/>' % (f(cx), f(cy), f(rot), d, SHC, f(SHO * .8), f(SHD[0] * .6), f(SHD[1] * .6))
            + '<clipPath id="%s"><path d="%s"/></clipPath><g opacity="%s"><path d="%s" fill="%s"/><g clip-path="url(#%s)">%s%s</g></g></g>' % (cid, d, f(op), d, col, cid, dots, lines))

def sash(q, t0, t1, s0, s1, over=1.6):
    """斜压过第一格右上角的纸带：从上沿 t0..t1 斜到右沿 s0..s1，伸出右沿的那一截往后折（深一点的三角）"""
    a, b, c, e = q; w, h = c - a, e - b
    A, B = (a + w * t0, b - over), (a + w * t1, b - over); C_, D = (c + over, b + h * s0), (c + over, b + h * s1)
    d = 'M%s,%s L%s,%s L%s,%s L%s,%s Z' % (f(A[0]), f(A[1]), f(B[0]), f(B[1]), f(D[0]), f(D[1]), f(C_[0]), f(C_[1]))
    fold = '<path d="M%s,%s L%s,%s L%s,%s Z" fill="%s"/>' % (f(c + over), f(b + h * s0), f(c + over), f(b + h * s1), f(c + over - .9), f(b + h * (s0 + s1) / 2 + .6), CR_L)
    return ('<path d="%s" fill="%s" opacity="%s" transform="translate(%s %s)"/>' % (d, SHC, SHO, f(SHD[0]), f(SHD[1]))
            + '<path d="%s" fill="%s" stroke="%s" stroke-width=".18" stroke-linejoin="round"/>' % (d, CR_B, CR_L) + fold
            + '<path d="M%s,%s L%s,%s" stroke="%s" stroke-width=".2" stroke-dasharray=".6 .5" opacity=".9"/>' % (f(A[0] + (B[0] - A[0]) * .5), f(A[1] + 1.0), f(D[0] + (C_[0] - D[0]) * .5 - .6), f(D[1] + (C_[1] - D[1]) * .5), CR_L))

def papers(x, y, w, h):
    """两张从框后面露出来的纸（芙宁娜第四格左边）：歪着叠在一起，上面几道细线"""
    o = []
    for dx, dy, rot, col in ((0, 0, -9, '#fbfdf3'), (1.4, 2.2, 5, '#ffffff')):
        cx, cy = x + dx + w / 2, y + dy + h / 2
        lines = ''.join('<path d="M%s,%s H%s" stroke="#d6e9a6" stroke-width=".18"/>' % (f(x + dx + 1.2), f(y + dy + 2.0 + i * 1.6), f(x + dx + w - 1.2)) for i in range(int((h - 3) / 1.6)))
        o.append('<g transform="rotate(%s %s %s)"><rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity="%s" transform="translate(%s %s)"/><rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width=".18"/>%s</g>'
                 % (f(rot), f(cx), f(cy), f(x + dx), f(y + dy), f(w), f(h), SHC, SHO, f(SHD[0]), f(SHD[1]), f(x + dx), f(y + dy), f(w), f(h), col, '#c6df86', lines))
    return ''.join(o)

def cloud_bank(x0, x1, y, n, amp, fill, line=None):
    """一排扇贝云边（底部的云带）：上沿是 n 个圆鼓包，下面一直铺到纸外"""
    step = (x1 - x0) / n; d = 'M%s,%s' % (f(x0), f(y + amp))
    for i in range(n):
        d += ' A%s,%s 0 0 1 %s,%s' % (f(step * .62), f(step * .62), f(x0 + (i + 1) * step), f(y + amp))
    d += ' V%s H%s Z' % (f(H + 2), f(x0))
    return '<path d="%s" fill="%s"%s/>' % (d, fill, ' stroke="%s" stroke-width="%s"' % (line, f(ORN)) if line else '')

Q_ON = True          # 10-21 用户："相框底图把 Q 版贴纸去掉吧，或者出一个无贴纸的版本并存" → --no-q 出不带 Q 版表情的底图（Q 版在交付包的贴纸里单独给）
def peek_sill(F, name, which, q, bw, h, side, dx=1.0):
    """Q 版趴在窗沿上（芙宁娜第三格那样）：整只贴纸压在照片和框上面，平切口正好落在下框的外沿"""
    if not Q_ON: return
    a, b, c, e = q; arr = CC.raster(P.EMO[which]); k = h / arr.shape[0]; w = arr.shape[1] * k
    x = a + dx if side == 'l' else c - dx - w; bottom = e + bw + .18
    svg, _ = PD.raster_sticker('S3_%s' % name, arr, k, x, bottom - h, ring=HW, line=LW, sh=SHD, op=SHO)
    F.add(svg.replace(PD.EDGE_C, OUT), name, 'obj', allow={'照片条'})

# ============================================================================================
# 照片条
# ============================================================================================
HOLE_W, HOLE_H, GAP, TOP = 471, 330, 46, 136          # px
def holes():
    xs = round(321.5 - HOLE_W / 2)
    R = [Slot(*r, order=i + 1) for i, r in enumerate(P.strip_rects())]          # 拍摄框（照 PSD）
    q = []
    for i in range(4):
        y0 = TOP + i * (HOLE_H + GAP); q.append((mm(xs), mm(y0), mm(xs + HOLE_W), mm(y0 + HOLE_H)))
        a, b, c, e = R[i].mm; assert q[-1][0] >= a - 1e-6 and q[-1][2] <= c + 1e-6 and q[-1][1] >= b - 1e-6 and q[-1][3] <= e + 1e-6, ('洞出了拍摄框', i, q[-1], R[i].mm)
    return R, q

def strip_left(F):
    R, q = holes()
    shapes = [Q.rounded(q[0], 1.6), Q.puffy(q[1]), Q.rounded(q[2], 1.6), notched(q[3], 2.4, .8)]
    for s, d in zip(R, shapes): s.shape = d
    BW = [1.15, 1.25, 1.15, 1.25]; RIM = [(CR_B, CR_L), (LT_B, LT_L), (CR_B, CR_L), (LT_B, LT_L)]
    # 底：上浅下深的浅黄绿 + 很淡的葫芦菱格；顶上两根虚线吊着两颗星
    F.add('<linearGradient id="lbg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="%s"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (f(H), BG_T, BG_B)
          + '<clipPath id="lh"><rect x="-1" y="-1" width="%s" height="%s"/></clipPath><g clip-path="url(#lh)"><rect x="-1" y="-1" width="%s" height="%s" fill="url(#lbg)"/><path d="%s" fill="#ffffff" opacity=".22"/></g>'
          % (f(CUT + 1), f(H + 2), f(CUT + 1), f(H + 2), K.pattern(-2, -8, CUT + 2, H + 2, 7.0, cx=AX_L)))
    for x, y1 in ((8.1, 7.6), (43.4, 7.4)):
        F.add('<path d="M%s,-1 V%s" stroke="%s" stroke-width="%s" stroke-dasharray=".7 .55"/>' % (f(x), f(y1 - 1.6), '#b8db5c', f(ORN)))
    # 底部两层云带 + 一行小字（居中在照片中线上）
    F.add(cloud_bank(-2, CUT, BANK_V - 3.6, 7, 1.2, '#e3f1bd') + cloud_bank(-6, CUT + 2, BANK_V - 1.2, 9, 1.2, '#f4fae2', '#c6df86'))          # 扇贝凹处在 BANK_V，凸起离第四格下框约 1 mm
    F.add(footer(AX_L, FOOT_Y)[0], '落款', 'text')          # 和背面同一组落款、同一高度
    # 第五版去掉了第四格左边露出来的两张纸和连过去的虚线：纸露出来的部分离纸边只有 2.75–6 mm，整块在"四周 5 mm 可能被裁"的范围里
    # 窗框
    F.add(''.join(frame_rim(d, *RIM[i], BW[i]) for i, d in enumerate(shapes)), '照片条', 'obj')
    F.top = True
    # 第一格：顶上挂牌坐在框上；右上斜压一条奶油纸带；左边托腮的她趴在下框沿上
    rp_, pl_ = plaque2(AX_L, q[0][1] - 2.2, 24.0, 4.0, size=1.5); F.add(rp_); F.add(pl_, '挂牌', 'obj', allow={'照片条', '纸带'})          # 第二版挂牌（10-20 批注）          # 坐在第一格的上框上：白晕上沿离纸边 ≥ 5.5 mm（合作自拍机品牌说四周 5 mm 可能被裁；原来 4.3 mm 伸进去了）
    F.add(washi(q[0][2] - .9, q[0][1] + 2.8, 10.0, 3.4, 40), '纸带', 'obj', allow={'照片条', '挂牌'})          # 纸胶带斜压第一格右上角
    peek_sill(F, '托腮', '托腮', q[0], BW[0], 19.0, 'l', dx=1.4)
    F.add(star(8.1, 7.8, 3.0, GOLD_F, 8), '吊星左', 'deco'); F.add(star(43.4, 7.6, 2.4, HALO, -12, out=OUT), '吊星右', 'deco')          # 离纸边 ≥ 6 mm
    # 第二格（云）：左上一颗大星，右上暖黄气球，右下卷曲彩带 + 小星
    F.add(star(q[1][0] + 2.4, q[1][1] + 1.8, 5.2, GOLD_F, -10), '大星', 'obj', allow={'照片条'})
    F.add(balloon(q[1][2] - 2.0, q[1][1] + 2.6, 2.7, GOLD_F, 10, 5.4), '气球一', 'obj', allow={'照片条'})
    F.add(streamer(q[1][2] - 7.8, q[1][3] - 1.4, .62, LIME_F, -8), '彩带', 'obj', allow={'照片条'})
    F.add(star(q[1][2] - 1.8, q[1][3] - 6.4, 2.4, GOLD_F, 12), '小星一', 'deco', allow={'照片条'})
    # 第三格：左上沿弧排 NAHIDA（后面一只浅绿气球），右边抱心的她趴在下框沿上
    # 第五版去掉了沿弧排的 NAHIDA（用户：不和谐）；左上角换成一小段带花的藤勾在框角上（和背面花园舞台同一套花）
    x0, y0 = q[2][0], q[2][1]
    F.add(vine([(x0 + .5, y0 + 9.0), (x0 + .3, y0 + 4.0), (x0 + .4, y0 + .2), (x0 + 3.6, y0 - 1.6), (x0 + 8.6, y0 - .9), (x0 + 12.0, y0 - 1.8)],
               leaves=[(.1, 1.4, 1), (.24, 1.3, 1), (.55, 1.4, 1), (.78, 1.3, -1), (.95, 1.1, 1)], flowers=[(.36, 1.25, '蓝'), (.66, .95, '白'), (.99, .8, '黄')]), '花藤', 'obj', allow={'照片条'})
    peek_sill(F, '抱心', '抱心', q[2], BW[2], 18.4, 'r', dx=1.4)
    # 第四格：左下两颗点点爱心，右上一颗小星
    F.add(puffy_hearts(q[3][0] + 3.0, q[3][3] - 3.2, 5.2, -4), '爱心', 'obj', allow={'照片条'})
    F.add(star(q[3][2] - .6, q[3][1] + 2.0, 2.6, HALO, 10, out=OUT), '小星二', 'deco', allow={'照片条'})
    F.top = False
    return R


# ============================================================================================
# 背面（右半边，裁开就是一张卡）：照芙宁娜背面的五层，结构对称于 AX_R
# ============================================================================================
def mirror(svg, ax):
    return '<g transform="translate(%s 0) scale(-1 1) translate(%s 0)">%s</g>' % (f(ax), f(-ax), svg)

def scroll_curl(x, y, s, col, lw=ORN):
    """一笔卷草（顶饰两边用）：从 (x, y) 往右伸出去再卷一个小圈"""
    d = 'M0,0 C1.4,-.2 2.6,-1.0 3.4,-1.0 C4.4,-1.0 4.6,.2 3.8,.4 C3.2,.55 3.0,-.2 3.5,-.35'
    return '<path d="%s" transform="translate(%s %s) scale(%s)" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (d, f(x), f(y), f(s), col, f(lw / s))

def crest(cx, cy, s):
    """拱窗顶饰（芙宁娜窗顶那个）：中间一枚圆章（浅底、绿边），里面四叶印——四叶印外接宽只有圆直径的 56%，四个尖到圆边留够空；两边对称卷草、尖端一颗小亮点"""
    r = s * .5; leaf, _ = CC.inline_svg(FLAT + '四叶印/四叶印（宽瓣，矢量）.svg', cx, cy, 2 * r * .56, colour=OUT)
    med = sticker('<circle cx="%s" cy="%s" r="%s"/>' % (f(cx), f(cy), f(r)), HALO, leaf, lw=.25, hw=.5)
    curls = ''.join(scroll_curl(cx + r + .5, cy + .2, s * .32, HALO, .3) + mirror(scroll_curl(cx + r + .5, cy + .2, s * .32, HALO, .3), cx) for _ in (0,))
    tip = '<circle cx="%s" cy="%s" r=".35" fill="%s"/>' % (f(cx), f(cy - r - 1.0), HALO)
    return curls + med + tip

def stage_window(cx, top, bottom, half):
    """拱窗外形：上沿中间微微拱起、两肩圆角，直边下来，下面小圆角"""
    a, c = cx - half, cx + half; sh = 4.4; rise = 3.0
    return ('M%s,%s V%s Q%s,%s %s,%s Q%s,%s %s,%s Q%s,%s %s,%s Q%s,%s %s,%s V%s Q%s,%s %s,%s H%s Q%s,%s %s,%s Z'
            % tuple(f(v) for v in (a, bottom - 1.6, top + sh, a, top, a + sh, top, cx - half * .45, top, cx, top - rise, cx + half * .45, top, c - sh, top, c, top, c, top + sh,
                                   bottom - 1.6, c, bottom, c - 1.6, bottom, a + 1.6, a, bottom, a, bottom - 1.6)))

def shrink(d, cx, cy, kx, ky):
    return '<path d="%s" transform="translate(%s %s) scale(%s %s) translate(%s %s)"/>' % (d, f(cx), f(cy), f(kx), f(ky), f(-cx), f(-cy))

def curtain(x0, y0, x1, y1, side, fill=LIME_F, line='#9cc93a', tie='rope'):
    """一边幕帘（浅绿布，一道深一点的褶）+ 奶油色绳子系在中间偏下；tie='bow' 改成浅黄发带的蝴蝶结（花园舞台）"""
    tie_y = tie_at = y0 + (y1 - y0) * .58; out = x0 if side == 'l' else x1; inn = x1 if side == 'l' else x0; mid = (x0 + x1) / 2; tie_mode = tie; tie = tie_at
    d = 'M%s,%s L%s,%s Q%s,%s %s,%s Q%s,%s %s,%s L%s,%s Z' % (f(out), f(y0), f(inn), f(y0), f(inn + (out - inn) * .15), f(tie - 8), f(mid + (out - mid) * .2), f(tie),
                                                              f(inn + (out - inn) * .25), f(tie + 9), f(inn + (out - inn) * .1), f(y1), f(out), f(y1))
    fold = '<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#9cc93a" stroke-width=".3" opacity=".8"/>' % (f(out + (inn - out) * .45), f(y0), f(out + (inn - out) * .4), f(tie - 4), f(mid + (out - mid) * .25), f(tie))
    rope = ''.join('<ellipse cx="%s" cy="%s" rx=".55" ry=".32" fill="%s" stroke="%s" stroke-width=".14" transform="rotate(-35 %s %s)"/>' % (
        f(out + (mid - out) * t), f(tie), CR_B, CR_L, f(out + (mid - out) * t), f(tie)) for t in [i / 7 for i in range(8)])
    if tie_mode == 'none':          # 第六版：薄纱帘，不系蝴蝶结（装饰收少）
        return '<path d="%s" fill="%s" stroke="%s" stroke-width=".2"/>' % (d, fill, line) + fold.replace('#9cc93a', line)
    if tie_mode == 'bow':
        hem = '<path d="M%s,%s Q%s,%s %s,%s Q%s,%s %s,%s" fill="none" stroke="#ffffff" stroke-width=".35" opacity=".9" transform="translate(%s 0)"/>' % (
            f(inn), f(y0), f(inn + (out - inn) * .15), f(tie_y - 8), f(mid + (out - mid) * .2), f(tie_y), f(inn + (out - inn) * .25), f(tie_y + 9), f(inn + (out - inn) * .1), f(y1), f(.45 if side == 'l' else -.45))
        return '<path d="%s" fill="%s" stroke="%s" stroke-width=".22"/>' % (d, fill, line) + fold.replace('#9cc93a', line) + hem + bow(mid + (out - mid) * .2, tie_y, 1.35, 0, True)
    return '<path d="%s" fill="%s" stroke="%s" stroke-width=".22"/>' % (d, fill, line) + fold + rope

# ---- 舞台窗第二版（10-20 用户批注：帷幔要再优化；背景怪怪的，旁边的帘子不直观、看不出是什么）-------------------------
STAGE_SKY, STAGE_CLOUD = '#e7f4d3', '#fbfdf2'
def stage_backdrop(cx, top, bottom, half):
    """窗里的背景：一片很浅的薄荷绿天空（平涂），下半截一排白色的圆鼓鼓云朵（两层，后面一层浅一点），几颗小闪光。
    原来是奶油底 + 点点 + 一团白光：和奶油色帘子糊成一片，看不出是什么地方"""
    o = ['<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(cx - half - 1), f(top - 5), f(2 * half + 2), f(bottom - top + 10), STAGE_SKY)]
    for yb, r0, col, op, ph in ((bottom - 15.5, 3.6, '#f3f9e4', 1, 0), (bottom - 11.0, 4.4, STAGE_CLOUD, 1, 1.9)):
        xs = np.arange(cx - half - 3 + ph, cx + half + 5, r0 * 1.55); d = 'M%s,%s' % (f(cx - half - 2), f(bottom + 4))
        d += ''.join(' L%s,%s A%s,%s 0 0 1 %s,%s' % (f(x), f(yb - (i % 2) * .9), f(r0), f(r0), f(x + r0 * 1.55), f(yb - ((i + 1) % 2) * .9)) for i, x in enumerate(xs))
        d += ' L%s,%s Z' % (f(cx + half + 3), f(bottom + 4))
        o.append('<path d="%s" fill="%s" opacity="%s"/>' % (d, col, f(op)))
    for x, y, r in ((cx - half * .62, top + 13, .55), (cx + half * .7, top + 18, .45), (cx - half * .3, top + 26, .35), (cx + half * .45, top + 30, .5)):
        o.append(Q.sparkle(x, y, r, '#ffffff'))
    return ''.join(o)

def drape(x_out, top, bottom, side, w_top, fill, line, tie_col, tie_t=.56):
    """一边幕帘（像真的布）：从帷幔下面垂下来、在 tie_t 高处被一根丝带束住往外收，下面再散开到底；
    布上顺着形状的几道褶线（上段往束口收拢、下段从束口散开），下摆是几个小波浪；束口一圈红丝带 + 小蝴蝶结。
    side='l' 左边（往右是窗里），x_out 是贴着窗框的那一边"""
    sg = 1 if side == 'l' else -1; X = lambda u: x_out + sg * u
    yt = top + (bottom - top) * tie_t; w_tie, w_bot = w_top * .34, w_top * .78
    inner = [(X(w_top), top), (X(w_top * .92), top + (yt - top) * .35), (X(w_top * .62), top + (yt - top) * .75), (X(w_tie), yt),
             (X(w_tie * 1.3), yt + (bottom - yt) * .35), (X(w_bot * .92), yt + (bottom - yt) * .78), (X(w_bot), bottom)]
    n = 3; hem = []
    for i in range(n, 0, -1):          # 下摆小波浪（从里往外）
        u0, u1 = w_bot * i / n, w_bot * (i - 1) / n
        hem.append((X((u0 + u1) / 2), bottom + .9)); hem.append((X(u1), bottom))
    path = 'M%s,%s L%s,%s ' % (f(X(0)), f(top), f(inner[0][0]), f(inner[0][1])) + _cr(inner)[_cr(inner).index(' C'):] 
    path += ''.join(' Q%s,%s %s,%s' % (f(hem[i][0]), f(hem[i][1]), f(hem[i + 1][0]), f(hem[i + 1][1])) for i in range(0, len(hem) - 1, 2)) + ' Z'
    folds = []
    for k_ in (.3, .55, .78):
        p1 = (X(w_top * k_), top + .2); p2 = (X(w_tie * k_ * 1.1), yt); p3 = (X(w_bot * (k_ * .9 + .05)), bottom - .2)
        folds.append('<path d="M%s,%s Q%s,%s %s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".2" stroke-linecap="round" opacity=".85"/>' % (
            f(p1[0]), f(p1[1]), f(X(w_top * k_ * .9)), f(top + (yt - top) * .6), f(p2[0]), f(p2[1]), f(X(w_bot * k_ * .8)), f(yt + (bottom - yt) * .5), f(p3[0]), f(p3[1]), line))
    hl = '<path d="%s" fill="none" stroke="#ffffff" stroke-width=".35" stroke-linecap="round" opacity=".8"/>' % ('M%s,%s Q%s,%s %s,%s' % (f(X(w_top * .86)), f(top + 2), f(X(w_top * .7)), f(top + (yt - top) * .55), f(X(w_tie * 1.05)), f(yt - 1.2)))
    tie = ('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".9" stroke-linecap="round"/>' % (f(X(-.2)), f(yt - .2), f(X(w_tie * .5)), f(yt + .5), f(X(w_tie + .4)), f(yt - .1), tie_col)
           + bow(X(w_tie + .5), yt + .1, 1.0, 0, True))
    body = '<path d="%s" fill="%s" stroke="%s" stroke-width=".22" stroke-linejoin="round"/>' % (path, fill, line)
    return body + ''.join(folds) + hl + tie

def swag_valance(cx, half, top, n=3, depth=4.4, fill='#dcefa8', edge='#f4f9dc', line='#a9cf5a'):
    """顶上的垂花帷幔：一根奶油横杆下面挂 n 段弧形的布（每段中间垂得最低，里面两道顺着弧的褶线、下沿一道浅色滚边），
    段与段相接的地方各挂一个小穗子。原来是两层扇贝边，像一排牙齿，看不出是帷幔"""
    a, c = cx - half - 1, cx + half + 1; step = (c - a) / n; o = []
    for i in range(n):
        x0, x1 = a + i * step, a + (i + 1) * step; xm = (x0 + x1) / 2
        d = 'M%s,%s L%s,%s Q%s,%s %s,%s Q%s,%s %s,%s Z' % (f(x0 - .3), f(top), f(x1 + .3), f(top), f(x1 - step * .12), f(top + depth * .9), f(xm), f(top + depth), f(x0 + step * .12), f(top + depth * .9), f(x0 - .3), f(top))
        o.append('<path d="%s" fill="%s" stroke="%s" stroke-width=".22" stroke-linejoin="round"/>' % (d, fill, line))
        for k_, op in ((.45, .9), (.72, .9)):
            o.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".18" opacity="%s"/>' % (f(x0 + step * .1), f(top + .3), f(xm), f(top + depth * k_ * 1.25), f(x1 - step * .1), f(top + .3), line, f(op)))
        o.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".55" stroke-linecap="round"/>' % (f(x0 + step * .06), f(top + depth * .52), f(xm), f(top + depth * 1.42), f(x1 - step * .06), f(top + depth * .52), edge))
    o.append('<rect x="%s" y="%s" width="%s" height="1.0" rx=".5" fill="%s" stroke="%s" stroke-width=".18"/>' % (f(a), f(top - .7), f(c - a), CR_B, CR_L))
    for i in range(1, n):          # 穗子
        x = a + i * step
        o.append('<circle cx="%s" cy="%s" r=".55" fill="%s" stroke="%s" stroke-width=".16"/>' % (f(x), f(top + .5), CR_B, '#c9a24a')
                 + '<path d="M%s,%s L%s,%s L%s,%s Z" fill="%s" stroke="%s" stroke-width=".14" stroke-linejoin="round"/>' % (f(x - .45), f(top + 1.0), f(x + .45), f(top + 1.0), f(x), f(top + 3.2), '#f2d27a', '#c9a24a'))
    return ''.join(o)

def title_plate(cx, cy, w, h, R=5.0, pitch=3.3, bump=.62, n=None):
    """标题底板：圆角矩形四周一圈均匀的扇贝花边（她裙摆那种，和窗里帷幔、底部云边一个语言）；上下左右都对称、一样宽。
    10-20 用户批注：原来的云形底板上面比下面大（上沿两角的瓣伸出侧边 3 mm）、右边一长段竖直的直边，看着不舒服 → 改成这个。
    w, h 是花边凹处那圈圆角矩形的宽高；扇贝数取偶数，从顶上正中一个鼓包开始，左右、上下都镜像对称。返回 path 的 d"""
    a, b, c, e = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    segs = [('l', (cx, b), (c - R, b)), ('a', (c - R, b + R), -90), ('l', (c, b + R), (c, e - R)), ('a', (c - R, e - R), 0),
            ('l', (c - R, e), (a + R, e)), ('a', (a + R, e - R), 90), ('l', (a, e - R), (a, b + R)), ('a', (a + R, b + R), 180), ('l', (a + R, b), (cx, b))]
    lens = [math.hypot(q[2][0] - q[1][0], q[2][1] - q[1][1]) if q[0] == 'l' else math.pi * R / 2 for q in segs]; P_ = sum(lens)
    def at(s_):
        for q, L in zip(segs, lens):
            if s_ <= L + 1e-9:
                if q[0] == 'l': t = s_ / L; return q[1][0] + (q[2][0] - q[1][0]) * t, q[1][1] + (q[2][1] - q[1][1]) * t
                ang = math.radians(q[2] + 90 * s_ / L); return q[1][0] + R * math.cos(ang), q[1][1] + R * math.sin(ang)
            s_ -= L
        return segs[-1][2]
    N = n or int(round(P_ / pitch / 2)) * 2; p = P_ / N
    pts = [at((i + .5) * p) for i in range(N)]
    d = 'M%s,%s' % (f(pts[0][0]), f(pts[0][1]))
    for i in range(N):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % N]; ch = math.hypot(x1 - x0, y1 - y0); r_ = (ch * ch / 4 + bump * bump) / (2 * bump)          # 弦长 ch、鼓出去 bump 的圆弧
        d += ' A%s,%s 0 0 1 %s,%s' % (f(r_), f(r_), f(x1), f(y1))
    return d + ' Z', N

# ---- 标题底板的几种外形（10-20 用户："这个形状似乎有点死板，有更多选择吗"）-------------------------------------
PLATE = 'E'          # E 用户 10-20 选的（e_title.py）/ scallop 一圈小扇贝 / cartouche 卡托什（芙宁娜那种：上沿两个大鼓肩、正中小凹口，侧边小鼓包）/ arch 拱顶 / puffy 和照片条第二格同款的大瓣云 / sticker 沿字外扩的贴纸模切边 / layered 两层错位叠贴

def _bez_pts(pts, closed=True, tension=.5, n=10):
    """过点的 Catmull-Rom 曲线 → (path d, 采样后的密集折线)"""
    N = len(pts); d = 'M%s,%s' % (f(pts[0][0]), f(pts[0][1])); dense = []
    for i in range(N if closed else N - 1):
        p0, p1, p2, p3 = pts[(i - 1) % N], pts[i], pts[(i + 1) % N], pts[(i + 2) % N]
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3); c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        d += ' C%s,%s %s,%s %s,%s' % (f(c1[0]), f(c1[1]), f(c2[0]), f(c2[1]), f(p2[0]), f(p2[1]))
        for k in range(n):
            t = k / n; u = 1 - t
            dense.append((u ** 3 * p1[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p2[0], u ** 3 * p1[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p2[1]))
    return d + ' Z', dense

def _mask_to_d(m, x0, y0, S_, step=4):
    import cv2
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float64)[::step]
    return _bez_pts([(x / S_ + x0, y / S_ + y0) for x, y in cnt])[0]

def _offset(poly, dist, S_=40):
    """折线围成的形状往外（dist > 0）或往里（dist < 0）偏移 dist mm → path d"""
    import cv2
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; pad = abs(dist) + 2; x0, y0 = min(xs) - pad, min(ys) - pad
    m = np.zeros((int((max(ys) - y0 + pad) * S_), int((max(xs) - x0 + pad) * S_)), np.uint8)
    cv2.fillPoly(m, [np.array([[(x - x0) * S_, (y - y0) * S_] for x, y in poly], np.int32)], 1)
    k = int(round(abs(dist) * S_)) * 2 + 1; ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    m = cv2.dilate(m, ker) if dist > 0 else cv2.erode(m, ker)
    return _mask_to_d(m, x0, y0, S_)

def _mirror_pts(cx, b, half_pts):
    """右半边的点（dx, dy，从顶上正中顺时针到底下正中）镜像成整圈"""
    right = [(cx + dx, b + dy) for dx, dy in half_pts]
    left = [(cx - dx, b + dy) for dx, dy in reversed(half_pts[1:-1])]
    return right + left

def plate_variant(style, cx, b, e, half, content=''):
    """标题底板：返回 (外形 d, 里面金线 d, 垫在底板后面的东西)。b..e 是外形上下沿、half 是外形半宽（不含色带）"""
    h = e - b
    if style == 'cartouche':
        hp = [(x, y * h / 32) for x, y in [(0, 2.3), (3.2, 1.0), (8.4, 0), (13.4, 1.2), (16.6, 4.2), (half, 8.4), (half - .75, 11.8), (half, 16.6), (half - .2, 22.0), (half - 1.0, 27.0)]] + [(13.6, h - .6), (8.0, h), (0, h + .1)]
        d, poly = _bez_pts(_mirror_pts(cx, b, hp)); return d, _offset(poly, -1.2), ''
    if style == 'crown':          # 正中一个大瓣隆起（Codex 灵感图 A3 / B3）：两肩矮、中间高，侧边一个小鼓包
        hp = [(0, -.5), (3.4, 0), (5.8, 1.5), (7.2, 2.9), (10.4, 2.2), (14.2, 3.0), (16.8, 6.2), (half, 10.6), (half - .6, 14.6), (half, 19.0), (half - .3, 24.0), (16.0, 29.0), (11.0, h - .2), (0, h + .1)]
        d, poly = _bez_pts(_mirror_pts(cx, b, hp)); return d, _offset(poly, -1.2), ''
    if style == 'ogee':          # 尖顶拱（Codex 灵感图 B4）：正中一个软尖、两边洋葱拱下来接到两肩，侧边腰部往里收一下
        hp = [(0, -.6), (1.3, .6), (3.3, 2.5), (6.4, 3.1), (11.2, 2.2), (15.4, 3.4), (half, 7.8), (half - .35, 12.6), (half - 1.3, 16.0), (half - .2, 19.8), (half, 24.0), (16.2, 28.8), (12.0, h - .2), (0, h + .1)]
        d, poly = _bez_pts(_mirror_pts(cx, b, hp)); return d, _offset(poly, -1.2), ''
    if style == 'arch':
        hp = [(0, 0), (6.2, .45), (11.6, 2.3), (15.5, 5.8), (half - .2, 10.4), (half, 15.2), (half - .15, 21.5), (half - .7, 27.0), (14.6, h - 1.2), (9.0, h), (0, h + .2)]
        d, poly = _bez_pts(_mirror_pts(cx, b, hp)); return d, _offset(poly, -1.2), ''
    if style in ('puffy', 'layered'):
        a, c = cx - half, cx + half; w = 2 * half; cy = (b + e) / 2
        R1, R2, Rs = h * .27, h * .31, h * .25
        lobes = [(a + R1 + w * .05, b + R1, R1), (cx, b + R2, R2), (c - R1 - w * .05, b + R1, R1), (a + R1 + w * .05, e - R1, R1), (cx, e - R2, R2), (c - R1 - w * .05, e - R1, R1),
                 (a + Rs, cy - h * .16, Rs), (a + Rs, cy + h * .16, Rs), (c - Rs, cy - h * .16, Rs), (c - Rs, cy + h * .16, Rs)]
        if style == 'puffy':
            return Q.cloud_lobes((a, b, c, e), lobes, 1.2), Q.cloud_lobes((a, b, c, e), [(x, y, r - 1.2) for x, y, r in lobes], 1.2, tol=1.5), ''
        d, gd, _ = plate_variant('cartouche', cx, b + .6, e, half - .6)          # 前面一层：卡托什；后面一层：薄荷绿大瓣云，转 -5° 往左下错开
        back_d = Q.cloud_lobes((a, b, c, e), lobes, 1.2)
        under = '<g transform="rotate(-5 %s %s) translate(-1.1 1.3)"><path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/></g>' % (f(cx), f(cy), back_d, MINT_F, MINT_D, f(.5))
        return d, gd, under
    if style == 'sticker':          # 把字和金色小标渲染成蒙版，往外扩 2.2 mm、闭运算把字缝填上 → 贴纸的模切边；下面接一块圆角条垫着日期丝带
        import cv2
        S_ = 24; x0, y0 = cx - half - 3, b - 3; ww, hh_ = 2 * half + 6, h + 6
        blk = '<rect x="%s" y="%s" width="%s" height="%s" rx="4"/>' % (f(cx - 13), f(e - 10), f(26), f(9.6))
        svg, pw, ph = K.svg_doc('<g>%s</g><g fill="#000">%s</g>' % (content, blk), x0, y0, ww, hh_, S_ * 25.4, FONT_DEFS)
        tmp = os.path.join(P.CACHE, '_plate_mask_%d.png' % os.getpid()); K.render_svg(svg, tmp, pw, ph, P.CACHE)
        al = np.asarray(Image.open(tmp).convert('RGBA'))[..., 3] > 40; os.unlink(tmp)
        def grown(g, cl):
            k = int(round(g * S_)) * 2 + 1; m = cv2.dilate(al.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
            k2 = int(round(cl * S_)) * 2 + 1; return cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k2, k2)), borderType=cv2.BORDER_CONSTANT, borderValue=0)
        return _mask_to_d(grown(2.2, 2.6), x0, y0, S_), _mask_to_d(grown(1.0, 2.6), x0, y0, S_), ''
    raise ValueError(style)

def name_ribbon(cx, cy, text, size, band=OUT, tail='#86ba12', fold=SHC, ink=HALO):
    """名字丝带（芙宁娜标题下面「芙宁娜」那条）：中间一段 + 两头各一截往后折的燕尾（比中段低一点），折痕是小三角。先画右半边，左边镜像"""
    l, r, t_, b = M3.inkm(text, 700, .12); hw_ = ((r - l) * size + 3.2 * size) / 2; hh = ((b - t_) * size + 1.6 * size) / 2
    drop, tl, n = hh * .62, hh * 2.0, hh * .7
    x1, y0, y1 = cx + hw_, cy - hh, cy + hh
    tail_d = 'M%s,%s H%s L%s,%s L%s,%s H%s Z' % (f(x1 - n), f(y0 + drop), f(x1 + tl), f(x1 + tl - n * .8), f(cy + drop), f(x1 + tl), f(y1 + drop), f(x1 - n))
    fold_d = 'M%s,%s L%s,%s L%s,%s Z' % (f(x1), f(y1), f(x1 - n), f(y1 + drop), f(x1 - n), f(y1))
    half = '<path d="%s" fill="%s" stroke="%s" stroke-width=".2" stroke-linejoin="round"/><path d="%s" fill="%s"/>' % (tail_d, tail, OUT, fold_d, fold)
    body = '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" stroke="%s" stroke-width=".2"/>' % (f(cx - hw_), f(y0), f(2 * hw_), f(2 * hh), band, OUT)
    deco = '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".18" stroke-dasharray=".6 .45" opacity=".75"/>' % (f(cx - hw_ + .6), f(y0 + .55), f(2 * hw_ - 1.2), f(2 * hh - 1.1), ink)
    txt, _ = M3.T(text, size, ink, 700, .12, cx=cx, cy=cy)
    shadow = '<g opacity="%s" transform="translate(%s %s)" fill="%s">%s</g>' % (SHO, f(SHD[0]), f(SHD[1]), SHC, re.sub(r'(fill|stroke)="[^"]+"', '', half + mirror(half, cx) + body))
    return shadow + half + mirror(half, cx) + body + deco + txt

def gift(cx, cy, s, rot=0):
    """礼物盒（统一贴纸样式：浅绿盒身、深一档的盒盖、暖黄丝带和蝴蝶结；0.28 描边 + 白晕）"""
    w, hb, hl = s, s * .78, s * .26
    box = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (f(-w / 2), f(-hb / 2 + hl / 2), f(w), f(hb), f(s * .05))
    lid = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (f(-w * .56), f(-hb / 2 - hl / 2), f(w * 1.12), f(hl), f(s * .05))
    bow = '<path d="M0,%s C%s,%s %s,%s 0,%s C%s,%s %s,%s 0,%s Z"/>' % (f(-hb / 2 - hl / 2), f(-s * .5), f(-hb / 2 - hl * 2.1), f(-s * .08), f(-hb / 2 - hl * 2.3), f(-hb / 2 - hl / 2), f(s * .5), f(-hb / 2 - hl * 2.1), f(s * .08), f(-hb / 2 - hl * 2.3), f(-hb / 2 - hl / 2))
    rib = '<rect x="%s" y="%s" width="%s" height="%s"/>' % (f(-s * .09), f(-hb / 2 - hl / 2), f(s * .18), f(hb + hl))
    o = sticker(box + lid + bow, LIME_F)
    o += '<g fill="%s">%s</g><g fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round">%s%s</g>' % (LIME_D, lid, GOLD_F, OUT, f(2 * LW / 2), rib, bow)
    return tr(cx, cy, rot, 1, o)

def confetti(x, y, L, rot, col):
    """一片卷起来的彩带纸（平涂，无描边）"""
    return '<path d="M0,0 C%s,%s %s,%s %s,0 L%s,%s C%s,%s %s,%s 0,%s Z" transform="translate(%s %s) rotate(%s)" fill="%s"/>' % (
        f(L * .3), f(-L * .3), f(L * .7), f(L * .3), f(L), f(L), f(L * .32), f(L * .7), f(L * .62), f(L * .3), f(L * .02), f(L * .32), f(x), f(y), f(rot), col)


# ---- 花园舞台（第五版：舞台围绕「花裙」那张立牌展开——颜色和元素都从她身上取） -----------------------------------------
LAV_L, LAV_M, LAV_D = '#c9cdff', '#a3aaf6', '#6e71d6'        # 她头上 / 裙上那种蓝紫色大花（浅 / 中 / 深）
CREAM_F, YEL_F, YEL_D = '#fbf6d8', '#f8d966', '#d8b43a'       # 白色小花、黄色小花
RIB_F, RIB_D = '#fbf1b4', '#dcc672'                           # 浅黄发带
LEAF_F, LEAF_D = '#8cc63f', '#5f9a0b'                         # 叶子
MINT_F, MINT_D = '#d3ecd2', '#9fcfa9'                         # 她的薄纱飘带
ROSE_F, ROSE_D, ROSE_L = '#d9434f', '#9c2234', '#f39aa2'      # 玫瑰立牌：她头上的红玫瑰（主 / 深 / 高光）
DEN_F, DEN_D = '#bfe23f', '#6a9e10'                           # 飘浮那张（@主视觉画师）：她身边飘的草元素四叶花（黄绿 / 深绿边）

# 舞台主题（10-20：花裙那张还没拿到授权，按用不了来做 → 舞台跟着换上的立牌换主题；仍然是"元素和颜色都从她身上取"）
#   flower：顶饰和田字中心的大花；small：小花藤和草地上三种小花（原来的 蓝 / 白 / 黄 三个位置各画什么）；bow：蝴蝶结；curtain：两边的帘子
THEMES = {
    '花裙': dict(flower='lily', small={'蓝': 'lav', '白': 'white', '黄': 'yellow'}, bow=(RIB_F, RIB_D), curtain=(MINT_F, MINT_D)),
    '玫瑰': dict(flower='rose', small={'蓝': 'rose', '白': 'white', '黄': 'cherry'}, bow=(ROSE_F, ROSE_D), curtain=('#f8f2cc', '#d8cd8a')),          # 红玫瑰、护腿上的樱桃、领口红丝带、奶黄毛衣
    '提裙': dict(flower='clover', small={'蓝': 'clover', '白': 'white', '黄': 'yellow'}, bow=('#f6dc8a', '#c9a24a'), curtain=(MINT_F, MINT_D)),          # 发饰的绿金四叶、金色饰带、薄纱披风
    '飘浮': dict(flower='dendro', small={'蓝': 'dendro', '白': 'white', '黄': 'yellow'}, bow=('#f6dc8a', '#c9a24a'), curtain=(MINT_F, MINT_D)),          # 10-22 换的立绘：身边的草元素四叶花、衣服上的金饰边、薄纱披帛
}
TH = THEMES['花裙']
def set_theme(name): global TH; TH = THEMES.get(name, THEMES['花裙'])

def _cr(pts, tension=.5):
    """Catmull-Rom 过点平滑曲线 → 三次贝塞尔路径"""
    d = 'M%s,%s' % (f(pts[0][0]), f(pts[0][1]))
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        d += ' C%s,%s %s,%s %s,%s' % (f(c1[0]), f(c1[1]), f(c2[0]), f(c2[1]), f(p2[0]), f(p2[1]))
    return d

def petal_d(L, w):
    return 'M0,0 C%s,%s %s,%s 0,%s C%s,%s %s,%s 0,0 Z' % (f(w), f(-L * .3), f(w * .62), f(-L * .82), f(-L), f(-w * .62), f(-L * .82), f(-w), f(-L * .3))

def lily(cx, cy, r, rot=0, hw=.6):
    """她头上那朵蓝紫色六瓣大花：外三瓣浅、内三瓣中，瓣上一道白高光，中心深色 + 几根奶油色花蕊；深紫细边 + 白晕"""
    def petals(angles, fill, L, w):
        return ''.join('<path d="%s" transform="rotate(%s)" fill="%s"/>' % (petal_d(L, w), f(a), fill) for a in angles)
    outer, inner = [0, 120, 240], [60, 180, 300]
    shape = ''.join('<path d="%s" transform="rotate(%s)"/>' % (petal_d(r, r * .42), f(a)) for a in outer + inner)
    hi = ''.join('<path d="M0,%s Q%s,%s 0,%s" transform="rotate(%s)" fill="none" stroke="#ffffff" stroke-width="%s" stroke-linecap="round" opacity=".75"/>' % (f(-r * .28), f(r * .08), f(-r * .6), f(-r * .86), f(a), f(r * .05)) for a in outer + inner)
    stam = ''.join('<path d="M0,0 L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/><circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (
        f(r * .5 * math.cos(math.radians(a))), f(r * .5 * math.sin(math.radians(a))), CREAM_F, f(r * .04), f(r * .5 * math.cos(math.radians(a))), f(r * .5 * math.sin(math.radians(a))), f(r * .06), RIB_F) for a in (-100, -60, -20, 20, 200, 160))
    body = (petals(outer, LAV_L, r, r * .42) + petals(inner, LAV_M, r * .92, r * .38) + hi
            + '<circle r="%s" fill="%s"/>' % (f(r * .17), LAV_D) + stam)
    o = sticker(shape, 'none', '', lw=.2, hw=hw, out=LAV_D)
    return tr(cx, cy, rot, 1, o + body)

def blossom(cx, cy, r, fill=CREAM_F, out='#c9c58a', centre=YEL_F, rot=0, hw=.45):
    """五瓣小花（她裙子上的白 / 黄 / 蓝小花）"""
    shape = ''.join('<ellipse cx="0" cy="%s" rx="%s" ry="%s" transform="rotate(%s)"/>' % (f(-r * .52), f(r * .36), f(r * .52), f(a)) for a in range(0, 360, 72))
    return tr(cx, cy, rot, 1, sticker(shape, fill, '<circle r="%s" fill="%s"/>' % (f(r * .24), centre), lw=.16, hw=hw, out=out, shadow=False))

def rose(cx, cy, r, rot=0, hw=.5, leaves=False):
    """红玫瑰（玫瑰立牌头上那朵）：正面看的圆花，外圈五个圆瓣，里面两道 C 形瓣边 + 中心一个小卷；深红细边 + 白晕"""
    shape = '<circle r="%s"/>' % f(r * .8) + ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(r * .6 * math.cos(math.radians(a))), f(r * .6 * math.sin(math.radians(a))), f(r * .42)) for a in range(-90, 270, 72))
    ln = lambda d, col=ROSE_D, w_=.075: '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (d, col, f(r * w_))
    arc = lambda R, a0, a1: 'M%s,%s A%s,%s 0 0 1 %s,%s' % (f(R * math.cos(math.radians(a0))), f(R * math.sin(math.radians(a0))), f(R), f(R), f(R * math.cos(math.radians(a1))), f(R * math.sin(math.radians(a1))))
    det = (ln(arc(r * .62, 200, 330)) + ln(arc(r * .58, 20, 150)) + ln(arc(r * .36, 120, 300)) + ln(arc(r * .3, 300, 470))
           + ln('M%s,%s Q%s,%s %s,%s' % (f(-r * .1), f(-r * .02), f(r * .05), f(-r * .16), f(r * .14), f(r * .02))) + ln(arc(r * .78, 215, 250), ROSE_L, .09))
    lv = (leaf(-r * .5, r * .6, r * 1.3, 140, hw=.3) + leaf(r * .5, r * .65, r * 1.2, 40, hw=.3)) if leaves else ''
    return tr(cx, cy, rot, 1, lv + sticker(shape, ROSE_F, det, lw=.16, hw=hw, out=ROSE_D, shadow=False))

def cherry(cx, cy, r, rot=0, hw=.35):
    """一对樱桃（玫瑰立牌护腿上的图案）：两颗红果 + 两根梗 + 一片小叶"""
    fr = ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(r * .42)) for x, y in ((-r * .42, r * .35), (r * .4, r * .48)))
    stems = '<path d="M%s,%s Q%s,%s %s,%s M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (
        f(-r * .42), f(r * .0), f(-r * .3), f(-r * .55), f(r * .1), f(-r * .9), f(r * .4), f(r * .12), f(r * .35), f(-r * .45), f(r * .1), f(-r * .9), LEAF_D, f(r * .09))
    hl = ''.join('<circle cx="%s" cy="%s" r="%s" fill="#ffffff" opacity=".8"/>' % (f(x - r * .14), f(y - r * .14), f(r * .09)) for x, y in ((-r * .42, r * .35), (r * .4, r * .48)))
    return tr(cx, cy, rot, 1, leaf(r * .1, -r * .9, r * .8, -20, hw=.25) + stems + sticker(fr, ROSE_F, hl, lw=.14, hw=hw, out=ROSE_D, shadow=False))

def clover(cx, cy, r, rot=45, hw=.5):
    """绿金四叶（提裙立牌发饰上那枚）：四片心形叶、金色细边、中间一颗金点"""
    shape = ''.join('<path d="%s" transform="rotate(%s)"/>' % (petal_d(r, r * .62), f(a)) for a in (0, 90, 180, 270))
    vein = ''.join('<path d="M0,%s L0,%s" transform="rotate(%s)" stroke="#a9d04a" stroke-width="%s" stroke-linecap="round"/>' % (f(-r * .25), f(-r * .7), f(a), f(r * .07)) for a in (0, 90, 180, 270))
    return tr(cx, cy, rot, 1, sticker(shape, '#4f8f1a', vein + '<circle r="%s" fill="#f2d27a" stroke="#c9a24a" stroke-width="%s"/>' % (f(r * .2), f(r * .05)), lw=.2, hw=hw, out='#c9a24a', shadow=False))

_LIBD = {}
def lib_path(name, R, rot=0):
    """素材库 四叶印 里的单个矢量路径，坐标直接算好（不用 transform，免得描边被一起缩小）：中心在原点、宽 2R、转 rot 度"""
    if name not in _LIBD:
        s_ = open(FLAT + '四叶印/%s.svg' % name, encoding='utf-8').read()
        _LIBD[name] = (re.search(r' d="([^"]+)"', s_).group(1), [float(v) for v in re.search(r'viewBox="([^"]+)"', s_).group(1).split()])
    d, vb = _LIBD[name]; k = 2 * R / vb[2]; ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot)); nums = iter(re.findall(r'-?[\d.]+(?:e-?\d+)?', d))
    def pt(m):
        x, y = (float(m.group(1)) - vb[0] - vb[2] / 2) * k, (float(m.group(2)) - vb[1] - vb[3] / 2) * k
        return '%s,%s' % (f(x * ca - y * sa), f(x * sa + y * ca))
    return re.sub(r'(-?[\d.]+(?:e-?\d+)?)[ ,](-?[\d.]+(?:e-?\d+)?)', pt, d)

def dendro(cx, cy, r, rot=0, hw=.5):
    """草元素四叶花（飘浮那张插画里她身边飘的黄绿色花）：外圈尖瓣粗线（素材库 四叶印（粗线））+ 中间一朵小宽瓣四叶（四叶印（宽瓣），转 45° 和外圈的尖对齐）+ 奶白圆心；
    黄绿填色、深绿细边 + 白晕（和别的贴纸同一套线宽）"""
    shape = '<path fill-rule="evenodd" d="%s"/><path d="%s"/>' % (lib_path('四叶印（粗线，矢量）', r), lib_path('四叶印（宽瓣，矢量）', r * .36, 45))
    return tr(cx, cy, rot, 1, sticker(shape, DEN_F, '<circle r="%s" fill="%s"/>' % (f(r * .075), CREAM_F), lw=.16, hw=hw, out=DEN_D, shadow=False))

def accent(cx, cy, r, rot=0, hw=.6):
    """主题的大花（顶饰、田字中心）"""
    return {'lily': lambda: lily(cx, cy, r, rot, hw), 'rose': lambda: rose(cx, cy, r * .9, rot, hw), 'clover': lambda: clover(cx, cy, r * .95, 45 + rot, hw), 'dendro': lambda: dendro(cx, cy, r * 1.05, rot, hw)}[TH['flower']]()

def small(x, y, r, kind, rot=0, hw=.45):
    """主题的小花：kind 是原来花园舞台里的 蓝 / 白 / 黄 三个位置"""
    k = TH['small'][kind]
    if k == 'rose': return rose(x, y, r * 1.05, rot, hw * .8)
    if k == 'cherry': return cherry(x, y, r * 1.15, rot * .2, hw * .8)
    if k == 'clover': return clover(x, y, r * .9, 45 + rot, hw * .8)
    if k == 'dendro': return dendro(x, y, r * 1.0, rot, hw * .8)
    return blossom(x, y, r, *{'white': (CREAM_F, '#c9c58a', YEL_F), 'yellow': (YEL_F, YEL_D, '#fff6c8'), 'lav': (LAV_M, LAV_D, YEL_F)}[k], rot=rot, hw=hw)

def leaf(cx, cy, L, rot, fill=LEAF_F, out=LEAF_D, hw=.35):
    shape = '<path d="M0,0 C%s,%s %s,%s %s,0 C%s,%s %s,%s 0,0 Z"/>' % (f(L * .3), f(-L * .3), f(L * .72), f(-L * .26), f(L), f(L * .72), f(L * .26), f(L * .3), f(L * .3))
    rib = '<path d="M%s,0 L%s,0" stroke="#ffffff" stroke-width="%s" stroke-linecap="round" opacity=".6"/>' % (f(L * .12), f(L * .8), f(L * .05))
    return tr(cx, cy, rot, 1, sticker(shape, fill, rib, lw=.16, hw=hw, out=out, shadow=False))

def vine(pts, leaves=(), flowers=(), w=.3):
    """细藤：过点的平滑曲线（白晕垫底），沿线长叶子、开小花。leaves / flowers 里的位置用折线上的参数 t∈[0,1]"""
    d = _cr(pts)
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]; tot = sum(seg)
    def at(t):
        u = t * tot
        for i, l in enumerate(seg):
            if u <= l or i == len(seg) - 1:
                k = min(1, u / l); x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k; y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k
                return x, y, math.degrees(math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]))
            u -= l
    o = ['<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (d, HALO, f(w + .5)),
         '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (d, LEAF_D, f(w))]
    for i, (t, L, side) in enumerate(leaves):
        x, y, a = at(t); o.append(leaf(x, y, L, a + side * 50))
    for t, r, kind in flowers:
        x, y, a = at(t)
        o.append(small(x, y, r, kind, a))
    return ''.join(o)

def bow(cx, cy, s, rot=0, tails=True):
    """浅黄发带打的蝴蝶结：两个圈 + 结 + 两条飘带"""
    loops = ('<path d="M0,0 C%s,%s %s,%s %s,%s C%s,%s %s,%s 0,0 Z"/>' % (f(-s * .2), f(-s * .55), f(-s * 1.0), f(-s * .5), f(-s * .95), f(-s * .05), f(-s * .9), f(s * .3), f(-s * .35), f(s * .25))
             + '<path d="M0,0 C%s,%s %s,%s %s,%s C%s,%s %s,%s 0,0 Z"/>' % (f(s * .2), f(-s * .55), f(s * 1.0), f(-s * .5), f(s * .95), f(-s * .05), f(s * .9), f(s * .3), f(s * .35), f(s * .25)))
    tl = ('<path d="M%s,%s C%s,%s %s,%s %s,%s L%s,%s C%s,%s %s,%s %s,%s Z"/>' % (f(-s * .1), f(s * .1), f(-s * .4), f(s * .7), f(-s * .1), f(s * 1.1), f(-s * .55), f(s * 1.6), f(-s * .32), f(s * 1.65), f(s * .05), f(s * 1.15), f(-s * .2), f(s * .75), f(s * .08), f(s * .12))
          + '<path d="M%s,%s C%s,%s %s,%s %s,%s L%s,%s C%s,%s %s,%s %s,%s Z"/>' % (f(s * .1), f(s * .1), f(s * .45), f(s * .75), f(s * .2), f(s * 1.2), f(s * .6), f(s * 1.75), f(s * .36), f(s * 1.8), f(s * .0), f(s * 1.25), f(s * .25), f(s * .8), f(-s * .08), f(s * .12))) if tails else ''
    knot = '<ellipse rx="%s" ry="%s"/>' % (f(s * .2), f(s * .24))
    bf, bd = TH['bow']
    return tr(cx, cy, rot, 1, sticker(tl + loops + knot, bf, '<g fill="none" stroke="%s" stroke-width=".14">%s</g>' % (bd, loops.replace('<path', '<path transform="scale(.6)"')), lw=.18, hw=.5, out=bd))

def flower_crest(cx, cy, r):
    """拱窗顶饰（照她的头饰）：后面两片叶子，下面浅黄蝴蝶结垂两条飘带搭在窗框上，前面一朵蓝紫色大花；两边对称卷草"""
    curls = scroll_curl(cx + r + 1.0, cy + .5, r * .34, HALO, .3) + mirror(scroll_curl(cx + r + 1.0, cy + .5, r * .34, HALO, .3), cx)
    lv = leaf(cx - .4, cy + .2, r * 1.5, -150) + leaf(cx + .4, cy + .2, r * 1.5, -30)
    return curls + bow(cx, cy + r * .55, r * .78) + lv + accent(cx, cy, r)

def meadow(cx, y, half, clear_left=False):
    """窗底一片草地：浅绿土丘 + 几簇草叶 + 小花。clear_left：左半边不放草叶和小花（那里写画师署名）"""
    d = 'M%s,%s Q%s,%s %s,%s Q%s,%s %s,%s L%s,%s L%s,%s Z' % (f(cx - half - 1), f(y + .4), f(cx - half * .5), f(y - 3.4), f(cx), f(y - 3.0), f(cx + half * .55), f(y - 2.6), f(cx + half + 1), f(y + .2), f(cx + half + 1), f(y + 4), f(cx - half - 1), f(y + 4))
    o = ['<path d="%s" fill="#dcefb0"/>' % d, '<path d="%s" fill="none" stroke="#b8db5c" stroke-width=".22"/>' % _cr([(cx - half - 1, y + .4), (cx - half * .5, y - 2.0), (cx, y - 2.6), (cx + half * .55, y - 2.2), (cx + half + 1, y + .2)])]
    # 两组草坐在两边帘子的底脚（10-20 起；原来是四簇细线草 + 三朵小花沿草地撒开，看着散乱）：外侧大簇压着帘子下摆，里侧小簇靠人物的脚
    gy = lambda x: float(np.interp(x, [cx - half - 1, cx - half * .5, cx, cx + half * .55, cx + half + 1], [y + .4, y - 2.0, y - 2.6, y - 2.2, y + .2])) + .3          # 和上面那根地面线同一组点
    o.append(ground_group(cx - half + 2.6, cx - half + 5.6, gy(cx - half + 4), '白', 3.0, 2.1))          # 外侧大簇整簇在窗里（不被窗框切掉）
    o.append(ground_group(cx + half - 2.6, cx + half - 5.4, gy(cx + half - 4), '蓝', 3.0, 2.1))
    return ''.join(o)

def ground_group(x_out, x_in, yb, flower='白', big=3.2, little=2.2):
    """地面上的一组草（10-20 用户："元素摆放不可以是散乱而没有逻辑的，需要按照设计规范来"）。规矩：
      · 落地：两簇草的底边都坐在 yb（地面线往下 0.3，根部埋进地里），不悬空；
      · 一组 = 外侧一簇大的（在后）+ 里侧一簇小的（在前）+ 两簇之间探出来一朵主题小花；组内紧挨，组和组之间留空；
      · x_out 在外（靠页边 / 帘子 / 画面边），x_in 在里（靠人物 / 标题）；大的那簇叶子往外侧倒（翻转跟着方向走）。
    flower：small() 的种类（'白' / '蓝' / '黄'，跟着舞台主题换成玫瑰 / 樱桃 / 白花）或 None"""
    import grass_vec as GV
    out_left = x_out < x_in
    o = [GV.grass('大' if big >= 3 else '中', x_out, yb, big, flip=not out_left, halo=.4)]
    if flower:
        fx = x_out + (x_in - x_out) * .62; o.append(small(fx, yb - little - .5, big * .3, flower, 0, .35))          # 花头从里侧小簇后面探出来、高过小簇（不被草盖住）
    o.append(GV.grass('小', x_in, yb + .05, little, flip=out_left, halo=.4))
    return ''.join(o)

_TS = None
TITLE_GOLD = None          # 10-20：我把用户的批注「字可以有一点点淡雅金色的渐变」理解错了，加到了标题字上；用户说的是 Happy Birthday 花体 → 标题字回到原来的两色绿（金色渐变放在 e_title.script）。留着这段代码，值是 (深绿字下沿色, 浅绿字下沿色)
def title_chars(ax, top, k, cols=('#5f9a0b', '#7fb51a'), shadow='#cfe78c', sh=(.32, .42)):
    """手写标题字只取「字」那一组（素材库 纳西妲生日快乐（矢量）.svg 里 id=字，不带两边的弧线和花），
    以「日」「快」之间的缝（原图 x 866.5）对到 ax；k = mm / 原图单位。字两色交替（纳 西 妲 / 生 日 快 乐 隔字换色），后面垫一层错开的浅绿平涂影
    （试过白晕 + 细边：会把「日」「西」的小空隙填满，太花）。
    返回 (svg, (x0, y0, x1, y1))"""
    global _TS
    if _TS is None: _TS = open(FLAT + '艺术字/纳西妲生日快乐（矢量）.svg', encoding='utf-8').read()
    def grp(gid):
        if '<g id="%s"' % gid not in _TS: return re.search(r'<path[^>]*\sid="%s"[^>]*/>' % gid, _TS).group(0)
        i = _TS.index('<g id="%s"' % gid); depth = 0
        for m in re.finditer(r'<g\b|</g>', _TS[i:]):
            depth += 1 if m.group() == '<g' else -1
            if depth == 0: return _TS[i:i + m.end()]
    strip = lambda g: re.sub(r'\sfill="[^"]*"', '', g)
    chars = ['纳', '西', '妲', '生', '日', '快', '乐']
    allg = ''.join(strip(grp(c)) for c in chars)
    X0, Y0 = ax - 866.5 * k, top - 171 * k
    t = 'translate(%s %s) scale(%.6f)' % (f(X0), f(Y0), k)
    o = ['<g transform="translate(%s %s)"><g transform="%s" fill="%s">%s</g></g>' % (f(sh[0]), f(sh[1]), t, shadow, allg)]
    if TITLE_GOLD:          # 10-20 用户批注："字可以有一点点淡雅金色的渐变吗" → 每行字从上到下：主绿 → 下沿一点点米金（两色交替不变）
        # 每行单独一道渐变，范围是这一行笔画实际的上下沿（原图单位量的：纳西妲 171–484，含「纳」「妲」下面那笔长撇；生日快乐 480–730）。
        # 第一次用一道 280 周期的 repeat 渐变：长撇越过周期边界又跳回绿色，看着像字被切坏了（10-20 用户："纳西妲的文字是不是被弄坏了"）
        gid = 'tg%d' % (abs(hash((ax, top, k))) % 10 ** 6); gs = []; fills = []
        for li, (y0_, y1_) in enumerate(((171, 484), (480, 730))):
            for j in (0, 1):
                gs.append('<linearGradient id="%s%d%d" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="%s"/><stop offset=".68" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (gid, li, j, y0_, y1_, cols[j], cols[j], TITLE_GOLD[j]))          # 金只在每行最下面三成（"一点点"）
        o.append(''.join(gs))
        fills = ['url(#%s%d%d)' % (gid, 0 if i < 3 else 1, i % 2) for i in range(len(chars))]
    else: fills = [cols[i % 2] for i in range(len(chars))]
    for i, c in enumerate(chars): o.append('<g transform="%s" fill="%s">%s</g>' % (t, fills[i], strip(grp(c))))
    return ''.join(o), (X0 + 311 * k, Y0 + 171 * k, X0 + 1384 * k, Y0 + 731 * k)

# ---- 第五版新增的零件 --------------------------------------------------------------------------------
SCRIPT = "'FZZJ-MQSXTJW'"                                   # 方正字迹-漫趣手写体：用户线下大屏 / 易拉宝 slogan 的字
SLOGAN = '这一次，在现实里与你相约'                           # 易拉宝上的原话（线下物料的 slogan）
FAM_FIX = "'Alimama FangYuanTi VF'"          # 10-20 用户：方圆体「生」那一小竖是字体特色，用原字形（改字体文件也违反字体授权）；原来是 "'ShengFix','Alimama FangYuanTi VF'"               # 方圆体的「生」像「主」：用 线上_抖音征集长图/素材/生_方圆体修正.ttf 只替换这一个字
FIX_TTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '线上_抖音征集长图', '素材', '生_方圆体修正.ttf')
FONT_DEFS = ''          # 原来在这里接修正字形 ShengFix（生_方圆体修正.ttf），10-20 起不用
FOOT_Y, BANK_V = 143.8, 139.2          # 正反面底部对齐：落款第二行的底、浅色云边扇贝凹处的高（两半裁开是一样高的卡，底部要同一高度）
FOOT_CN, FOOT_EN = '「旅叶知微」第四届纳西妲生日会', 'LIMITED EDITION·%s' % DATE          # 正反面同一组落款（「·」前后不加空格）
STANDEE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '素材', '人形立牌_%s（下载文件夹 人形立牌6.png 切出）.png')

def cn(text, size, fill, wght=700, ls=0.0, **pos):
    """方圆体中文（「生」换成修正字形）"""
    svg, box = M3.T(text, size, fill, wght, ls, **pos)
    return svg.replace(K.FONT, FAM_FIX), box

def footer(cx, bottom, k=1.0, c1='#7aa520', c2='#9cc14a'):
    """落款两行：中文活动名 + 英文小字，居中在 cx；k 整体缩放"""
    t2, b2 = M3.T(FOOT_EN, 1.0 * k, c2, 700, .22, cx=cx, bottom=bottom)
    t1, b1 = cn(FOOT_CN, 1.75 * k, c1, 700, .06, cx=cx, bottom=b2[1] - .85 * k)
    return t1 + t2, (min(b1[0], b2[0]), b1[1], max(b1[2], b2[2]), b2[3])

def round_ribbon(cx, cy, text, size, rise=.9, band=OUT, tail='#86ba12', fold='#4f8d0a', ink=HALO):
    """日期丝带（圆润版，和云形底板一个语言）：中段是一条微微拱起、两头圆的带子；两头各一截往后折的尾巴，尾端是圆角燕尾。先画右半边，左边镜像"""
    l, r, t_, b = M3.inkm(text, 700, .14); hw_ = ((r - l) * size + 2.6 * size) / 2; hh = ((b - t_) * size + 1.5 * size) / 2
    arc = lambda dy, x0, x1: 'M%s,%s Q%s,%s %s,%s' % (f(x0), f(cy + dy), f(cx), f(cy + dy - 2 * rise), f(x1), f(cy + dy))
    # 尾巴：从带子端头后面往外、往下，尾端圆角燕尾
    x1 = cx + hw_; tl = hh * 2.1; drop = hh * .55; n = hh * .62
    tail_d = ('M%s,%s L%s,%s Q%s,%s %s,%s L%s,%s L%s,%s Q%s,%s %s,%s L%s,%s Z'
              % (f(x1 - hh * .4), f(cy - hh + drop), f(x1 + tl - .5), f(cy - hh + drop + .15), f(x1 + tl + .25), f(cy - hh + drop + .2), f(x1 + tl - .1), f(cy - hh + drop + .8),
                 f(x1 + tl - n), f(cy + drop), f(x1 + tl - .1), f(cy + hh + drop - .8), f(x1 + tl + .25), f(cy + hh + drop - .2), f(x1 + tl - .5), f(cy + hh + drop - .15), f(x1 - hh * .4), f(cy + hh + drop)))
    # 折痕三角（10-20 用户批注"比较糟糕的小瑕疵"：原来那块的左下角戳出尾巴、露在带子下面）：左边贴着尾巴的内沿、底角就是尾巴的左下角，斜边往右上伸进带子的圆头底下，露出来的只有带子和尾巴之间那一小块
    xl = x1 - hh * .4
    fold_d = 'M%s,%s L%s,%s L%s,%s Z' % (f(xl), f(cy + hh * .3), f(xl), f(cy + hh + drop), f(x1 + hh * .75), f(cy + hh * .2))
    half = ('<path d="%s" fill="%s" stroke="%s" stroke-width=".2" stroke-linejoin="round"/>' % (tail_d, tail, OUT)
            + '<path d="%s" fill="%s" stroke="%s" stroke-width=".2" stroke-linejoin="round"/>' % (fold_d, fold, fold))
    body_d = arc(0, cx - hw_, cx + hw_)
    body = ('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (body_d, SHC, f(2 * hh + .4))
            + '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (body_d, band, f(2 * hh)))
    deco = ''.join('<path d="%s" fill="none" stroke="%s" stroke-width=".18" stroke-dasharray=".6 .45" stroke-linecap="round" opacity=".8"/>' % (arc(dy, cx - hw_ + .2, cx + hw_ - .2), ink) for dy in (-hh + .6, hh - .6))
    uid = 'rr%d' % (abs(hash((cx, cy, text))) % 100000)
    txt = ('<path id="%s" d="%s" fill="none"/><text text-anchor="middle" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 700,\'BEVL\' 100;letter-spacing:%spx;fill:%s"><textPath href="#%s" startOffset="50%%">%s</textPath></text>'
           % (uid, arc((b + t_) / -2 * size, cx - hw_ - 4, cx + hw_ + 4), K.FONT, f(size), f(size * .14), ink, uid, text))
    shadow = '<g opacity="%s" transform="translate(%s %s)">%s%s</g>' % (SHO, f(SHD[0]), f(SHD[1]), re.sub(r'(fill|stroke)="#[0-9a-f]+"', lambda m: '%s="%s"' % (m.group(1), SHC), half + mirror(half, cx)),
                                                                    '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (body_d, SHC, f(2 * hh + .4)))
    return shadow + half + mirror(half, cx) + body + deco + txt

def lib_svg(rel, cx, cy, w, colour=None, rot=0, op=1):
    """素材库 03平面素材 里的单个矢量（花藤、四叶花、蝴蝶…）按宽 w 放到 (cx, cy)，可整体换色"""
    s = open(FLAT + rel, encoding='utf-8').read(); vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    inner = s[s.index('>', s.index('<svg')) + 1:s.rindex('</svg>')]
    if colour: inner = re.sub(r'fill="(?!none)[^"]+"', 'fill="%s"' % colour, re.sub(r'stroke="(?!none)[^"]+"', 'stroke="%s"' % colour, inner))
    k = w / vb[2]
    return '<g opacity="%s" transform="translate(%s %s) rotate(%s) scale(%.5f) translate(%s %s)">%s</g>' % (f(op), f(cx), f(cy), f(rot), k, f(-vb[0] - vb[2] / 2), f(-vb[1] - vb[3] / 2), inner), vb[3] * k

def lib_sticker(rel, cx, cy, w, colour=None, rot=0):
    """素材库矢量做成贴纸：白晕 + 很淡的平涂影子（和其他贴纸同一套线宽）"""
    body, h = lib_svg(rel, cx, cy, w, colour, rot)
    s = open(FLAT + rel, encoding='utf-8').read(); k = w / float(re.search(r'viewBox="([^"]+)"', s).group(1).split()[2])
    ring = lambda col, wd: re.sub(r'(fill|stroke)="(?!none)[^"]+"', lambda m: '%s="%s"' % (m.group(1), col), body).replace('<path ', '<path stroke="%s" stroke-width="%s" stroke-linejoin="round" ' % (col, f(wd / k)))
    return '<g opacity="%s" transform="translate(%s %s)">%s</g>' % (SHO, f(SHD[0]), f(SHD[1]), ring(SHC, 2 * HW)) + ring(HALO, 2 * HW) + body, h

def halftone(cx, cy, rx, ry, step=1.15, rmax=.36, col=HALO, op=.55):
    """半调网点（视觉体系里的那种）：中间大、往外渐小，椭圆范围"""
    o = []
    for j in range(-int(ry / step) - 1, int(ry / step) + 2):
        for i in range(-int(rx / step) - 1, int(rx / step) + 2):
            x, y = cx + (i + (.5 if j % 2 else 0)) * step, cy + j * step * .866
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if d < 1: o.append('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y), f(rmax * (1 - d) ** .8)))
    return '<g fill="%s" opacity="%s">%s</g>' % (col, f(op), ''.join(o))

# 人形立牌（全身站姿）：h = 放进窗里的高（mm），dx = 身体中线相对轴的偏移（按身体算，不按外框），foot = 脚底离窗下沿多高
FIGS = {
    '花裙': dict(h=62.0, dx=1.0, foot=1.5, pop=.42, garden=True, credit='画师D'),          # credit：立牌画师（10-20 用户批注：窗里左下加「插画：@画师D」，绿字、白边 50% 透明）
    '竖琴': dict(h=56.5, dx=.6, foot=2.2),
    '提裙': dict(h=62.0, dx=0.0, foot=1.5, pop=.42, garden=True),          # 10-20：花裙没授权 → 提裙 / 玫瑰 换进花园舞台（舞台主题跟着换，见 THEMES）
    '行李箱': dict(h=55.0, dx=3.2, foot=2.2),
    '猫耳蝴蝶': dict(h=58.0, dx=.4, foot=1.6),
    '玫瑰': dict(h=60.0, dx=0.9, foot=1.5, pop=.42, garden=True, credit='画师F'),          # 10-20 用户给的画师；          # 伸出去的左手（身高 20% 处、图左边 5%）要留在面板以内：60 高、居中，手离面板线约 2.5
    '飘浮': dict(h=60.0, dx=0.0, foot=1.5, pop=.42, garden=True, credit='主视觉画师'),          # 10-22 用户：两种相框的立绘换成这张（<本地下载目录>/主办统筹1 (1).psd，cut_momo.py 抠的；画师是主视觉画师，文件名里的主办统筹不是画师）
}
_FIG = {}
STANDEE_FILE = {'飘浮': os.path.join(os.path.dirname(os.path.abspath(__file__)), '素材', '人形立牌_飘浮（主视觉画师，PSD 合成抠图）.png')}          # cut_momo.py 从 PSD 抠的
def standee(name):
    if name not in _FIG: _FIG[name] = np.asarray(Image.open(STANDEE_FILE.get(name, STANDEE % name)).convert('RGBA'))
    return _FIG[name]
def standee_raw(name):
    """碰到原画画布边的地方不渐隐的那份（cut_momo.py 一起出）：田字用，那一边直接出血到纸外"""
    p = STANDEE_FILE.get(name, STANDEE % name).replace('.png', '_碰边处不渐隐.png')
    if not os.path.exists(p): return standee(name)
    if (name, 'raw') not in _FIG: _FIG[(name, 'raw')] = np.asarray(Image.open(p).convert('RGBA'))
    return _FIG[(name, 'raw')]

def back_top(F, slogan=True):
    """背面上半截（第五版、第六版共用）：底色渐变、半透明票签面板、两根杆、slogan、横幅。返回排版要用的几个量"""
    ax = AX_R; X0 = CUT
    clipR = '<clipPath id="rh"><rect x="%s" y="-1" width="%s" height="%s"/></clipPath>' % (f(X0), f(W - X0 + 1), f(H + 2))
    # 1. 底：上面中绿、往下变浅；很淡的葫芦菱格
    F.add(clipR + '<linearGradient id="bk" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="%s"><stop offset="0" stop-color="#86ba12"/><stop offset=".45" stop-color="#b6d95a"/><stop offset="1" stop-color="#e4f2c0"/></linearGradient>' % f(H)
          + '<g clip-path="url(#rh)"><rect x="%s" y="-1" width="%s" height="%s" fill="url(#bk)"/><path d="%s" fill="#ffffff" opacity=".09"/></g>' % (f(X0), f(W - X0 + 1), f(H + 2), K.pattern(X0 - 2, -8, W + 2, H + 2, 7.0, cx=ax)))
    # 2. 半透明票签面板（四角内凹，和照片条第四格同一个语言），顶上两根细杆
    half = min(ax - (X0 + 3.0), (W - 6.2) - ax); pa, pb, pc, pe = ax - half, 7.8, ax + half, FOOT_Y + 1.8          # 面板上下沿离裁切后的纸边差不多（5.3 / 4.3 mm）
    panel = Q.ticket((pa, pb, pc, pe), 3.0)
    F.add('<path d="%s" fill="%s" opacity=".24"/><path d="%s" fill="none" stroke="%s" stroke-width="%s" opacity=".9"/>' % (panel, HALO, panel, HALO, f(ORN)), '面板', 'bg')
    rod_x, by, sag, bt = 15.6, (18.6 if slogan else 17.2), 1.2, 2.35          # 10-20 用户批注：上半部分太挤、下面空一大块 → 横幅下移 2.8（原 15.8 / 14.4）。杆离轴、横幅两端的中线高度、下垂量、横幅半宽（带宽 4.7）
    for sx in (-1, 1):
        F.add('<path d="M%s,-1 V%s" stroke="%s" stroke-width="%s"/><circle cx="%s" cy="%s" r=".5" fill="%s"/>' % (f(ax + sx * rod_x), f(by - bt + .2), HALO, f(.3), f(ax + sx * rod_x), f(by - bt + .4), HALO))
    # 3. 横幅（第四版那条不动）：挂在两根杆的下端，NAHIDA BIRTHDAY；带子是一条深一点的半透明绿，两端燕尾缺口
    #    slogan（易拉宝上那句）用方圆体、不加修饰，放在横幅上方两杆之间（用户：手写字效果不好；slogan 额外加，或者不加）
    if slogan:          # 字到面板顶线、到横幅上沿那道白线（弧线，取字宽范围内的平均高）视觉上等距：算出来中心在 11.25 mm；不透明度 70%
        F.add('<g opacity=".7">%s</g>' % M3.T(SLOGAN, 2.0, HALO, 700, .08, cx=ax, cy=by - 4.55)[0], 'slogan', 'text', allow={'面板'})          # 跟着横幅下移，仍按等距（原来 11.25 = 15.8 - 4.55）
    bw_, nt = rod_x + 2.6, 1.5
    band = ('M%s,%s Q%s,%s %s,%s L%s,%s L%s,%s Q%s,%s %s,%s L%s,%s Z'
            % (f(ax - bw_), f(by - bt), f(ax), f(by + 2 * sag - bt), f(ax + bw_), f(by - bt), f(ax + bw_ - nt), f(by), f(ax + bw_), f(by + bt),
               f(ax), f(by + 2 * sag + bt), f(ax - bw_), f(by + bt), f(ax - bw_ + nt), f(by)))
    inset = lambda dy: '<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s" opacity=".9"/>' % (
        f(ax - bw_ + 1.6), f(by + dy), f(ax), f(by + 2 * sag + dy), f(ax + bw_ - 1.6), f(by + dy), HALO, f(ORN))
    F.add('<path d="%s" fill="#5f9a0b" opacity=".26"/>' % band + inset(-bt + .5) + inset(bt - .5), '横幅', 'bg')
    BS = 2.0
    F.add('<path id="bnr" d="%s" fill="none"/><text text-anchor="middle" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 750,\'BEVL\' 100;letter-spacing:%spx;fill:%s"><textPath href="#bnr" startOffset="50%%">NAHIDA BIRTHDAY</textPath></text>' % (
        'M%s,%s Q%s,%s %s,%s' % (f(ax - bw_), f(by + BS * .37), f(ax), f(by + 2 * sag + BS * .37), f(ax + bw_), f(by + BS * .37)), K.FONT, f(BS), f(BS * .28), HALO), '横幅字', 'text', allow={'横幅'})
    F.add(Q.sparkle(ax - 14.6, by + .9, .75, HALO) + Q.sparkle(ax + 14.6, by + .9, .75, HALO))
    return dict(ax=ax, X0=X0, half=half, pa=pa, pb=pb, pc=pc, pe=pe, panel=panel, by=by, sag=sag, bt=bt)

def back(F, fig='竖琴', slogan=True):
    g = back_top(F, slogan); ax, X0, half, pa, pb, pc, pe, panel, by, sag, bt = (g[k] for k in ('ax', 'X0', 'half', 'pa', 'pb', 'pc', 'pe', 'panel', 'by', 'sag', 'bt'))
    # 4. 舞台窗：外带（浅绿 + 亮点）→ 内带（奶油）→ 虚线；里面奶油幕布 + 两边幕帘；人形立牌站在窗里，手、头发、道具可以伸出窗框
    wt, wbm, wh = by + sag + bt + 1.2 + 3.3 + 5.3, 95.2, 16.6;          # 窗下沿 91.4 → 95.2（10-20 批注）
    win = stage_window(ax, wt, wbm, wh)          # 窗顶跟着横幅：横幅下沿 → 1.2 → 顶饰（尖 3.3）→ 窗顶
    F.add('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s" transform="translate(%s %s)"/>' % (win, SHC, SHC, f(2 * 2.4), SHO, f(SHD[0]), f(SHD[1]))
          + '<path d="%s" fill="#b8db5c" stroke="#b8db5c" stroke-width="%s" stroke-linejoin="round"/>' % (win, f(2 * 2.4))
          + '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (win, CR_B, f(2 * 1.1)), '窗框', 'paper')
    F.add(''.join('<circle cx="%s" cy="%s" r=".22" fill="%s"/>' % (f(ax + sx * (wh + 1.75)), f(y), HALO) for sx in (-1, 1) for y in [wt + 6 + 3.2 * i for i in range(int((wbm - wt - 9) / 3.2) + 1)]))
    garden = FIGS[fig].get('garden', False)
    big6 = STYLE == 6 and fig in FIGS6          # 放大的人物：脚会踩出窗框下沿，右下那段花藤要短一点，别把小花挤到鞋上
    stage = ('<rect x="%s" y="%s" width="%s" height="%s" fill="#fbfdee"/>' % (f(ax - wh - 1), f(wt - 4), f(2 * wh + 2), f(wbm - wt + 6))
             + ''.join('<circle cx="%s" cy="%s" r=".28" fill="#e3f0bd"/>' % (f(ax - wh + i * 2.2 + (1.1 if j % 2 else 0)), f(wt - 2 + j * 2.2)) for i in range(16) for j in range(int((wbm - wt + 4) / 2.2))))
    if garden:          # 花园舞台第二版（10-20 批注）：浅薄荷天空 + 两层白云 → 两边像布的幕帘（褶线、束口红丝带、波浪下摆）→ 顶上垂花帷幔 + 穗子
        cf, cl = TH['curtain']
        stage = (stage_backdrop(ax, wt, wbm, wh)
                 + drape(ax - wh - 1, wt - 1, wbm + .5, 'l', 7.2, cf, cl, TH['bow'][0]) + drape(ax + wh + 1, wt - 1, wbm + .5, 'r', 7.2, cf, cl, TH['bow'][0])
                 + swag_valance(ax, wh, wt - .4, 3, 5.2, '#cde795', '#f7fbe6', '#9cc93a'))
    else:
        stage += (curtain(ax - wh - .5, wt - 2, ax - wh + 7.6, wbm + 1, 'l') + curtain(ax + wh - 7.6, wt - 2, ax + wh + .5, wbm + 1, 'r')
                  + '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#e3f0bd"/>' % (f(ax), f(wbm - 1.6), f(wh * .62), f(1.5)))
    F.add('<clipPath id="sw"><path d="%s"/></clipPath><g clip-path="url(#sw)">%s</g>' % (win, stage), '窗里', 'bg')
    if garden: F.add('<clipPath id="sw2"><path d="%s"/></clipPath><g clip-path="url(#sw2)">%s</g>' % (win, meadow(ax, wbm - .6, wh, clear_left=bool(FIGS[fig].get('credit')))), '草地', 'bg')          # 花园舞台不要窗里那圈虚线（会横穿帷幔和草地）
    else: F.add('<path d="%s" fill="none" stroke="#b8db5c" stroke-width=".22" stroke-dasharray=".7 .55" transform="translate(%s %s) scale(%s %s) translate(%s %s)"/>' % (
        win, f(ax), f((wt + wbm) / 2), f((wh - 1.2) / wh), f((wbm - wt - 2.4) / (wbm - wt)), f(-ax), f(-(wt + wbm) / 2)))
    if FIGS[fig].get('credit'):          # 画师署名：窗里左下、草地上；绿字 + 白边（50% 透明）
        if STYLE == 6 and fig in FIGS6:          # 放大的人物腿占了窗底中间：署名拆两行放在左边腿外（10-20 玫瑰 @画师F）
            side_, cs_, cb_, ci_ = FIGS6[fig].get('credit_at', ('l', 1.3, wbm - 6.2, 1.4))          # 飘浮：左下是腿和披帛，署名放右边、右对齐（脚和帘子之间）
            pos = dict(left=ax - wh + ci_) if side_ == 'l' else dict(right=ax + wh - ci_)
            c2_, b2_ = cn('@%s' % FIGS[fig]['credit'], cs_, LEAF_D, 700, .02, bottom=cb_, **pos)          # 坐在那一边那组草的上面（草组在帘子底脚）
            c1_, b1_ = cn('插画', cs_, LEAF_D, 700, .04, bottom=b2_[1] - (.5 if side_ == 'l' else .35), **pos)          # 飘浮：「插画」上面就是披帛尖，两行收紧一点
            ct = c1_ + c2_
        else:
            ct, cb = cn('插画：@%s' % FIGS[fig]['credit'], 1.5, LEAF_D, 700, .04, left=ax - wh + 1.5, bottom=wbm - 1.45)
        F.add('<g opacity=".5">%s</g>%s' % (re.sub(r'fill:#[0-9a-f]+', 'fill:#ffffff;stroke:#ffffff;stroke-width:.5px;stroke-linejoin:round', ct), ct), '画师署名', 'text', allow={'窗里', '草地'})
    if STYLE == 6 and fig in FIGS6:          # 第六版的人物（放大、按脸中线、可以越出窗框和卡片），舞台用回第五版（用户 10-20：第六版窗的下边界太靠下，第五版的背景更丰富饱满、更和谐）
        c6 = FIGS6[fig]; arr6, fx, fy, top = standee_rot(fig, c6['rot']); S6 = c6['h'] / standee(fig).shape[0]
        body = CC.placed('S6_立牌_%s_%s' % (fig, c6['rot']), arr6, S6, ax + c6['face_dx'] - fx * S6, c6['head'] - top * S6)
        clip = '<clipPath id="fig6"><rect x="%s" y="-1" width="%s" height="%s"/></clipPath>' % (f(X0), f(W - X0 + 1), f(H + 2))
        F.add(clip + '<g clip-path="url(#fig6)"><g opacity="%s">%s</g>%s</g>' % (SHO, CC.img(CC.shifted(CC.flat_shape(body, SHC, tag='s6sh'), .6, .9)), CC.img(body)), '人物', 'hero', allow={'窗框', '窗里', '草地'}, touch={'藤左', '藤右', '藤右下'})          # 花藤画在人物上面、压着头发和手是有意的
    else:
        cfg = FIGS[fig]; arr = standee(fig); S_ = (cfg['h'] - (wt - 29.6) * .5) / arr.shape[0]          # 窗变矮多少，人物就缩一半、往下挪一半
        XO, YO = ax + cfg['dx'] - arr.shape[1] * S_ / 2, wbm - cfg['foot'] - cfg['h'] + (wt - 29.6) * .5
        body = CC.placed('S5_立牌_%s' % fig, arr, S_, XO, YO)
        ycut = YO + arr.shape[0] * S_ * cfg.get('pop', .9)          # 出框只到这条线以上（手、头发），往下的裙摆、飘带留在窗里
        pop = '<clipPath id="so"><path d="%s"/><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>' % (win, f(pa + 1.0), f(wt - 9), f(2 * half - 2.0), f(min(wbm - 6, ycut) - (wt - 9)))
        F.add(pop + '<g clip-path="url(#so)"><g opacity="%s">%s</g>%s</g>' % (SHO, CC.img(CC.shifted(CC.flat_shape(body, SHC, tag='s5sh'), .6, .9)), CC.img(body)), '人物', 'hero', allow={'窗框', '窗里', '草地'})
    if garden:
        F.add(flower_crest(ax, wt - 4.6, 2.0), '顶饰', 'obj', allow={'窗框', '人物'})          # 10-20 批注：这朵花有点抢戏 → 2.75 缩到 2.0
        F.add(vine([(ax - 6.4, wt - 3.4), (ax - 10.4, wt - 2.0), (ax - 13.6, wt - 2.6), (ax - wh - 1.2, wt - .2), (ax - wh - 2.6, wt + 5), (ax - wh - 1.0, wt + 10.5), (ax - wh - 2.5, wt + 16.5), (ax - wh - 1.4, wt + 22)],
                   leaves=[(.12, 1.5, 1), (.3, 1.6, -1), (.5, 1.5, 1), (.7, 1.4, -1), (.9, 1.3, 1)], flowers=[(.22, 1.05, '白'), (.6, 1.15, '蓝'), (.98, .9, '黄')]), '藤左', 'deco', allow={'窗框', '人物', '顶饰'})
        F.add(vine([(ax + 6.0, wt - 3.2), (ax + 10.0, wt - 1.6), (ax + 13.4, wt - 2.4), (ax + wh + .8, wt + .2), (ax + wh + 2.4, wt + 5.5), (ax + wh + 1.2, wt + 11)],
                   leaves=[(.2, 1.4, -1), (.45, 1.5, 1), (.75, 1.3, -1)], flowers=[(.36, .95, '黄'), (.97, 1.0, '白')]), '藤右', 'deco', allow={'窗框', '人物', '顶饰'})
        F.add(vine([(ax + wh + 1.4, wbm - 10), (ax + wh + 2.5, wbm - 5.5), (ax + wh + .8, wbm - 1.0), (ax + wh - 2.8, wbm + 2.4)] + ([] if big6 else [(ax + wh - 7.0, wbm + 1.8)]),
                   leaves=[(.15, 1.3, 1), (.45, 1.4, -1), (.8, 1.2, 1)], flowers=[(.3, 1.0, '蓝'), (.62, .85, '白'), (1.0, .9, '黄')]), '藤右下', 'deco', allow={'窗框', '人物'})
    else:
        F.add(crest(ax, wt - 3.0 - 2.3, 4.6), '顶饰', 'obj', allow={'窗框', '人物'})
    # 5. 标题：后面一片半调网点 + 两边花藤从底板后面伸出来；底板（奶油底 + 金细线 + 外圈浅绿带）；金色英文小标 → 大标题字 → 圆润的日期丝带；底板边上压一朵四叶花、一只蝴蝶
    tw, th = 2 * half - 8.0, 29.6; tcx, tb = ax, wbm + 2.4 + 4.4; tcy = tb + th / 2          # 云朵外沿比 tw 宽约 2.4 mm：外沿 + 色带要收在面板线以内
    F.add('<clipPath id="pnh"><path d="%s"/></clipPath><g clip-path="url(#pnh)">%s</g>' % (panel, halftone(tcx, tcy + 1.0, half + 1.0, th * .72, op=.6)), '网点', 'bg')
    if PLATE == 'E':          # 10-20 用户选的 E 款（照芙宁娜标题区）：底板 / 花体 / 丝带都是 Codex 拆层后描成的矢量，画法见 e_title.py
        import e_title as ET
        pb_ = wbm + 2.4 + 4.0; PHE = 33.2          # 10-20 批注：标题组整体下移、丝带下沿到底部云边上方；底板离窗框 4.0，高 33.2（原比例 31.5，竖向拉 5%）
        ps, _, ph_ = ET.plate('O', tcx, pb_, 36.8, PHE)          # 底板方O（1.17 : 1），外沿离轴 18.4 + 白边 0.3，离面板线还有 1.8；字最宽处（「纳」的撇离轴 15.7）离内线还有约 1.8
        F.add(ps, '标题底板', 'paper')
        sc, sh_ = ET.script(tcx, pb_ + 9.6 - .7 - ET.script_height(22.9), 22.9)          # 22.9：删掉左边的卷以后保持原来的字号          # 花体和标题字是一组：花体下沿离字顶 0.7，上面离底板上沿留出呼吸（10-20 批注：原来离上边很近、离字很远）
        F.add(sc, '花体', 'obj', allow={'标题底板'})
        F.add(ET.sparkle(tcx - 14.6, pb_ + 7.0, .65) + ET.sparkle(tcx + 13.4, pb_ + 7.6, .42) + ET.sparkle(tcx + 14.8, pb_ + 6.0, .7) + ET.sparkle(tcx + 15.7, pb_ + 8.4, .38), '四角星', 'deco', allow={'标题底板'})
        lt, lbox = title_chars(tcx, pb_ + 9.6, 30.4 / 1073)
        F.add(lt, '标题字', 'obj', allow={'标题底板'})
        F.add(ET.ribbon(tcx, pb_ + 29.3, 27.0, DATE, 2.0, K.FONT), '日期丝带', 'obj', allow={'标题底板'})
    else:
        under = ''
        if PLATE == 'scallop':
            PB, PW_, PH_ = .6, 34.0, th + .8          # 花边凹处那圈的宽高：凹处离轴 17.0、鼓包到 17.6，加色带 1.25 离面板线还有 1.6–2.2
            plate, NS = title_plate(tcx, tcy, PW_, PH_, bump=PB)
            gold_line, _ = title_plate(tcx, tcy, PW_ - 1.2, PH_ - 1.2, R=4.4, bump=.35, n=NS)          # 里面一道金色细线：同样多的扇贝、和外沿一一对齐，离外沿凹处 0.6；标题字最宽处（「纳」左边离轴 15.7）离它还有 0.65
        else:
            content = M3.T('HAPPY BIRTHDAY', 1.45, '#000', 700, .32, cx=tcx, cy=tb + 4.6)[0] + title_chars(tcx, tb + 7.4, 30.4 / 1073)[0]
            plate, gold_line, under = plate_variant(PLATE, tcx, tb - 1.4, tb + th + 1.0, 17.6, content)
        F.add(under)
        F.add('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round" opacity="%s" transform="translate(%s %s)"/>' % (plate, SHC, SHC, f(2 * 1.25), SHO, f(SHD[0]), f(SHD[1]))
              + '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (plate, '#9cc93a', '#9cc93a', f(2 * 1.25))
              + '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>' % (plate, '#e3f1bd', '#e3f1bd', f(2 * 1.0))
              + '<path d="%s" fill="#fcfdf0"/>' % plate
              + '<clipPath id="plc"><path d="%s"/></clipPath><g clip-path="url(#plc)">%s</g>' % (plate, halftone(tcx + tw * .42, tb + th * .78, tw * .3, th * .36, step=.95, rmax=.26, col='#e6f2c4', op=1) + halftone(tcx - tw * .44, tb + th * .2, tw * .24, th * .3, step=.95, rmax=.26, col='#e6f2c4', op=1))
              + '<path d="%s" fill="none" stroke="%s" stroke-width=".22"/>' % (gold_line, GOLD_D), '标题底板', 'paper')
        gl, gb = M3.T('HAPPY BIRTHDAY', 1.45, '#cf9f24', 700, .32, cx=tcx, cy=tb + 4.6)
        gw = (gb[2] - gb[0]) / 2
        F.add(gl + ''.join('<path d="M%s,%s H%s" stroke="%s" stroke-width=".22" stroke-linecap="round"/>' % (f(tcx + sx * (gw + 1.0)), f(tb + 4.6), f(tcx + sx * (gw + 3.6)), GOLD_D) for sx in (-1, 1))
              + Q.sparkle(tcx - gw - 4.6, tb + 4.6, .55, GOLD_D) + Q.sparkle(tcx + gw + 4.6, tb + 4.6, .55, GOLD_D), '金色小标', 'text', allow={'标题底板'})
        k_ = 30.4 / 1073; lt, lbox = title_chars(tcx, tb + 7.4, k_)
        F.add(lt, '标题字', 'obj', allow={'标题底板'})
        F.add(round_ribbon(tcx, tb + th - .6, DATE, 2.35), '日期丝带', 'obj', allow={'标题底板'})
        if garden: fl = leaf(tcx - tw / 2 - 1.4, tb + 1.2, 3.0, -160) + leaf(tcx - tw / 2 - 1.2, tb + 1.2, 2.6, -70) + lily(tcx - tw / 2 - 1.5, tb + 1.2, 2.1, 12)
        else: fl, _ = lib_sticker('花藤装饰/四叶花（叠层）.svg', tcx - tw / 2 - .9, tb + 1.4, 4.6, rot=-12)
        F.add(fl, '四叶花', 'obj', allow={'标题底板', '网点'})
        bf, _ = lib_sticker('图标图形/蝴蝶（矢量）.svg', tcx + tw / 2 + 1.2, tb + th * .56, 3.6, colour='#9cc93a', rot=16)
        F.add(bf, '蝴蝶', 'obj', allow={'标题底板', '网点'})
    # 6. 底下两层云带 + 落款两行（正反面同一组）；不对称的点缀：气球、星、彩带纸
    F.add('<clipPath id="pnl"><path d="%s"/></clipPath><g clip-path="url(#pnl)">%s%s</g>' % (panel, cloud_bank(pa - 2, pc + 2, BANK_V - 3.4, 6, 1.4, '#eef7d6'), cloud_bank(pa - 4, pc + 4, BANK_V - 1.2, 8, 1.2, '#fbfdf0', '#cfe6a0')))
    F.add(footer(ax, FOOT_Y)[0], '落款', 'text')          # 和照片条同一组、同一高度
    if not garden:
        F.add(balloon(pa + 3.0, 31.0, 2.5, LIME_F, -10, 4.4, dots='#9cc93a'), '气球左', 'obj', allow={'窗框', '人物'})
        F.add(balloon(pc - 3.0, 33.4, 2.3, GOLD_F, 10, 4.0), '气球右', 'obj', allow={'窗框', '人物'})
    for nm, x, y, sz, col, rot in (('背星一', pa + 7.4, wt - 8.0, 2.2, HALO, 8), ('背星二', pc - 6.6, wt - 7.4, 2.6, GOLD_F, -10), ('背星三', pc - 1.6, wbm + 2.2, 2.4, HALO, 12), ('背星四', pa + 2.2, wbm + 36.6, 2.4, GOLD_F, -8)):
        F.add(star(x, y, sz, col, rot, out=None if col == GOLD_F else OUT), nm, 'deco', allow={'窗框', '标题底板', '人物', '网点'})
    for i, (x, y, L, r_, col) in enumerate(((pa + 2.4, wt - 5.2, 1.8, 20, CR_B), (pc - 3.0, wt - 2.75, 1.8, -30, GOLD_F), (pa + 1.2, wbm + 33.0, 1.6, 60, CR_B), (pc - 2.2, wbm + 37.0, 1.6, 30, GOLD_F))):
        F.add(confetti(x, y, L, r_, col), '彩带纸%d' % (i + 1), 'deco')


# ============================================================================================
# 背面第六版（10-20 用户："不只是换个皮哦，注意排版和元素搭配。学习芙宁娜的方案，仔细观察并找找目前我们自己的不足之处"）
# 和芙宁娜并排看出来的五个不足 → 这一版的做法：
#   1. 人物太小、整个关在窗里 → 人物放大（占卡高约 45%），整个画在窗框前面，手、头发越出窗框（芙宁娜的腿、披风、吉祥物都越出去）。
#   2. 窗框太重（粗绿带 + 奶油带 + 白点 + 帘子蝴蝶结 + 长花藤）→ 窗框只要一道半透明白带 + 一道细线；帘子改薄纱、不系结；花藤只在两肩各一小段。
#   3. 上下切成一摞（slogan / 横幅 / 窗 / 空隙 / 标题 / 落款）→ 标题底板压住窗的下沿，人物站在窗底的草地上、脚就在标题上方，三层连成一个整体。
#   4. 装饰一样响（每颗星、每朵小花都是白边 + 深描边的贴纸，红色点缀十几处）→ 背景上的星和彩带纸改成浅色、不描边、半透明；主题色（玫瑰的红）只用在顶饰和两肩两朵小花。
#   5. 窗里底子太花（玫瑰的半透明袖子透出点点花纹）→ 窗里改成干净的浅色渐变 + 人物身后一团柔光，不铺花纹。
FACE = {'玫瑰': 1375, '提裙': 890, '飘浮': 1122}          # 立牌原图里脸的竖中线（px，放大头部加 50 px 细网格量的：玫瑰 睁眼 1275 / 眨眼 1500 / 嘴和下巴 1360；提裙 两眼 750、1010，嘴 900）
# 10-20 用户："这张插画明显偏右……视觉重心在面部的那一条中线上" → 按脸的中线对到轴上（她们都看镜头），不按图片外框
# 玫瑰往左伸的手臂有身高的 39%：脸居中时手要离中裁线 ≥ 2.5 mm，最多 54.5 高；手越过面板左线一点（破框）
# 10-20 用户又说："玫瑰比官方的小一大截，撑不起画面……左右出框没关系"；"提裙好单薄……微微逆时针旋转然后放大"；"玫瑰整体视觉稍稍偏左，需要适当向右移动"
#   → 放大到芙宁娜那样的占比，左右越出卡片就让卡片边缘裁掉（手指出血）；脚落在标题底板上方（不挡脚：玫瑰鞋底 100.4、提裙 100.6，底板 101.6）
#   h：按原图高缩放到多少 mm；face_dx：脸中线离轴（玫瑰往左伸的手臂有分量，脸往右放一点才平衡）；head：头顶的高；rot：逆时针转多少度（绕脸转）
FIGS6 = {'玫瑰': dict(h=68.0, face_dx=2.5, head=32.6, rot=0), '提裙': dict(h=67.0, face_dx=0.0, head=32.6, rot=8), '飘浮': dict(h=68.0, face_dx=0.0, head=32.6, rot=0, credit_at=('r', 1.15, 83.2, .8))}          # 飘浮：脸 = 两眼中点和嘴的中线（原图 x 1870、y 1164 → 抠图 ×0.6 = 1122、420；她仰头看左上）          # head：顶饰飘带尾巴下面留 1 mm 以上，别和头发似碰非碰
FACE_Y = {'玫瑰': 560, '提裙': 760, '飘浮': 420}
PB6 = 101.6          # 第六版标题底板的上沿：就是第五版用户按红线挑好的位置（窗下沿 95.2 + 2.4 + 4.0）。10-20 我一度让它跟着人物的脚、又为了盖住鞋改成 97，用户：「有点挡脚……之前的版本明明已经挑过了」→ 改回来，人物的脚落在底板上方
_ROT = {}
def standee_rot(name, deg):
    """立牌绕脸逆时针转 deg 度（画布跟着扩大）；返回 (数组, 脸在新数组里的 x, y, 头顶那一行)"""
    key = (name, deg)
    if key not in _ROT:
        arr = standee(name); fx, fy = FACE[name], FACE_Y[name]
        if deg:
            M = cv2.getRotationMatrix2D((fx, fy), deg, 1.0); h, w = arr.shape[:2]
            c = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float) @ M.T
            x0, y0 = c[:, 0].min(), c[:, 1].min(); M[0, 2] -= x0; M[1, 2] -= y0
            nw, nh = int(np.ceil(c[:, 0].max() - x0)), int(np.ceil(c[:, 1].max() - y0))
            arr = cv2.warpAffine(arr, M, (nw, nh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            fx, fy = M @ np.array([fx, fy, 1.0])
        top = int(np.where((arr[..., 3] > 40).any(1))[0].min())
        _ROT[key] = (np.ascontiguousarray(arr), fx, fy, top)
    return _ROT[key]
CAT6 = {'玫瑰': 9.8, '提裙': 11.4, '飘浮': 9.8}          # 妲猫猫离轴往左多远（别碰到人物的脚）
CAT_ON = False          # 10-20：底板左上角是圆的，切口要藏住她就只能露到脸（违反「要看到手肘」），先不放

def soft_star(x, y, s, col='#fff6c6', op=.9):
    """背景上的星：浅色、不描边、半透明（芙宁娜背景上的星都是这样，只做陪衬）"""
    return '<g opacity="%s">%s</g>' % (f(op), Q.sparkle(x, y, s, col))

def back6(F, fig, slogan=True):
    g = back_top(F, slogan); ax, X0, half, pa, pb, pc, pe, panel, by, sag, bt = (g[k] for k in ('ax', 'X0', 'half', 'pa', 'pb', 'pc', 'pe', 'panel', 'by', 'sag', 'bt'))
    cfg = FIGS6[fig]
    wt, wbm, wh = by + sag + bt + 1.2 + 3.3 + 5.3, 108.0, 17.4          # 窗的下沿藏到标题底板后面
    win = stage_window(ax, wt, wbm, wh)
    stage = ('<linearGradient id="w6" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="#fdfef4"/><stop offset="1" stop-color="#e9f5cc"/></linearGradient>' % (f(wt), f(wbm))
             + '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#w6)"/>' % (f(ax - wh - 1), f(wt - 4), f(2 * wh + 2), f(wbm - wt + 6))
             + '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#ffffff" opacity=".85"/>' % (f(ax), f(wt + 24), f(wh * .95), f(22))
             + curtain(ax - wh - .5, wt - 2, ax - wh + 6.4, wbm + 1, 'l', TH['curtain'][0], TH['curtain'][1], 'none').replace('<path', '<path opacity=".75"', 1)
             + curtain(ax + wh - 6.4, wt - 2, ax + wh + .5, wbm + 1, 'r', TH['curtain'][0], TH['curtain'][1], 'none').replace('<path', '<path opacity=".75"', 1))
    n = 7; step = 2 * wh / n
    for yy, col, ln in ((wt + 3.6, '#e6f3c0', '#c4df7e'), (wt + 2.2, '#f6fadf', '#d2e79a')):          # 帷幔留着（用户 10-20：叉是去掉那根黄线，不是去掉帷幔），颜色调浅
        d = 'M%s,%s V%s' % (f(ax - wh - 1), f(wt - 5), f(yy)) + ''.join(' A%s,%s 0 0 0 %s,%s' % (f(step * .55), f(step * .55), f(ax - wh + (i + 1) * step), f(yy)) for i in range(n)) + ' L%s,%s V%s Z' % (f(ax + wh + 1), f(yy), f(wt - 5))
        stage += '<path d="%s" fill="%s" stroke="%s" stroke-width=".2"/>' % (d, col, ln)
    stage += meadow(ax, PB6 + 2.4, wh)          # 草地的土丘顶刚好从标题底板上沿露出来
    F.add('<clipPath id="sw6"><path d="%s"/></clipPath><g clip-path="url(#sw6)">%s</g>' % (win, stage), '窗里', 'bg')
    F.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (win, HALO)
          + '<path d="%s" fill="none" stroke="#8cc63f" stroke-width=".3"/>' % win
          + shrink(win, ax, (wt + wbm) / 2, (wh - 1.7) / wh, (wbm - wt - 3.4) / (wbm - wt)).replace('/>', ' fill="none" stroke="#a9d04a" stroke-width=".22"/>'), '窗框', 'bg')          # 外沿一道细绿线 + 白带 + 里面一道细线（芙宁娜：两道细线夹一条浅带）
    # 顶饰 + 两肩各一小段花藤（主题色只用在这里）
    F.add(flower_crest(ax, wt - 5.3, 2.75), '顶饰', 'obj', allow={'人物'})
    F.add(vine([(ax - 5.4, wt - 3.4), (ax - 9.6, wt - 1.8), (ax - 13.4, wt - 2.0), (ax - wh - .4, wt + 1.6), (ax - wh - .9, wt + 6.0)],
               leaves=[(.18, 1.4, 1), (.5, 1.4, -1), (.85, 1.3, 1)], flowers=[(.32, .95, '白'), (.7, 1.1, '蓝')]), '藤左', 'deco', allow={'顶饰', '人物'})
    F.add(vine([(ax + 5.2, wt - 3.2), (ax + 9.4, wt - 1.6), (ax + 13.2, wt - 1.9), (ax + wh + .3, wt + 1.4)],
               leaves=[(.25, 1.3, -1), (.62, 1.4, 1)], flowers=[(.45, .9, '蓝'), (.95, .85, '白')]), '藤右', 'deco', allow={'顶饰', '人物'})
    # 人物：整个画在窗框前面，不裁
    arr, fx, fy, top = standee_rot(fig, cfg['rot']); S_ = cfg['h'] / standee(fig).shape[0]
    XO, YO = ax + cfg['face_dx'] - fx * S_, cfg['head'] - top * S_          # 脸中线在轴右 face_dx；头顶在 head
    body = CC.placed('S6_立牌_%s_%s' % (fig, cfg['rot']), arr, S_, XO, YO)
    clip = '<clipPath id="fig6"><rect x="%s" y="-1" width="%s" height="%s"/></clipPath>' % (f(X0), f(W - X0 + 1), f(H + 2))          # 越出卡片的部分让卡片边缘裁掉（中裁线 / 纸边）
    seen = '<clipPath id="fig6m"><rect x="%s" y="-1" width="%s" height="%s"/></clipPath><g clip-path="url(#fig6m)">%s</g>' % (f(X0), f(W - X0 + 1), f(PB6 + 1.5), CC.img(body))          # 检查只看底板上沿以上露出来的部分
    F.add(clip + '<g clip-path="url(#fig6)"><g opacity="%s">%s</g>%s</g>' % (SHO, CC.img(CC.shifted(CC.flat_shape(body, SHC, tag='s6sh'), .6, .9)), CC.img(body)), '人物', 'hero', allow={'窗框', '窗里', '顶饰', '藤左', '藤右', '标题底板'}, mask=seen)
    # 标题组（E 款）：底板压住窗的下沿，人物站在它上方
    import e_title as ET
    tcx = ax; pb_ = PB6; PHE = 33.2
    ps, _, ph_ = ET.plate('O', tcx, pb_, 36.8, PHE)
    if CAT_ON:
        # 妲猫猫（芙宁娜窗右下角那只吉祥物的位置）：从底板左上角后面探出半身朝她挥手；只露半身、看得到手肘（.69），不翻转
        c_ = PD.SYM['猫_闭眼挥手']; mh = 20.0; mk = mh / c_['h']; mw = c_['w'] * mk; mx = ax - CAT6.get(fig, 9.8) - mw / 2
        edge = max(ET.plate_top_at('O', tcx, pb_, 36.8, PHE, [mx + mw * t / 10 for t in range(11)]))          # 她这一段宽度里底板上沿最低的地方
        my = edge + .8 - mh * .69          # 露出的 69%（看得到手肘）正好到底板上沿下面 0.8，切口整段藏在底板后面
        cat = '<g transform="translate(%s %s) scale(%s)">%s%s%s</g>' % (f(mx), f(my), f(mk), K.ring_copy(c_['svg'], OUT, 2 * (HW + LW) / mk), K.ring_copy(c_['svg'], HALO, 2 * HW / mk), c_['svg'])
        lo = min(ET.plate_top_at('O', tcx, pb_, 36.8, PHE, [mx + mw * t / 10 for t in range(11)]))
        seen = '<clipPath id="cat6m"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath><g clip-path="url(#cat6m)">%s</g>' % (f(mx - 2), f(my - 2), f(mw + 4), f(lo - my + 2), cat)          # 检查只看露在底板外面的那截
        F.add('<clipPath id="cat6"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath><g clip-path="url(#cat6)">%s</g>' % (f(mx - 2), f(my - 2), f(mw + 4), f(edge + .8 - my + 2), cat), '妲猫猫', 'hero', allow={'窗框', '窗里', '人物', '标题底板'}, mask=seen)
    F.add(ps, '标题底板', 'paper', allow={'人物', '妲猫猫'})
    sc, _ = ET.script(tcx, pb_ + 9.6 - .7 - ET.script_height(22.9), 22.9)
    F.add(sc, '花体', 'obj', allow={'标题底板'})
    F.add(ET.sparkle(tcx - 14.6, pb_ + 7.0, .65) + ET.sparkle(tcx + 13.4, pb_ + 7.6, .42) + ET.sparkle(tcx + 14.8, pb_ + 6.0, .7) + ET.sparkle(tcx + 15.7, pb_ + 8.4, .38), '四角星', 'deco', allow={'标题底板'})
    lt, _ = title_chars(tcx, pb_ + 9.6, 30.4 / 1073)
    F.add(lt, '标题字', 'obj', allow={'标题底板'})
    F.add(ET.ribbon(tcx, pb_ + 29.5, 27.0, DATE, 2.0, K.FONT), '日期丝带', 'obj', allow={'标题底板'})
    # 底部云带 + 落款（正反面同一组）
    F.add('<clipPath id="pnl"><path d="%s"/></clipPath><g clip-path="url(#pnl)">%s%s</g>' % (panel, cloud_bank(pa - 2, pc + 2, BANK_V - 3.4, 6, 1.4, '#eef7d6'), cloud_bank(pa - 4, pc + 4, BANK_V - 1.2, 8, 1.2, '#fbfdf0', '#cfe6a0')))
    F.add(footer(ax, FOOT_Y)[0], '落款', 'text')
    # 背景上的点缀：浅色、不描边
    F.add(soft_star(pa + 4.2, wt - 6.2, 1.1) + soft_star(pc - 4.0, wt - 5.6, 1.4, '#ffffff') + soft_star(pc - 2.6, wt + 44, .9, '#ffffff') + soft_star(pa + 2.6, wt + 58, 1.0)
          + soft_star(pa + 3.0, pb_ + 30, .9, '#ffffff') + soft_star(pc - 3.2, pb_ + 28, 1.1)
          + confetti(pa + 2.0, wt + 20, 1.5, 40, '#fff6c6').replace('/>', ' opacity=".8"/>') + confetti(pc - 2.6, wt + 30, 1.5, -30, '#ffffff').replace('/>', ' opacity=".8"/>'))

STYLE = 6          # 背面用第几版的排法（5 = 舞台窗 + 人物关在窗里；6 = 学芙宁娜重排）

def build(fig, slogan=True):
    set_theme(fig)
    F = Face('竖条S5', '贴纸派对·竖条·第五版·%s' % fig)
    slots = strip_left(F); back(F, fig, slogan)          # back6（细线窗框、窗延到标题后面）用户 10-20 觉得下边界太靠下、不如第五版饱满，留着备查
    return F, slots

if __name__ == '__main__':
    args = sys.argv[1:] or ['竖琴']; sl = '--no-slogan' not in args; Q_ON = '--no-q' not in args
    for fig in [a for a in args if not a.startswith('--')]:
        F, slots = build(fig, sl)
        P.export(F, slots, '贴纸派对_竖条_第%s版_%s%s%s' % ('六' if STYLE == 6 and fig in FIGS6 else '五', fig, '' if sl else '_无slogan', '' if Q_ON else '_无Q版'), defs=PD.DEFS + FONT_DEFS, cut=CUT, cover_max=.35)
