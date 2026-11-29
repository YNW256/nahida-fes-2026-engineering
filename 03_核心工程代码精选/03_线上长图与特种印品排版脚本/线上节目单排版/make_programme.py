#!/usr/bin/env python3
"""线上生日会节目单长图（10-26）：用户选了早期方向稿里的 1「航班屏」（现场与线上物料/长图/make_long.py 的 t1），内容换成最新的节目单。
内容以开场前「叶幕降临」里的时刻表为准（05_动效工程/src/preshow/common.ts 的 CHAPTERS，10-26 夜按用户朋友的建议重排）：
  按主线城市分章，车次只在每章第一行写（须弥号 / 北京号 …… / 回到须弥的大合唱也是须弥号）；
  节目：主线写「主线·城市」，主线和叶间来信以外都加书名号；不写「旅叶知微」（它既是活动名也是主线名，观众会糊涂）；
  状态只是装饰：夙愿「检票」，其余「正点」。
长图有地方，所以时刻表里为了 8 格缩写的两个名字写全（《还是纳西妲最可爱》《MinecraftDa's travel》），节目形式（成片报幕卡票面上的那行）写在节目名下面。
时刻从成片时间码表算（20_成片 里最新的 时间码表_保守版（…）.csv）：开演在成片 605.5 秒处（开场前 10 分钟之后），START 是开演的钟点。
  python3 make_programme.py [--start 20:00] [长图] [套图]      （不写就两样都出）
宽 1080 单位，出 2160 px。
套图（10-26 用户：「我还需要一个切图重排的版本」）照一图流 / 抖音征集的重排套图，比例按用户说的 9:16（1080 × 1920 单位 = 2160 × 3840 px），
  第一页是撑满的封面，后面每页放整章、上下居中、行距放开（只放间距，字不放大：长节目名会撞状态栏），最后一页带航线和收尾绿带。
"""
import csv, os, sys
from PIL import Image
ME = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(ME, '输出')          # 不叫 HERE：from vis import * 会把 HERE 盖成 vis 自己的目录
MAT = os.path.join(os.path.dirname(ME), '现场与线上物料')
sys.path[:0] = [MAT, os.path.join(MAT, '长图')]
from vis import *
import vis as V
import make_long as L                     # 航班屏的翻牌、多字号同基线、绿带、点线
import glob
CSV = sorted(glob.glob('<正片主目录>/20_成片/时间码表_保守版（*）.csv'))[-1]          # 20_成片 里最新的那份（正片换版时旧的挪进 _旧）
OPEN_AT = 605.5                           # 开演（嘉宾口播开始）在成片里的秒数
START = sys.argv[sys.argv.index('--start') + 1] if '--start' in sys.argv else '20:00'

# (车次, [(成片段号, 节目, 形式), ...])
CHAPTERS = [
    ('须弥号', [('03', '《夙愿》', '开场曲')]),
    ('北京号', [('06', '主线·北京', '主线剧情'), ('08', '《双份月亮》', 'MMD 动画·送过纳西妲的生日蛋糕'), ('10', '《十里花入梦》', '原创曲·MMD'), ('12', '叶间来信', '来信展示'),
               ('14', "《MinecraftDa's travel》", '动画·音乐')]),
    ('重庆号', [('18', '主线·重庆', '主线剧情'), ('20', '《还是纳西妲最可爱》', 'MMD 舞蹈'), ('23', '叶间来信', '来信展示'), ('25', '《虚空终端》', '动画')]),
    ('上海号', [('29', '主线·上海', '主线剧情'), ('31', '《蜜糖的曲调》', '原创音游'), ('33', '《花与书》', '原摄'), ('36', '叶间来信', '来信展示'), ('38', '《花神音游祭》', '音游接力')]),
    ('成都号', [('42', '主线·成都', '主线剧情'), ('44', '《一千年以后》', '填词·翻唱·混剪'), ('47', '叶间来信', '来信展示'), ('49', '《我不曾忘记》', 'MC 红石音乐·改编版')]),
    ('黄山号', [('53', '主线·黄山', '主线剧情'), ('55', '叶间来信', '来信展示'), ('57', '《人是猫》', '手书'), ('59', '《森林之梦》', '原创曲')]),
    ('须弥号', [('61', '《大合唱》', '结束曲')]),
]
ROUTE = [('SMR', '须弥'), ('PEK', '北京'), ('CKG', '重庆'), ('SHA', '上海'), ('CTU', '成都'), ('TXN', '黄山'), ('SMR', '须弥')]
CREDIT = '插画 @主视觉画师　|　第四届纳西妲生日会制作组 出品'
NOTE = '本活动为同人企划，与《原神》官方无关；《原神》素材的权利归米哈游所有'

def clocktime(seg_start):
    """成片里的时间码 → 当晚的钟点（四舍五入到分，和票面上的写法一样）"""
    h, m, s = seg_start.split(':'); sec = int(h) * 3600 + int(m) * 60 + float(s.split('.')[0]) + int(s.split('.')[1]) / 60
    h0, m0 = map(int, START.split(':')); t = h0 * 60 + m0 + round((sec - OPEN_AT) / 60)
    return '%02d:%02d' % (t // 60, t % 60)
STARTS = {r['段']: r['开始'] for r in csv.DictReader(open(CSV, encoding='utf-8-sig'))}

T = L.T
XT, XR, XN, XE = 64.0, 258.0, 404.0, 1016.0          # 时间 / 车次 / 节目 / 右边
RH, CG = 122.0, 30.0                                 # 一行高、章与章之间多空的
FK = .86                                             # 翻牌缩到 86%：160 × 79

# ---- 第二版从 Coser 出席确认、一图流借来的（色调和风格不变）----------------------------------------
# 城市大字：Coser 图背后的城市大字，这里放在每一章背后、靠右，浅到只是一层底（只有一行的须弥号不放）
CITY_C, CITY_S = '#e3efc1', 210.0
SKYLINE = '--names' not in sys.argv          # 第三版默认用城市剪影；--names 回到第二版的城市大字
GOLD, PALE = '#ffe169', '#fcffee'                    # 四叶星的暖黄（纳西妲金饰）和白，和 Coser / 一图流同一套
LIB = '<美术素材库>/03平面素材/'
_SPARK = None
def spark(cx, cy, size, fill=GOLD, rot=0):
    """四叶星（照 make_coser.spark）：素材库「四叶印（空心）」外轮廓填实，白边 + 细绿线"""
    global _SPARK
    if _SPARK is None:
        import re
        d = re.search(r' d="([^"]+)"', open(LIB + '四叶印/四叶印（空心，矢量）.svg', encoding='utf-8').read()).group(1); _SPARK = d[:d.upper().index('Z') + 1]
    k = size / 139.66; w1 = 2 * size * .085 / k; w2 = w1 + 2 * size * .045 / k
    return ('<g transform="translate(%s %s) rotate(%s) scale(%s) translate(-69.83 -69.83)"><path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
            '<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/><path d="%s" fill="%s"/></g>') % (f(cx), f(cy), f(rot), '%.5f' % k, _SPARK, G, G, f(w2), _SPARK, PALE, PALE, f(w1), _SPARK, fill)
def cat_sticker(pose, x, bottom, h):
    """妲猫猫贴纸（照 make_coser.cat）：白边 + 细绿线，左下角在 (x, bottom)。不翻转"""
    c_ = V.M.SYM['猫_' + pose]; k = h / c_['h']; r = 7.0
    return '<g transform="translate(%s %s) scale(%s)">%s%s%s</g>' % (f(x), f(bottom - h), '%.5f' % k, K.ring_copy(c_['svg'], G, 2 * (r + 2.2) / k), K.ring_copy(c_['svg'], PALE, 2 * r / k), c_['svg']), c_['w'] * k


NS = {}                                              # 每章第一行的序号
_n = 0
for _k, (_t, _rows) in enumerate(CHAPTERS): NS[_k] = _n; _n += len(_rows)

def cols(y):
    """表头：只写中文（第三版）；返回表头线下沿"""
    o = [T(s_, x, y, 21, INK2, a, 600, .3) for s_, x, a in (('时间', XT, 'start'), ('车次', XR, 'start'), ('节目', XN, 'start'), ('状态', XE, 'end'))]
    return o + [line(XT, y + 20, XE, y + 20, G, 2)], y + 30

def table(ks, y, rh=RH, cg=CG):
    """第 ks 章（CHAPTERS 的下标）从 y 往下排；返回 (svg 片段, 末尾 y)"""
    o = []
    for j, k in enumerate(ks):
        train, rows = CHAPTERS[k]
        if j: o.append(line(XT, y + cg / 2, XE, y + cg / 2, SPL, 2)); y += cg
        y_first = y
        if len(rows) > 1 and SKYLINE:          # 第三版：这一站的城市剪影（正片的城市景，prep_skylines.py 压成浅绿）垫在这一章底下，底边落在章末那条分隔线上
            sp = os.path.join(ME, '素材', '天际线_%s.png' % train[:2]); sw, sh = Image.open(sp).size; hh = sh * W / sw
            o.append('<image href="%s" x="0" y="%s" width="%s" height="%s" preserveAspectRatio="none"/>' % (V.url(sp), f(y + len(rows) * rh + cg / 2 - hh), f(W), f(hh)))
        elif len(rows) > 1:
            o.append(T(train[:2], XE + 24, y + len(rows) * rh / 2 + CITY_S * .36, CITY_S, CITY_C, 'end', 700, .04))
        for i, (seg, name, form) in enumerate(rows):
            n = NS[k] + i + 1; now = n == 1; cy = y + rh / 2; ty = cy - RH / 2          # 行里的字按原来的行高排、整行上下居中
            if now or k == len(CHAPTERS) - 1: o.append(rr(XT - 24, y + 10, XE - XT + 48, rh - 20, 24, '#ffffff', ' opacity=".62"'))          # 首尾两趟须弥号都垫底板
            o.append(group(L.clock(0, 0, clocktime(STARTS[seg]), 'r%d' % n), XT, cy - 46 * FK, FK))
            o += [T(name, XN, ty + 60, 36, G, w=700, ls=.02), L.run(XN + 1, ty + 97, [('%02d' % n, 22, '#9cc43a', 700, 0, .08), (form, 22, INK2, 600, 16, .12)])]
            o.append((rr(XE - 116, cy - 25, 116, 50, 25, G) + T('检票', XE - 58, cy + 9, 24, CR, 'middle', 600, .1)) if now else (circle(XE - 66, cy, 5.5, 'none', G, 2.4) + T('正点', XE, cy + 8, 23, G, 'end', 500, .1)))
            if i < len(rows) - 1: o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="3" stroke-dasharray=".1 11" stroke-linecap="round" fill="none"/>' % (f(XN), f(y + rh), f(XE), SP))
            y += rh
        # 车次：一章一块牌子，下面一根轨道串起这一章的每一行（一站一站停过去）
        px, pw, ph = XR, 116.0, 46.0; cx = px + pw / 2; c0 = y_first + rh / 2
        if len(rows) > 1:
            o.append(line(cx, c0, cx, y - rh / 2, SP, 4))
            o += [circle(cx, y_first + rh * (i + .5), 7, CR, G, 3) for i in range(1, len(rows))]
        o += [rr(px, c0 - ph / 2, pw, ph, ph / 2, G), T(train, cx, c0 + 9, 25, CR, 'middle', 700, .08)]
    return o, y

def route(ya):
    """航线：须弥出发，经过五座城市，回到须弥（终点是一片叶子；10-26 用户：太阳圈去掉）。ya 是两端的高度，弧顶高 75，字到 ya + 100"""
    x0, x1 = 120.0, 960.0
    q = lambda u: ((1 - u) ** 2 * x0 + 2 * u * (1 - u) * 540 + u * u * x1, (1 - u) ** 2 * ya + 2 * u * (1 - u) * (ya - 150) + u * u * ya)
    o = ['<path d="M%s,%s Q540,%s %s,%s" fill="none" stroke="%s" stroke-width="7" stroke-dasharray=".1 21" stroke-linecap="round"/>' % (f(x0), f(ya), f(ya - 150), f(x1), f(ya), G)]
    for j, (code, city) in enumerate(ROUTE):
        px_, py_ = q(j / 6.0)
        if j < 6: o.append(circle(px_, py_, 13 if j == 0 else 11, G))
        dy = 12 if j == 6 else 0          # 终点的叶子大，字往下让一点
        o += [T(city, px_, py_ + 58 + dy, 26, G, 'middle', 700, .1), T(code, px_, py_ + 90 + dy, 18, INK2, 'middle', 600, .2)]
    return o + [leaf(x1, ya - 4, 92, -40, G), spark(x1 + 52, ya - 64, 34, GOLD, 10)]

FOOT = 236.0
def footer(yb, ch=220.0):
    """收尾绿带。10-26 用户：条形码去掉 → 试过中轴居中，用户：「我还是喜欢底部的左右排布」。
    所以还是左字标、右边署名和免责；没了条形码，右边两行字和字标上下居中对齐（原来字贴在右下角，右上空一块）。
    妲猫猫从绿带后面正中探出上半身挥手（一图流的 cat_peek：露出身高的 69%，看得到手肘）"""
    Ht = yb + FOOT; cs, cw = cat_sticker('挥手', 0, 0, ch); mid = yb + FOOT / 2 + 4
    return ['<g transform="translate(%s %s)">%s</g>' % (f(540 - cw / 2), f(yb + ch * .31 + 6), cs), horizon(0, W, yb, Ht, 6),
            '<g fill="#76a903">%s</g>' % K.halftone(0, W, yb + 12, Ht, pitch=9, rmax=3.4, fade=150), wordmark(160, mid, 190, G, CR),
            T(CREDIT, XE, mid - 6, 20, CR, 'end', 600, .04), T(NOTE, XE, mid + 30, 17, CR, 'end', 500, .04)]

SUB = '10月27日 %s 开演' % START                     # 10-26 用户：「去掉B站首播四个字哦」
def page():
    # 顶部（第三版精简，用户：「顶部信息比较杂，还有些重复」）：一个标题（绿带里的「节目单」），活动名一行，时间只写一次；
    # 去掉了「出发 DEPARTURES」（和节目单抢标题）、NHD 1027、第二遍日期，表头也不再中英双写
    o = [None, L.band(0, 300, 'h'), logo(XT, 44, 46, True), L.run(XT - 2, 226, [('节目单', 124, CR, 700, 0, .06), ('PROGRAMME', 34, CR, 600, 28, .3)]),
         T('第四届纳西妲生日会', XT, 398, 54, G, w=700, ls=.06), T(SUB, XT + 2, 454, 30, INK2, w=500, ls=.06),
         char('all_char', 870, 522, 430), spark(590, 322, 46, GOLD, 12), spark(498, 448, 26, PALE, -10), spark(706, 300, 36, GOLD, -8)]
    c, y = cols(548); o += c
    t, y = table(range(len(CHAPTERS)), y); o += t
    ya = y + 190; o += route(ya)
    yb = ya + 214; Ht = yb + FOOT
    o[0] = lattice(0, 0, W, Ht, 540, CRD, CR, 64.0, 'pg')
    return ''.join(x for x in o if x), Ht, footer(yb)

# ---- 重排套图 ------------------------------------------------------------------------------------
PH = 1920.0                                          # 9:16（10-26 用户：「这个不那么长，9:16可能更合适」）
SAFE = (240.0, 1680.0)                               # 封面要能居中裁成 3:4（小红书缩略图）：上下各切掉 240，标题、人物、活动名和时间都要在这一段里，
                                                     # logo、页码、航线算次要可以在外面。用户 10-26：「我刚刚说的3:4裁切，只是对封面的要求」——内页不管
SETS = [[0, 1, 2], [3, 4], [5, 6]]                   # 封面之后三页：须弥+北京+重庆 / 上海+成都 / 黄山+回须弥（带收尾）
RH_S, CG_S = 140.0, 44.0                             # 套图行距放开（只放间距，字不放大：长节目名会撞状态栏）
BAND_S = 200.0

def dots(cur, total, y):
    """页码：右上角一排小圆点，当前页实心"""
    return ''.join(circle(XE - (total - 1 - i) * 30, y, 8, CR, extra='' if i == cur else ' opacity=".42"') for i in range(total))

CHAR_H = 1090.0                                      # 用户：「切图版的纳西妲主视觉图实在太小了，可以出边界，但视觉重心尽量居中」
CHAR_CX = .495                                       # all_char 不透明部分的面积重心在外框里的横向位置（量的，见进度.md）
def cover(total):
    """封面：标题、活动名、开演时间都放进绿带（3:4 安全区 240 以下），下面整块给人物：放大到左右出边，面积重心对准页面中线；航线在安全区外"""
    cw = charw('all_char', CHAR_H); cb = 1690.0
    o = [lattice(0, 0, W, PH, 540, CRD, CR, 64.0, 'cv'), L.band(0, 640, 'cv'), logo(XT, 56, 52, True), dots(0, total, 82),
         L.run(XT - 4, 410, [('节目单', 176, CR, 700, 0, .06), ('PROGRAMME', 40, CR, 600, 30, .3)]),
         T('第四届纳西妲生日会', XT, 508, 58, CR, w=700, ls=.06), T(SUB, XT + 2, 570, 38, CR, w=500, ls=.06),
         char('all_char', 540 + (.5 - CHAR_CX) * cw, cb, CHAR_H),
         spark(120, 760, 62, GOLD, 12), spark(178, 850, 30, PALE, -10), spark(980, 1500, 48, GOLD, -8), spark(1010, 1410, 26, PALE, 8)]
    o += route(1800)
    return ''.join(o)

def content(p, total):
    ks = SETS[p - 1]; last = p == total - 1
    _, h_t = table(ks, 0, RH_S, CG_S)                            # 先在 0 处排一遍量高度
    hh = 21 + 30 + 8 + h_t                                       # 表头（字的基线 21、线 30）+ 表
    top, bot = BAND_S, PH - 60
    if last: bot = PH - FOOT - 330                               # 最后一页底下留给大妲猫猫探头（用户：「最后一张妲猫猫太小」）
    y0 = top + max(40, (bot - top - hh) / 2)
    o = [lattice(0, 0, W, PH, 540, CRD, CR, 64.0, 'p%d' % p), L.band(0, BAND_S, 'b%d' % p), logo(XT, 40, 40, True),
         L.run(XT - 2, 150, [('节目单', 76, CR, 700, 0, .06), ('PROGRAMME', 24, CR, 600, 22, .3)]), dots(p, total, 70)]
    c, y = cols(y0 + 21); o += c
    t, y = table(ks, y + 8, RH_S, CG_S); o += t
    if last:
        o += [spark(150, PH - FOOT - 150, 54, GOLD, -10), spark(930, PH - FOOT - 220, 40, GOLD, 12), spark(880, PH - FOOT - 110, 26, PALE, -6)]
        o += footer(PH - FOOT, 470.0)
    return ''.join(o)

def crop34(png):
    """3:4 居中裁切的样子（小红书缩略图），只给自己检查用"""
    im = Image.open(png); w, h = im.size; ch = round(w * 4 / 3); y = (h - ch) // 2
    return im.crop((0, y, w, y + ch))

W = 1080.0
if __name__ == '__main__':
    both = not ({'长图', '套图'} & set(sys.argv))
    if both or '长图' in sys.argv:
        body, h, ft = page()
        png = V.shoot(os.path.join(OUT, '节目单长图（开演%s）.png' % START.replace(':', '')), body + ''.join(ft), 0, 0, W, h, 2160)
        print(png, h)
    if both or '套图' in sys.argv:
        d = os.path.join(OUT, '重排套图（9：16）'); os.makedirs(d, exist_ok=True); total = len(SETS) + 1; pngs = []
        for p in range(total):
            pngs.append(V.shoot(os.path.join(d, '节目单（重排%02d）.png' % (p + 1)), cover(total) if p == 0 else content(p, total), 0, 0, W, PH, 2160)); print(pngs[-1])
        ims = [Image.open(x).convert('RGB') for x in pngs]; tw = 540; th = round(tw * PH / W); gap = 30
        sheet = Image.new('RGB', (gap + total * (tw + gap), th + 2 * gap), (255, 255, 255))
        for i, im in enumerate(ims): sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + i * (tw + gap), gap))
        sheet.save(os.path.join(OUT, '总览（重排套图）.jpg'), quality=90); print('总览', sheet.size)
        crop34(pngs[0]).convert('RGB').resize((810, 1080), Image.LANCZOS).save(os.path.join(OUT, '封面3比4裁切预览.jpg'), quality=90); print('封面 3:4 预览')
    for seg_rows in CHAPTERS:
        print(seg_rows[0], [(clocktime(STARTS[s]), nm) for s, nm, _ in seg_rows[1]])
