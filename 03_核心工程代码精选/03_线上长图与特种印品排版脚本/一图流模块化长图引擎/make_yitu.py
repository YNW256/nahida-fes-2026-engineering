# -*- coding: utf-8 -*-
"""上海主会场 10.24 线下活动「一图流」长图（2160 宽，竖长图）。
    python3 make_yitu.py                  按 MODULES 的顺序出整张长图 + 每个模块一张切图
    python3 make_yitu.py 去掉 入场须知 Coser   临时去掉几个模块再出（不改文件）
用户 2026-10-17：参考别家（布洛妮娅生日会）的一图流，风格用 Coser 出席确认那一套；资料是主办的企划书（纳西妲生日会线下企划-2.pdf）；
  "只做上海24日的吧先"（主办）；"上海那个扭蛋机得带上，奖品就是无料那些可以加上杯垫香卡"（主办）；
  "内容和长度方面现在还不完全确定，可能要拿给主办确认。所以先往长了排，把各种模块做成可以增删的"（用户）。
做法：
  头图照 Coser 出席确认的版式（2160 × 2880 一整屏：渐变 + 放射线 + 大四叶印 + 网点，城市两个大字在头两侧，人物垫粗白边、细绿线、硬投影，
    下面斜 -3° 的主绿色带加斜纹边，妲猫猫从色带后面探出半身，四叶星两黄两白）；人物用线下活动那张抬头插画（上海详情长图头部同一张，@主视觉画师）。
  下面每个模块一块：暖黄斜条标题（Coser 图里「出席确认」那条）+ 深绿英文胶囊（「COSER」那个）+ 奶白圆角卡片（细绿线、硬投影）。
  模块之间互不依赖，MODULES 里删一行就少一块，编号自动重排；整张高度按内容自动算。
  文字一律阿里妈妈方圆体（最圆）；颜色只用 Coser 那套：三档绿、浅绿白、暖黄点缀。
信息出处：企划书第 3–5、10–16 页（流程、票档、无料、集章、美陈）；场地、交通、着装和场内规范取自用户做的上海详情长图；扭蛋机取自主办的聊天。
  主办 10-18 看过第一版后改的：世界树上挂四叶草；扭蛋奖池分四档；手幅不在入场礼里了，改成集章集满给手幅 + 香片；
  问答、猜歌和小游戏挑战都给妲猫猫贴纸；厨力展示去掉；上海场加杯垫任务（关注合作公众号，限量 100）。
  拿不准、要主办确认的写在 TODO 里（脚本最后会打印出来）。
  python3 make_yitu.py 预览 扭蛋机 页脚   只排这几块看效果，出 输出/_预览.png"""
import os, re, sys, json, math, hashlib, subprocess
import numpy as np, cv2
from PIL import Image
ME = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ME)
sys.path.insert(0, os.path.join(ROOT, '工具')); sys.path.insert(0, os.path.join(ROOT, '线上_Coser出席确认'))
import kit as K
import make_coser as C          # 同一套版式：字的量法（ink / put / size_for）、四叶星、妲猫猫、放射线、四叶印、各种滤镜
Image.MAX_IMAGE_PIXELS = None

W = 2160
SRC = os.path.join(ME, '素材'); CACHE = os.path.join(SRC, '_缓存'); OUT = os.path.join(ME, '输出')
for d in (SRC, CACHE, OUT): os.makedirs(d, exist_ok=True)
LIB = '<美术素材库>/'
DL = os.path.expanduser('<本地下载目录>/')
GREEN, DEEP, DARK, EDGE_C, PALE, PAPER = C.GREEN, C.DEEP, C.DARK, C.EDGE_C, C.PALE, C.PAPER
GOLD, GOLD2 = C.GOLD, C.GOLD2
TXT, SUB = '#2d5506', '#5b7d1f'          # 卡片里的正文、次要说明
F = "'Alimama FangYuanTi VF'"
CARD_X = 120                              # 卡片离左右两边

# ---- 要主办确认的（出图时打印） -------------------------------------------------------------------
TODO = [          # 10-18 用户答过：时间照图上现在的（13:00–18:30，合作票务活动页写的是 13:30–18:30）、场地没换、票价没问题、扭蛋机会先不写
    '报名方式第一步写了"在合作票务小程序搜索「旅叶知微」"，没实际搜过，搜不到要改',
    '扭蛋机：现场是摇杆抓扭蛋的机器，图上画的是转旋钮的扭蛋机、第二步写"转动旋钮"——做完扭蛋机 KT 板后可以照实物重画',
    '世界树上挂的四叶草是哪一款：图上先拿四叶印 4 示意',
    '扭蛋二等奖立牌、大奖钥匙扣按贤者礼遇那两样画的；参与奖的"普通贴纸"放的是两张表情贴纸',
    '杯垫任务：合作公众号场方还没定，图上写"关注场方合作公众号""以现场公布为准"，定了可以加名字或二维码',
    '人形立牌：企划书写 4 个，素材里是 6 款，图上 6 款都放了、没写数量',
    '流程表里三个时段标了"上海签售时间"，不知道指什么，图上没写',
    '到场 Coser 现在只有Coser C一位',
]

# ---- 小工具 ---------------------------------------------------------------------------------------
def fv(w=600): return "font-variation-settings:'wght' %d,'BEVL' 100" % w
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;')
def uri(p): return 'file://' + p

def _key(*a): return hashlib.md5(repr(a).encode()).hexdigest()[:10]
def sticker(src, width, ring=16, edge=7, crop=None, radius=None, opaque=False, close=None, opened=0, thresh=110, alpha=None, circle=None):
    """一件东西做成贴纸：抠出来的图（或长方形的图，圆角 radius）外面垫一圈浅绿白边（ring）和一道细绿线（edge），宽 width（不含白边）。
    返回 (路径, 画布宽, 画布高, 白边加绿线一共多宽)。硬投影在 CSS 里加（.stk）。结果按参数缓存在 素材/_缓存/"""
    pad = ring + edge + 6; k_ = _key(src, os.path.getmtime(src), width, ring, edge, crop, radius, opaque, close, opened, thresh, alpha, circle)
    out = os.path.join(CACHE, 'stk_%s.png' % k_)
    if os.path.exists(out):
        im = Image.open(out); return out, im.width, im.height, pad
    im = Image.open(src)
    if crop: im = im.crop(crop)
    im = im.convert('RGBA')
    if circle:          # 圆形的东西（杯垫）：印刷稿是带出血的正方形，按成品直径占画布的比例切圆
        a = np.zeros((im.height * 4, im.width * 4), np.uint8); cv2.circle(a, (im.width * 2, im.height * 2), int(im.width * 2 * circle), 255, -1)
        im.putalpha(Image.fromarray(cv2.resize(a, im.size, interpolation=cv2.INTER_AREA)))
    elif opaque or radius is not None:
        im.putalpha(255)
    a0 = np.asarray(im)[..., 3]; ys, xs = np.where(a0 > 8); im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    h = round(im.height * width / im.width); im = im.resize((width, h), Image.LANCZOS)
    if radius is not None:          # 长方形的图：按成品尺寸切圆角
        m = np.zeros((h * 4, width * 4), np.uint8); r4 = int(radius * 4)
        cv2.rectangle(m, (r4, 0), (width * 4 - r4, h * 4), 255, -1); cv2.rectangle(m, (0, r4), (width * 4, h * 4 - r4), 255, -1)
        for cx, cy in ((r4, r4), (width * 4 - r4, r4), (r4, h * 4 - r4), (width * 4 - r4, h * 4 - r4)): cv2.circle(m, (cx, cy), r4, 255, -1)
        m = cv2.resize(m, (width, h), interpolation=cv2.INTER_AREA); arr = np.asarray(im).copy(); arr[..., 3] = (arr[..., 3].astype(np.float32) * m / 255).astype(np.uint8); im = Image.fromarray(arr)
    can = Image.new('RGBA', (width + 2 * pad, h + 2 * pad), (0, 0, 0, 0)); can.alpha_composite(im, (pad, pad))
    a = np.asarray(can)[..., 3]; b = (a > thresh).astype(np.uint8) * 255
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))
    if opened: core = cv2.morphologyEx(b, cv2.MORPH_OPEN, el(opened)); b = cv2.bitwise_or(core, cv2.bitwise_and(b, cv2.dilate(core, el(opened))))
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, el(close if close is not None else max(3, ring)))
    d = cv2.dilate(b, el(ring)) if ring else b
    n, lab, st, _ = cv2.connectedComponentsWithStats(255 - d, connectivity=4)
    for i in range(1, n):
        x_, y_, w_, h_, area = st[i]
        if x_ > 0 and y_ > 0 and x_ + w_ < d.shape[1] and y_ + h_ < d.shape[0]: d[lab == i] = 255
    sm = lambda m_, s: np.clip((cv2.GaussianBlur(m_, (0, 0), s).astype(np.float32) / 255 - .5) / .12 + .5, 0, 1)
    dr = sm(d, max(1.2, ring * .18)); e = sm(cv2.dilate((dr > .5).astype(np.uint8) * 255, el(edge)), 1.1) if edge else dr * 0
    lay = np.zeros(a.shape + (4,), np.float32)
    def over(rgb, al):
        nonlocal lay
        src_ = np.zeros_like(lay); src_[..., :3] = rgb; src_[..., 3] = al
        oa = src_[..., 3:] + lay[..., 3:] * (1 - src_[..., 3:]); lay[..., :3] = (src_[..., :3] * src_[..., 3:] + lay[..., :3] * lay[..., 3:] * (1 - src_[..., 3:])) / np.maximum(oa, 1e-6); lay[..., 3:] = oa
    hexrgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    if edge: over(hexrgb(EDGE_C), e)
    over(hexrgb(PALE), dr)
    arr = np.asarray(can).astype(np.float32); over(arr[..., :3], arr[..., 3] / 255)
    res = np.dstack([lay[..., :3], lay[..., 3] * 255]).clip(0, 255).astype(np.uint8); Image.fromarray(res, 'RGBA').save(out)
    return out, res.shape[1], res.shape[0], pad

def stk(src, width, cls='', style='', **kw):
    """贴纸放进 HTML：img 的外框就是东西本身的范围（白边和绿线往外伸，用负边距抵掉，不占排版位置）"""
    p, w_, h_, pad = sticker(src, width, **kw)
    return '<img class="stk %s" src="%s" width="%d" height="%d" style="margin:%dpx;%s">' % (cls, uri(p), w_, h_, -pad, style)

def lift_alpha(src, lo=24):
    """线下活动那张插画的透明底带一圈很淡的柔光：透明度 lo 以下的去掉（垫白边以后柔光是多余的），半透明的披帛照留"""
    k_ = _key(src, os.path.getmtime(src), lo); out = os.path.join(CACHE, 'clean_%s.png' % k_)
    if not os.path.exists(out):
        im = Image.open(src).convert('RGBA'); arr = np.asarray(im).copy(); a = arr[..., 3].astype(np.float32)
        arr[..., 3] = np.clip((a - lo) * 255 / (255 - lo), 0, 255).astype(np.uint8); Image.fromarray(arr).save(out)
    return out

# ---- 素材 -----------------------------------------------------------------------------------------
P = dict(
    hero=LIB + '02插画/线下活动大屏原图/大屏229384984.png',          # 抬头插画的透明底人物（7680 × 4320）
    suitcase=LIB + '02插画/主视觉图原图/人物.png',                      # 行李箱那张的人物（15 cm 立牌就是它）
    badge1=DL + '生日会物料_各款最新版原图/01_吧唧_款一.png', badge2=DL + '生日会物料_各款最新版原图/02_吧唧_款二.png', badge3=DL + '生日会物料_各款最新版原图/03_吧唧_款三.png',
    nfc=DL + '生日会物料_各款最新版原图/04_Q版卡片.png', bag=DL + '生日会物料_各款最新版原图/05_透明手提袋.png', keychain=DL + '生日会物料_各款最新版原图/06_钥匙扣礼盒.png',
    ticket=LIB + '05印制品/门票/门票（展示）.png',
    banner=LIB + '05印制品/手幅/手幅（印刷）.png',
    stampcard=LIB + '05印制品/集章卡/集章卡（印刷）.png',
    band=ROOT + '/会场物料_新厂商_整理_20261012/3_手环/B款_主绿/RGB/',
    card1=ROOT + '/会场物料_新厂商_整理_20261012/1_小卡/RGB/小卡1_正面_启程近景（54×85mm，含出血共60×91，RGB）.png',
    card2=ROOT + '/会场物料_新厂商_整理_20261012/1_小卡/RGB/小卡2_正面_林间相片（54×85mm，含出血共60×91，RGB）.png',
    coaster=ROOT + '/会场物料_新厂商_整理_20261012/6_杯垫/RGB/',
    scent=LIB + '05印制品/香片小卡/香片小卡（印刷）.png',
    stickers=LIB + '05印制品/贴纸/贴纸设计（预览1）.png',
    catsheet=LIB + '05印制品/妲猫猫贴纸/妲猫猫贴纸（印刷）.png',
    standees=DL + '人形立牌6.png',
    rollup=LIB + '05印制品/易拉宝/易拉宝（展示）.png',
    coser=ROOT + '/线上_Coser出席确认/输出/Coser出席确认_上海_Coser C_Coser亲自修图指定版.jpeg',
    skyline=ROOT + '/线上封面_上海场地升级/素材/上海天际线_无倒影.png',
    hjty=LIB + '06界面设计/互动会场/Logo/花间同游logo（中文版）.png',
    kt=ROOT + '/线下_扭蛋机KT板/输出/KT板_C_妲站头像（65x100cm含出血3mm，127dpi，RGB）.png',          # 扭蛋机里的 KT 板定稿（用户 10-18 选 C）
    mentou=ROOT + '/线下_扭蛋机KT板/输出/门头_横幅_100x30_定稿预览.png',                              # 扭蛋机门头定稿（横幅 100 × 30 cm，含 3 mm 出血）
)
CUT = dict(scent=(100, 132, 1848, 2970),          # 各件印刷稿的裁切线（从素材库的刀线示意 / 裁切示意里量的红线）
           visa=(232, 233, 232 + 2835, 233 + 1890),     # 集章卡印刷稿左半是签证页（120 × 80 mm，600 dpi）
           banner=(114, 114, 5437, 114 + 1772))          # 手幅印刷稿上半是正面（450 × 150 mm，300 dpi）
def cardcut(p):
    w_, h_ = Image.open(p).size; return (round(w_ * 3 / 60), round(h_ * 3 / 91), round(w_ * 57 / 60), round(h_ * 88 / 91))          # 小卡每边 3 mm 出血
def piece(p, i):
    """透明底的展示图里第 i 块（按从上到下、从左到右）"""
    a = (np.asarray(Image.open(p).convert('RGBA'))[..., 3] > 20).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(a, connectivity=8)
    big = sorted([j for j in range(1, n) if st[j, 4] > a.size * .02], key=lambda j: (st[j, 1] // 200, st[j, 0]))
    x_, y_, w_, h_ = st[big[i], :4]; return (int(x_), int(y_), int(x_ + w_), int(y_ + h_))
EMO = [os.path.join(SRC, '表情贴纸_%d.png' % i) for i in (1, 2, 3, 4)]          # 贴纸设计预览图上的四张表情贴纸，系统主体分离抠出来的（左上、右上、左下、右下）
def first(folder, word):
    return os.path.join(folder, sorted(f for f in os.listdir(folder) if word in f)[0])

# ---- 版面的零件 -----------------------------------------------------------------------------------
CSS = '''
html,body{margin:0;background:transparent}
#page{width:2160px;position:relative;overflow:hidden;font-family:%(F)s;%(fv6)s;color:%(TXT)s;
  background:linear-gradient(180deg,#c3df74 0,#cfe48c 2880px,#c8e17f 50%%,#bcda68 100%%)}
section{position:relative}
.mod{padding:250px 0 90px}
#m-hero+section{margin-top:70px}
.card{position:relative;z-index:2;margin:0 %(CX)dpx;background:linear-gradient(180deg,#fcffef,#f6fbe2);border-radius:60px;
  box-shadow:0 0 0 14px %(EDGE)s,18px 26px 0 14px rgba(47,98,5,.55),10px 40px 60px 14px rgba(63,106,5,.28);padding:250px 96px 96px}
.card:after{content:"";position:absolute;inset:22px;border-radius:42px;border:4px dashed #cfe39b;pointer-events:none}
.hd{position:absolute;z-index:4;left:50%%;top:0;transform:translate(-50%%,-50%%) rotate(-3deg);white-space:nowrap}
.hd .strip{position:relative;display:block;transform:skewX(-10deg);background:linear-gradient(180deg,#fff0a0,#ffe169 45%%,#ffc93a);border-radius:28px;
  box-shadow:0 0 0 20px %(PALE)s,0 0 0 33px %(EDGE)s,16px 24px 0 33px %(DARK)s;padding:44px 92px 44px 100px}
.hd .strip b{display:block;transform:skewX(10deg);font-size:118px;line-height:1;%(fv7)s;color:%(DARK)s;letter-spacing:.08em;margin-right:-.08em}
.hd .tag{position:absolute;z-index:2;left:-58px;top:-104px;transform:rotate(-5deg);background:linear-gradient(180deg,#86b90d,#5a980a);color:%(PALE)s;border-radius:70px;
  box-shadow:0 0 0 10px %(PALE)s,0 0 0 23px %(EDGE)s;padding:20px 46px 18px;font-size:54px;line-height:1;%(fv7)s;letter-spacing:.16em}
.hd .tag i{font-style:normal;color:%(GOLD)s;margin-right:.35em}
.hd .when{position:absolute;z-index:2;right:-40px;bottom:-78px;transform:rotate(2deg);background:%(PALE)s;color:%(DARK)s;border-radius:60px;
  box-shadow:0 0 0 12px %(EDGE)s;padding:16px 38px 14px;font-size:50px;line-height:1;%(fv7)s;letter-spacing:.04em}
.stk{filter:drop-shadow(12px 18px 0 rgba(47,98,5,.5))}
.chip{display:inline-block;background:linear-gradient(180deg,#86b90d,#5a980a);color:%(PALE)s;border-radius:60px;padding:14px 34px 12px;font-size:48px;line-height:1;%(fv7)s;letter-spacing:.1em;white-space:nowrap}
.gchip{display:inline-block;background:linear-gradient(180deg,#fff0a0,#ffd84a);color:%(DARK)s;border-radius:60px;box-shadow:0 0 0 6px %(EDGE)s;padding:14px 32px 12px;font-size:48px;line-height:1;%(fv7)s;letter-spacing:.04em;white-space:nowrap}
.big{font-size:62px;line-height:1.3;%(fv7)s;color:%(TXT)s}
.txt{font-size:50px;line-height:1.5;%(fv6)s;color:%(TXT)s}
.sub{font-size:42px;line-height:1.5;%(fv5)s;color:%(SUB)s}
.note{font-size:40px;line-height:1.5;%(fv5)s;color:%(SUB)s;text-align:center}
.cap{font-size:44px;line-height:1.25;%(fv7)s;color:%(TXT)s;text-align:center}
.cap small{display:block;font-size:36px;%(fv5)s;color:%(SUB)s;margin-top:8px}
.x{color:%(GREEN)s;%(fv7)s}
.panel{background:#eef7d2;border-radius:44px;padding:54px 60px 56px}
.sec-deco{position:absolute;left:0;top:0;width:2160px;pointer-events:none;z-index:0}
.peek{position:absolute;z-index:1}
''' % dict(F=F, fv5=fv(500), fv6=fv(600), fv7=fv(700), TXT=TXT, SUB=SUB, CX=CARD_X, EDGE=EDGE_C, DARK=DARK, PALE=PALE, GOLD=GOLD, GREEN=GREEN)

def header(title, tag, n, when=None):
    """模块标题：暖黄斜条（Coser 图里「出席确认」那条）+ 左上角深绿胶囊（编号 + 英文）+ 右下角时间小牌（可选）。压在卡片上沿正中"""
    return ('<div class="hd"><div class="tag"><i>%02d</i>%s</div><div class="strip"><b>%s</b></div>%s</div>'
            % (n, tag, title, '<div class="when">%s</div>' % when if when else ''))

def svg(w, h, body, style='', cls=''):
    return '<svg class="%s" xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s" style="%s">%s</svg>' % (cls, K.f(w), K.f(h), K.f(w), K.f(h), style, body)

def dotfield(w, h, fx, fy, R, r0=14, p=44, colour='#fbffe9', op=.55):
    """网点：45° 排，离 (fx, fy) 越远越小，R 以外没有"""
    o = []; step = p / math.sqrt(2); j = 0; y = -step
    while y < h + step:
        x = (step if j % 2 else 0) - step
        while x < w + step:
            d = math.hypot(x - fx, (y - fy) * 1.1); r = r0 * max(0.0, 1 - d / R) ** 1.25
            if r > 1.2: o.append('<circle cx="%s" cy="%s" r="%s"/>' % (K.f(x), K.f(y), K.f(r)))
            x += 2 * step
        y += step; j += 1
    return '<g fill="%s" opacity="%s">%s</g>' % (colour, op, ''.join(o))

def emblem(x, y, w, colour='#a9d23f', op=.5):
    return C.lib('四叶印/四叶印（宽瓣，矢量）.svg', x - w / 2, y - w / 2, w, colour=colour, opacity=op)[0]

def deco(h, side='l', y=380, size=1500, dots=True, sparks=()):
    """模块背后的装饰：一个大四叶印（左右交替）和一片网点，再加几颗四叶星。画在卡片后面，从模块顶上往下 h 高。
    四叶印和网点上下两头各 260 渐隐：四叶印常常伸出模块顶，不渐隐会在模块交界切出一道平边（头图下沿改斜以后露出来了）"""
    cx = 160 if side == 'l' else W - 160; uid = 'df' + _key(h, side, y, size); fz = 260 / h
    fade = ('<defs><linearGradient id="%sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="%s" stop-color="#fff"/>'
            '<stop offset="%s" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<mask id="%s" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%d"><rect width="%d" height="%d" fill="url(#%sg)"/></mask></defs>') % (uid, K.f(fz), K.f(1 - fz), uid, W, h, W, h, uid)
    body = fade + '<g mask="url(#%s)">%s</g>' % (uid, emblem(cx, y, size) + (dotfield(W, h, cx, y, 1100) if dots else ''))
    for (sx, sy, ss, sf, sr) in sparks: body += C.spark(sx, sy, ss, sf, sr)
    return svg(W, h, body, cls='sec-deco')

CARD_TOP = 250          # 卡片上沿离模块顶（.mod 的 padding-top）
def cat_peek(pose, left, h=430, show=.69):
    """妲猫猫只露上半身：放在卡片后面（z-index 比卡片低），从卡片上沿探出来，露出来的部分占身高 show（用户：半身要能看到手肘）。left 是它的左边（相对模块）"""
    s_, w_ = C.cat(pose, 30, h + 30, h); top = CARD_TOP - show * h
    return '<div class="peek" style="left:%dpx;top:%dpx">%s</div>' % (left - 30, top - 30, svg(w_ + 60, h + 60, s_))

# ---- 头图 -----------------------------------------------------------------------------------------
HERO = dict(k=.58, rot=-10, solid=236, eye=(3265, 1530), at=(1080, 1110))          # 抬头插画：缩放、转角（负数顺时针：原画头歪约 20°，转回来一半）、原图里两眼中点、放到版面哪里（看镜头，脸放正中）
TITLE_MAIN, TITLE_SUB, TITLE_TAG = '纳西妲生日会', '上海主会场·线下庆典', '2026·第四届'
def hero_figure():
    k, rot = HERO['k'], HERO['rot']; src = lift_alpha(P['hero'])
    key = _key('hero', src, k, rot, HERO['solid']); fp = os.path.join(CACHE, 'hero_%s.png' % key); meta = fp[:-4] + '.json'
    if not os.path.exists(fp):
        im = Image.open(src); a = np.asarray(im)[..., 3]; ys, xs = np.where(a > 128); box = (xs.min() - 40, ys.min() - 40, xs.max() + 40, ys.max() + 40)
        cut = im.crop(box); cut = cut.resize((round(cut.width * k), round(cut.height * k)), Image.LANCZOS)
        ex, ey = (HERO['eye'][0] - box[0]) * k, (HERO['eye'][1] - box[1]) * k
        if rot:
            w0, h0 = cut.size; cut = cut.rotate(rot, Image.BICUBIC, expand=True); th = math.radians(rot)
            ex, ey = ((ex - w0 / 2) * math.cos(th) + (ey - h0 / 2) * math.sin(th) + cut.width / 2, -(ex - w0 / 2) * math.sin(th) + (ey - h0 / 2) * math.cos(th) + cut.height / 2)
        p = os.path.join(CACHE, 'hero_cut_%s.png' % key); cut.save(p)
        out, w_, h_, pad = sticker(p, cut.width, ring=C.RING, edge=C.EDGE, opened=16, close=52, thresh=HERO['solid'])          # 半透明的披帛不垫白边（透出后面的字和底），白边只贴着实的部分
        os.replace(out, fp); json.dump(dict(ex=ex + pad, ey=ey + pad), open(meta, 'w'))
    m = json.load(open(meta)); im2 = Image.open(fp)
    return fp, HERO['at'][0] - m['ex'], HERO['at'][1] - m['ey'], im2.width, im2.height

def hero_title(nh=212):
    """头图的标题组：照 Coser 图的「名字 + 出席确认条 + COSER 胶囊」——活动名最大（绿字带网点、白边、细绿线、硬投影），下面压暖黄斜条写场次，左上别一个胶囊。
    返回 (svg 片段, 宽, 高)，坐标原点是标题字墨迹的左上角"""
    RW, LW = C.RW, C.LW
    ns = C.size_for(TITLE_MAIN, nh, 700, .04); (mn,) = C.ink([(TITLE_MAIN, ns, 700, .04)]); nw = mn[1] - mn[0]; nh = mn[3] - mn[2]
    st = 'stroke="%s" stroke-width="%d" stroke-linejoin="round" paint-order="stroke"'
    nm = lambda fill, extra='': C.put(TITLE_MAIN, 0, 0, ns, 700, .04, fill=fill, align='l', extra=extra)[0]
    o = ['<g transform="translate(16 24)">%s</g>' % nm(DARK, st % (DARK, RW + 2 * LW)), nm(EDGE_C, st % (EDGE_C, RW + 2 * LW)), nm(PALE, st % (PALE, RW)), nm('url(#name)')]
    o.append('<mask id="hnm" maskUnits="userSpaceOnUse" x="-40" y="-40" width="%s" height="%s"><rect x="-40" y="-40" width="%s" height="%s" fill="url(#pfade)"/></mask><g mask="url(#hnm)" opacity=".3">%s</g>'
             % (K.f(nw + 80), K.f(nh + 80), K.f(nw + 80), K.f(nh + 80), nm('url(#pdots)')))
    TH = 100; ts = C.size_for(TITLE_SUB, TH, 700, .06); (mt,) = C.ink([(TITLE_SUB, ts, 700, .06)]); tw = mt[1] - mt[0]; px, py = 66, 40; rw, rh = tw + 2 * px, TH + 2 * py
    rx0 = nw - rw + 40; ry = nh + 34; tn = math.tan(math.radians(10)); rx = rx0 + ry * tn + rh / 2 * tn
    box = 'x="%s" y="%s" width="%s" height="%s" rx="24"' % (K.f(rx), K.f(ry), K.f(rw), K.f(rh))
    o.append('<g transform="skewX(-10)"><rect %s fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round" transform="translate(16 24)"/><rect %s fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round"/><rect %s fill="url(#gold)" stroke="%s" stroke-width="20"/></g>'
             % (box, DARK, DARK, 20 + 2 * LW, box, EDGE_C, EDGE_C, 20 + 2 * LW, box, PALE))
    o.append(C.put(TITLE_SUB, rx0 + px, ry + py, ts, 700, .06, fill=DARK, align='l')[0])
    cs = 62; (mc,) = C.ink([(TITLE_TAG, cs, 700, .12)]); ch = 108; cw = mc[1] - mc[0] + 2 * 48; tx, ty = -36, -ch - 4
    o.append('<g transform="rotate(-5 %s %s)"><rect x="%s" y="%s" width="%s" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="%d"/><rect x="%s" y="%s" width="%s" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="10"/>%s</g>'
             % (K.f(tx), K.f(ty + ch), K.f(tx), K.f(ty), K.f(cw), ch, ch // 2, EDGE_C, EDGE_C, 10 + 2 * LW, K.f(tx), K.f(ty), K.f(cw), ch, ch // 2, DEEP, PALE,
                C.t(TITLE_TAG, tx + 48 - mc[0], ty + ch / 2 - (mc[2] + mc[3]) / 2, cs, fill=PALE, wght=700, anchor='start', ls=.12)))
    return ''.join(o), max(nw, rx0 + rw), ry + rh

HH = 3170          # 头图高，量到色带下沿最低处（左下角）。比 Coser 那张（2880）高：色带里要放两行日期和场地，标题条压在色带上沿
BAND_MID = 2340    # 色带上沿在版面正中的高度
BOTTOM_STRIPE = True          # 色带下沿也贴一道斜纹边（和上沿一样）
def rpoly(pts, r):
    """折线围成的形状，每个拐角倒圆（r）：角上用二次曲线接，控制点就是拐角"""
    o = []
    for i in range(len(pts)):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
        def toward(a, b):
            L_ = math.hypot(b[0] - a[0], b[1] - a[1]); return a[0] + (b[0] - a[0]) * r / L_, a[1] + (b[1] - a[1]) * r / L_
        a, b = toward(p1, p0), toward(p1, p2)
        o.append('%s%s,%s Q%s,%s %s,%s' % ('M' if i == 0 else 'L', K.f(a[0]), K.f(a[1]), K.f(p1[0]), K.f(p1[1]), K.f(b[0]), K.f(b[1])))
    return ' '.join(o) + ' Z'

def m_hero(n=None):
    fp, fx_, fy_, fw, fh = hero_figure(); fx, fy = HERO['at'][0], HERO['at'][1] - 120
    # 底部色带：上下沿都斜 -3°（右高左低），下沿以下透出长图的底色，接第一个模块（用户：原来下沿平切，和下面接得太生硬）
    rise = W / 2 * math.tan(math.radians(3))
    top_at = lambda x: BAND_MID + rise - 2 * rise * x / W; bot_at = lambda x: HH - 2 * rise * x / W
    yl, yr = top_at(0), top_at(W); SH = HH + 160          # svg 比这一块高一截，色带下沿的投影落到下一块上
    o = ['<rect width="%d" height="%d" fill="url(#bg)"/>' % (W, HH), C.rays(fx, fy), '<rect width="%d" height="%d" fill="url(#spot)"/>' % (W, HH)]
    o.append('<g mask="url(#fade)">%s</g>' % emblem(fx, 1240, 1900, '#9aca2e', .8))
    o.append(C.dots(fx, fy))
    # 不放城市大字：这张画右上是飘起来的马尾、左边是披帛，「上」「海」两个字放哪都会被整个盖住一个（试过两侧、左边竖排）；场次写在标题下的暖黄条里
    clip = '<clipPath id="heroclip"><path d="M0,0 H%d V%s L0,%s Z"/></clipPath>' % (W, K.f(bot_at(W)), K.f(bot_at(0)))          # 底图和人物只画到色带下沿
    back = '<g filter="url(#ceil)">%s</g>' % ''.join(o)
    fig = '<image href="%s" x="%s" y="%s" width="%d" height="%d" filter="url(#hard)"/>' % (uri(fp), K.f(fx_), K.f(fy_), fw, fh)
    f = []
    mh = 600; mx = 110; f.append(C.cat('闭眼挥手', mx, top_at(mx) + mh * (1 - .69), mh)[0])          # 妲猫猫从色带后面探出半身（左下；标题组在右下）
    edge = lambda y0, y1, d0, d1: '<path d="M-40,%s L%d,%s L%d,%s L-40,%s Z" fill="url(#stripe)"/>' % (K.f(y0 + d0), W + 40, K.f(y1 + d0), W + 40, K.f(y1 + d1), K.f(y0 + d1))
    f.append('<g filter="url(#lift)"><path d="M-40,%s L%d,%s L%d,%s L-40,%s Z" fill="url(#band)"/></g>' % (K.f(top_at(-40)), W + 40, K.f(top_at(W + 40)), W + 40, K.f(bot_at(W + 40)), K.f(bot_at(-40))))
    f.append(edge(top_at(-40), top_at(W + 40), 0, 30))
    if BOTTOM_STRIPE: f.append(edge(bot_at(-40), bot_at(W + 40), -30, 0))
    # 色带里（左下）：日期（暖黄，最大）+ 星期和时间；下面一行场地胶囊。两行左对齐
    x0 = C.MARGIN; D, Tm, V = '2026.10.24', '周六  13:00 – 18:30', '上海·徐汇区百脑汇 4F'
    ds = C.size_for(D, 96, 700, .02); (md,) = C.ink([(D, ds, 700, .02)]); y1 = yl + 30 + 270
    f.append(C.t(D, x0 - md[0], y1 - md[2], ds, fill=GOLD, wght=700, anchor='start', ls=.02))
    ws = C.size_for(Tm, 64, 700, .02); (mw,) = C.ink([(Tm, ws, 700, .02)])
    f.append(C.t(Tm, x0 + md[1] - md[0] + 44 - mw[0], y1 + 96 - mw[3], ws, fill=PAPER, wght=700, anchor='start', ls=.02))
    vs = 50; (mv,) = C.ink([(V, vs, 700, .06)]); vw = mv[1] - mv[0] + 84; vh = 92; vy = y1 + 96 + 44
    f.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (K.f(x0), K.f(vy), K.f(vw), vh, vh / 2, PAPER)
             + C.t(V, x0 + 42 - mv[0], vy + vh / 2 - (mv[2] + mv[3]) / 2, vs, fill=DARK, wght=700, anchor='start', ls=.06))
    fin = 44 + (30 if BOTTOM_STRIPE else 0)          # 边框离色带下沿（有斜纹边就从斜纹边里面量）
    assert vy + vh < bot_at(x0 + vw) - fin - 80, '色带里的字离下沿太近：%d' % (vy + vh)
    es = 34; EN = 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026'; (me,) = C.ink([(EN, es, 700, .14)])
    f.append(C.t(EN, W - C.MARGIN - me[1], vy + vh - me[3] - 4, es, fill='#d9ecb0', wght=700, anchor='start', ls=.14))          # 右下角一行英文活动名，和左边两行压底对齐
    assert vy + vh < bot_at(W - C.MARGIN) - fin - 60, '右下英文离下沿太近'
    # 标题组：右下，整组斜 -3°，下半截压在色带上
    tb, tw, th = hero_title(); tx = W - C.MARGIN - 40 - tw; ty = yr - th + 190
    frame = rpoly([(44, 44), (W - 44, 44), (W - 44, bot_at(W - 44) - fin), (44, bot_at(44) - fin)], 46)          # 米白细边框：底边跟着色带下沿斜，四角倒圆，在色带里收口
    top = ['<path d="%s" fill="none" stroke="#fbffe9" stroke-opacity=".85" stroke-width="10"/>' % frame,
           '<g transform="translate(%s %s) rotate(-3 %s %s)">%s</g>' % (K.f(tx), K.f(ty), K.f(tw), K.f(th), tb)]
    for s_ in [(1965, 1420, 180, GOLD, 10), (2020, 980, 88, 'white', -8), (205, 1180, 120, 'white', 14), (560, 160, 104, GOLD, -12)]: top.append(C.spark(*s_))
    print('头图：标题组 x %d–%d、y %d–%d；色带上沿 左 %d / 右 %d，下沿 左 %d / 右 %d；色带里的字到 %d' % (tx, tx + tw, ty, ty + th, yl, yr, bot_at(0), bot_at(W), vy + vh))
    body = clip + '<g clip-path="url(#heroclip)">%s%s</g>' % (back, fig) + '<g filter="url(#ceil)">%s</g>' % (''.join(f) + ''.join(top))
    return '<section id="m-hero" style="height:%dpx">%s</section>' % (HH, svg(W, SH, body, style='display:block'))

# ---- 各模块 ---------------------------------------------------------------------------------------
def m_info(n):
    rows = [('时间', '<span class="big">2026 年 10 月 24 日（周六）</span><br><span class="big x">13:00 – 18:30</span>'),
            ('地点', '<span class="big">上海市徐汇区·百脑汇 4F</span><br><span class="sub">漕溪北路，地铁 1 / 9 / 11 号线徐家汇站旁</span>'),
            ('入场', '<span class="big">实名预约即可免费入场</span><br><span class="sub">预约访客可参与全部活动与无料领取；购票另享学者 / 贤者礼遇周边</span>')]
    tr = ''.join('<div style="display:flex;gap:44px;align-items:flex-start;margin:%dpx 0 0"><span class="chip" style="margin-top:8px">%s</span><div>%s</div></div>' % (0 if i == 0 else 58, a, b) for i, (a, b) in enumerate(rows))
    sky = '<img src="%s" style="position:absolute;right:60px;bottom:22px;width:900px;opacity:.16;filter:brightness(.55) sepia(1) hue-rotate(40deg) saturate(3)">' % uri(P['skyline'])
    note = '<div class="note" style="margin-top:64px;text-align:left;padding-left:4px">由于场地限制，将优先保证购票用户入场，访客名额有限，先到先得</div>'
    return ('<section class="mod" id="m-info">%s%s<div class="card">%s%s<div style="position:relative">%s%s</div></div></section>'
            % (deco(1400, 'r', 520, sparks=[(330, 150, 100, GOLD, 12)]), cat_peek('指向', 1580, 440), header('活动信息', 'INFO', n), sky, tr, note))

SCHEDULE = [('13:00', '13:30', '入场检票·开场', '实名核验、发放入场物料，主持开场与活动介绍'),
            ('13:30', '14:30', '舞台企划', '生日会曲目放送，猜歌名、读贺卡互动环节'),
            ('14:30', '16:00', '自由打卡·物料交换', '主题美陈拍照打卡、交换物料、和同好聊聊天'),
            ('16:00', '17:30', '小游戏挑战·抽奖', '互动游戏挑战、奖品抽取'),
            ('17:30', '18:00', '庆生', '点蜡烛合唱生日歌，一起吃蛋糕，为纳西妲庆生', True),
            ('18:00', '18:30', '结束语·散场', '结束语与歌，分批离场')]
GAME_TIME = '16:00 – 17:30'          # 游戏挑战标题旁的时间（别的场次 import 这份脚本时用这个默认值）
# 上海 10.24 自己的流程（10-22 改，只在直接跑这份脚本出上海 10.24 时换上，见文件末尾）：用户转来"主持人5点就要撤""小游戏需要提前""只能把自由活动放在后面，庆生也许会提前开始"，
# 确认说的是"上海24号场" → 小游戏挪到舞台后面（14:30），自由打卡挪到 16:00；庆生时间不动，写"视现场情况可能提前"（企划表上也注"据场地人流情况可考虑提前"）
SCHEDULE_1024 = [('13:00', '13:30', '入场检票·开场', '实名核验、发放入场物料，主持开场与活动介绍'),
                 ('13:30', '14:30', '舞台企划', '生日会曲目放送，猜歌名、读贺卡互动环节'),
                 ('14:30', '16:00', '小游戏挑战·抽奖', '互动游戏挑战、奖品抽取'),
                 ('16:00', '17:30', '自由打卡·物料交换', '主题美陈拍照打卡、交换物料、和同好聊聊天'),
                 ('17:30', '18:00', '庆生', '点蜡烛合唱、吃蛋糕，为纳西妲庆生（视现场情况可能提前）', True),
                 ('18:00', '18:30', '结束语·散场', '结束语与歌，分批离场')]
def m_schedule(n):
    o = []
    for i, r in enumerate(SCHEDULE):
        a, b, t, d = r[:4]; hot = len(r) > 4
        bg = 'background:linear-gradient(90deg,rgba(255,225,105,.55),rgba(255,225,105,0) 80%);border-radius:36px;' if hot else ''
        o.append('<div style="position:relative;display:flex;align-items:center;gap:56px;padding:30px 30px;%s">'
                 '<div style="width:300px;flex:none;text-align:right"><span class="gchip" style="font-size:60px;padding:16px 30px 13px">%s</span><div class="sub" style="margin-top:10px;padding-right:18px">至 %s</div></div>'
                 '<div style="position:relative;flex:none;width:44px;height:44px">%s</div>'
                 '<div><div class="big" style="font-size:66px">%s</div><div class="sub" style="font-size:44px;margin-top:4px">%s</div></div></div>'
                 % (bg, a, b, svg(44, 44, C.spark(22, 22, 40, GOLD if hot else GREEN, 0, line=False)), t, d))
    rail = '<div style="position:absolute;left:%dpx;top:110px;bottom:110px;width:0;border-left:8px dotted #a9cf4d"></div>' % (96 + 30 + 300 + 56 + 22 - 4)
    return ('<section class="mod" id="m-schedule">%s<div class="card">%s<div style="position:relative">%s%s</div></div></section>'
            % (deco(1500, 'l', 600, sparks=[(1850, 150, 96, 'white', -10)]), header('当日流程', 'TIMELINE', n), rail.replace('left:%dpx' % (96 + 30 + 300 + 56 + 22 - 4), 'left:%dpx' % (30 + 300 + 56 + 22 - 4)), ''.join(o)))

def big_name(text, nh=210):
    """Coser 名字：和出席确认图上的名字同一个做法（绿字下半截带网点、浅绿白边、细绿线、硬投影）。返回 (svg, 宽, 高)"""
    RW, LW = C.RW, C.LW; ns = C.size_for(text, nh, 700, .04); (mn,) = C.ink([(text, ns, 700, .04)]); nw = mn[1] - mn[0]; nh = mn[3] - mn[2]
    st = 'stroke="%s" stroke-width="%d" stroke-linejoin="round" paint-order="stroke"'; pad = RW + LW + 30
    nm = lambda fill, extra='': C.put(text, pad, pad, ns, 700, .04, fill=fill, align='l', extra=extra)[0]
    uid = 'nm' + _key(text)
    body = ('<g transform="translate(16 24)">%s</g>' % nm(DARK, st % (DARK, RW + 2 * LW)) + nm(EDGE_C, st % (EDGE_C, RW + 2 * LW)) + nm(PALE, st % (PALE, RW)) + nm('url(#name)')
            + '<mask id="%s" maskUnits="userSpaceOnUse" x="%s" y="%s" width="%s" height="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="url(#pfade)"/></mask><g mask="url(#%s)" opacity=".3">%s</g>'
            % (uid, pad - 40, pad - 40, nw + 80, nh + 80, pad - 40, pad - 40, nw + 80, nh + 80, uid, nm('url(#pdots)')))
    return svg(nw + 2 * pad + 20, nh + 2 * pad + 30, body, style='overflow:visible;display:block;margin:%dpx 0 0 %dpx' % (-pad, -pad)), nw, nh

COSERS_HERE = [dict(name='Coser C', when='10.24 到场', poster=P['coser'])]          # 上海 10.24 到场的 Coser（出席确认图用 Coser 自己修过的那张）
def m_coser(n):
    c = COSERS_HERE[0]
    poster = stk(c['poster'], 800, ring=18, edge=8, radius=40, style='transform:rotate(-3deg)')
    nm = big_name(c['name'])[0]
    right = ('<div style="flex:1;padding-top:30px"><span class="chip" style="font-size:56px;letter-spacing:.16em;transform:rotate(-4deg);display:inline-block">COSER</span>'
             '<div style="margin:56px 0 0 6px">%s</div>'
             '<div style="margin-top:64px"><span class="gchip" style="font-size:60px">%s</span></div>'
             '<div class="txt" style="margin-top:54px">现场与大家见面、合影互动</div>'
             '<div class="txt" style="margin-top:6px"><span class="x">和 Coser 互动可领取一组无料</span></div>'
             '<div class="sub" style="margin-top:44px">更多到场 Coser 陆续公布中</div></div>') % (nm, c['when'])
    return ('<section class="mod" id="m-coser">%s<div class="card">%s<div style="display:flex;gap:90px;align-items:flex-start"><div style="flex:none;padding:10px 0 10px 10px">%s</div>%s</div></div></section>'
            % (deco(1700, 'r', 700, sparks=[(1870, 150, 110, 'white', 10)]), header('到场 Coser', 'COSER', n), poster, right))

MC = os.path.join(SRC, 'MingCute')          # MingCute 图标库（Apache 2.0，来源见 素材/MingCute/来源说明.txt）
def mc(name, colour, part='line'):
    """MingCute 一个图标的图形路径（24 × 24 格子；文件里第一条透明路径是边框，跳过）"""
    s_ = open(os.path.join(MC, '%s_%s.svg' % (name, part)), encoding='utf-8').read()
    return ''.join('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (re.search(r' d="([^"]+)"', p_).group(1), colour) for p_ in re.findall(r'<path([^>]*)/>', s_) if 'fill=' in p_)

def icon(kind, s=210):
    """长图里的小图标：暖黄圆底 + 细绿边，里面是 MingCute 的图标。
    用户 10-18：先说自己画的"设计的不够精细，边距不合理，线条粗细不统一"，再让"优先从 MingCute 图标库中找可用的图标，没有的话在它的风格基础上延伸""对下载来的 SVG 做风格方面的优化"。
    风格处理：实心版铺奶白、线条版压深绿（和长图别的贴纸一样是奶白底深绿边）；24 格放大到 128（库的线宽 2 → 约 11，和长图别处的线一样粗）；斜放的麦克风按视觉重心往右下挪一点。
    猜歌名库里没有：用 chat_3 气泡，里面按库的线宽补画一个八分音符（直接缩小库里的音符会把线变细）"""
    two = lambda n: mc(n, PALE, 'fill') + mc(n, DARK, 'line')
    note = ('<g transform="translate(-0.9 -0.2)"><path d="M13.2,14.2 V7 C15.2,7.5 16.6,8.7 16.6,10.7" fill="none" stroke="%s" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
            '<ellipse cx="11.1" cy="14.4" rx="2.5" ry="1.95" fill="%s" transform="rotate(-20 11.1 14.4)"/></g>' % (DARK, DARK))
    body, dx, dy = {'mic': (two('microphone'), .45, .45), 'note': (two('music'), 0, 0), 'guess': (two('chat_3') + note, 0, 0), 'card': (two('invite'), 0, 0),
                    'eye': (two('search_3'), 0, 0), 'phones': (two('headphone'), 0, 0), 'quiz': (two('question'), 0, 0)}[kind]
    k = 128 / 24; o = 100 - 12 * k
    g = '<g transform="translate(%s %s) scale(%s) translate(%s %s)">%s</g>' % (K.f(o), K.f(o), K.f(k), dx, dy, body)
    return svg(s, s, '<g transform="scale(%s)"><circle cx="100" cy="100" r="96" fill="url(#gold)" stroke="%s" stroke-width="8"/>%s</g>' % (K.f(s / 200), EDGE_C, g))

def m_stage(n):
    items = [('mic', 'COS 舞台', 'Coser 舞台演出<br>《我不曾忘记》'), ('note', '生日会曲目', '本届生日会曲目<br>现场放送'),
             ('guess', '猜歌名', '听旋律猜歌名<br>现场抢答互动'), ('card', '读贺卡', '朗读写给纳西妲的贺卡<br>展示同好们的作品')]
    cells = ''.join('<div style="background:#eef7d2;border-radius:44px;padding:44px 40px 46px;display:flex;gap:36px;align-items:center">%s<div><div class="big" style="font-size:60px">%s</div><div class="sub" style="font-size:42px;margin-top:6px">%s</div></div></div>'
                    % (icon(k), t, d) for k, t, d in items)
    # 主办 10-18："所有问答猜歌等和小游戏挑战给妲猫猫贴纸"
    bar = ('<div style="margin-top:64px;position:relative;background:%s;border-radius:40px;padding:42px 360px 42px 60px">'
           '<div class="big" style="color:%s;font-size:58px">参与猜歌名等互动，可领取妲猫猫贴纸</div>'
           '<div style="position:absolute;right:70px;top:50%%;transform:translateY(-50%%)">%s</div></div>') % (DEEP, PALE, stk(P['catsheet'], 250, ring=10, edge=5, radius=8, style='transform:rotate(5deg)'))
    return ('<section class="mod" id="m-stage">%s<div class="card">%s<div style="display:grid;grid-template-columns:1fr 1fr;gap:40px">%s</div>%s'
            '<div class="note" style="margin-top:50px">自由活动时段循环放映往届生日会单品</div></div></section>'
            % (deco(1500, 'l', 560, sparks=[(330, 150, 100, GOLD, -10)]), header('舞台企划', 'STAGE', n, '13:30 – 14:30'), cells, bar))

def capsule(cx, cy, r, top, rot):
    """扭蛋：上半个彩色、下半个浅色，中缝一道线，左上一点高光"""
    return ('<g transform="translate(%s %s) rotate(%s)"><circle r="%s" fill="%s"/><path d="M%s 0 A%s %s 0 0 0 %s 0 Z" fill="%s"/>'
            '<path d="M%s 0 H%s" stroke="%s" stroke-width="7"/><circle r="%s" fill="none" stroke="%s" stroke-width="7"/><ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="#fff" opacity=".75" transform="rotate(-35)"/></g>'
            % (K.f(cx), K.f(cy), rot, r, PALE, -r, r, r, r, top, -r, r, DARK, r, DARK, K.f(-r * .45), K.f(-r * .55), K.f(r * .22), K.f(r * .12)))

def gacha_svg(w=760):
    """扭蛋机（自己画的矢量）：玻璃罩里堆着扭蛋，下面主绿的机身、暖黄大旋钮、投币口、出蛋口里掉出来半个扭蛋。外面一圈浅绿白边 + 细绿线 + 硬投影，和贴纸一套"""
    R = 300; cx = 380; cy = 360
    sil = '<circle cx="%d" cy="%d" r="%d"/><rect x="300" y="18" width="160" height="70" rx="22"/><rect x="104" y="610" width="552" height="460" rx="64"/><rect x="130" y="1050" width="110" height="70" rx="20"/><rect x="520" y="1050" width="110" height="70" rx="20"/>' % (cx, cy, R)
    o = ['<g filter="url(#hard)"><g fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round">%s</g></g>' % (EDGE_C, EDGE_C, 2 * (22 + 13), sil),
         '<g fill="%s" stroke="%s" stroke-width="44" stroke-linejoin="round">%s</g>' % (PALE, PALE, sil)]
    o.append('<rect x="130" y="1050" width="110" height="70" rx="20" fill="%s"/><rect x="520" y="1050" width="110" height="70" rx="20" fill="%s"/>' % (DEEP, DEEP))
    o.append('<rect x="300" y="18" width="160" height="70" rx="22" fill="url(#tag)" stroke="%s" stroke-width="10"/>' % DARK)
    o.append('<defs><clipPath id="dome"><circle cx="%d" cy="%d" r="%d"/></clipPath><radialGradient id="glass" cx="38%%" cy="30%%" r="80%%"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#eef8d4"/><stop offset="1" stop-color="#d4eba0"/></radialGradient></defs>' % (cx, cy, R - 5))
    o.append('<circle cx="%d" cy="%d" r="%d" fill="url(#glass)"/>' % (cx, cy, R))
    # 扭蛋堆在罩子下半截：从上往下画，下面的压在上面的前面；上面四成留空，看得出是玻璃罩
    pile = [(300, 300, 58, 30, GOLD2), (425, 292, 58, -40, GREEN),
            (190, 392, 62, -15, '#c4e36a'), (312, 400, 62, 60, DEEP), (436, 392, 62, 15, GOLD), (560, 400, 60, -70, '#a6d33c'),
            (150, 492, 62, 40, GOLD), (272, 500, 62, -30, GREEN), (396, 494, 62, 80, '#c4e36a'), (520, 500, 62, -10, GOLD2), (628, 486, 54, 25, DEEP),
            (232, 594, 62, 70, '#a6d33c'), (356, 600, 62, -55, GOLD), (480, 596, 62, 20, GREEN)]
    o.append('<g clip-path="url(#dome)">%s</g>' % ''.join(capsule(x, y, r, c, rt) for (x, y, r, rt, c) in pile))
    o.append('<path d="M190 210 A230 230 0 0 1 330 110" fill="none" stroke="#fff" stroke-width="26" stroke-linecap="round" opacity=".85"/><circle cx="168" cy="262" r="13" fill="#fff" opacity=".85"/>')
    o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="12"/>' % (cx, cy, R, DARK))
    o.append('<rect x="124" y="606" width="512" height="70" rx="35" fill="%s" stroke="%s" stroke-width="12"/>' % (DEEP, DARK))
    o.append('<rect x="104" y="660" width="552" height="410" rx="60" fill="url(#tag)" stroke="%s" stroke-width="12"/>' % DARK)
    o.append('<rect x="150" y="700" width="460" height="128" rx="30" fill="%s" stroke="%s" stroke-width="10"/>' % (PALE, DARK))
    gs = C.size_for('幸运扭蛋', 70, 700, .12); (mg,) = C.ink([('幸运扭蛋', gs, 700, .12)])
    o.append(C.t('幸运扭蛋', 380 - (mg[0] + mg[1]) / 2, 764 - (mg[2] + mg[3]) / 2, gs, fill=DARK, wght=700, anchor='start', ls=.12))
    o.append('<circle cx="285" cy="935" r="92" fill="url(#gold)" stroke="%s" stroke-width="12"/><rect x="200" y="912" width="170" height="46" rx="23" fill="%s" stroke="%s" stroke-width="10" transform="rotate(-30 285 935)"/><circle cx="285" cy="935" r="16" fill="%s"/>' % (DARK, PALE, DARK, DARK))
    o.append('<rect x="452" y="868" width="120" height="96" rx="20" fill="%s" stroke="%s" stroke-width="10"/><rect x="503" y="886" width="18" height="60" rx="9" fill="%s"/>' % (PALE, DARK, DARK))
    o.append('<rect x="430" y="990" width="164" height="62" rx="20" fill="%s" stroke="%s" stroke-width="10"/>' % (DARK, DARK))
    o.append('<clipPath id="out"><rect x="436" y="900" width="152" height="146"/></clipPath><g clip-path="url(#out)">%s</g>' % capsule(512, 1030, 42, GOLD, -20))
    k = w / 760
    return svg(w, 1130 * k, '<g transform="scale(%s)">%s</g>' % (K.f(k), ''.join(o)), style='overflow:visible')

def trim_copy(src, bleed_frac, width, name):
    """印刷稿去掉出血、缩小一份给长图用（缓存）。bleed_frac = 出血占整张的 (横, 竖) 比例"""
    out = os.path.join(CACHE, '%s_%s.png' % (name, _key(src, os.path.getmtime(src), bleed_frac, width)))
    if not os.path.exists(out):
        im = Image.open(src).convert('RGB'); bx, by = round(im.width * bleed_frac[0]), round(im.height * bleed_frac[1])
        im = im.crop((bx, by, im.width - bx, im.height - by)); im.resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(out)
    return out

def claw_svg(w=640):
    """扭蛋机（照场方的实物：摇杆抓扭蛋的娃娃机，画成 Q 版比例）。顶上装门头定稿，玻璃窗里是 KT 板定稿，窗下半截堆着扭蛋、左下是出货口挡板，
    窗里一根横梁吊着抓爪；下半截机身是控制台（摇杆 + 按键）、投币口、取物口。外面一圈浅绿白边 + 细绿线 + 硬投影，和长图别的贴纸一套。
    用户 10-18："不用追求原比例的，怎么好看怎么来"——机身压矮（整台约 1.5 : 1，原来照实物 2.1 : 1，右边的字排不开），门头只比机身略宽。
    实物外面的 PLAY 贴纸不能改，这里按长图配色画成绿色机身（长图页脚写着「以上图片仅供参考」）"""
    kt = trim_copy(P['kt'], (3 / 656, 3 / 1006), 600, 'kt'); mt = trim_copy(P['mentou'], (3 / 1006, 3 / 306), 900, 'mentou')
    W0 = 700; x0, x1 = 90, 610                              # 机身左右
    mw = 580; mx = (W0 - mw) / 2; mh = mw * 300 / 1000      # 门头比机身宽 60
    bt = mh - 8                                             # 机身上沿压在门头下沿
    gx0, gx1, gy0, gy1 = x0 + 28, x1 - 28, bt + 30, bt + 470          # 玻璃窗（偏方）
    cy = gy1 + 30; yb = cy + 300                            # 控制台顶、机身底
    L_ = 'stroke="%s" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"' % DARK
    sil = ('<rect x="%s" y="0" width="%d" height="%s" rx="18"/><rect x="%d" y="%s" width="%d" height="%s" rx="26"/><rect x="%d" y="%s" width="%d" height="96" rx="24"/>'
           '<circle cx="%d" cy="%d" r="30"/><circle cx="%d" cy="%d" r="30"/>' % (K.f(mx), mw, K.f(mh), x0, K.f(bt), x1 - x0, K.f(yb - bt), x0 - 34, K.f(cy), x1 - x0 + 68, x0 + 70, yb, x1 - 70, yb))
    o = ['<g filter="url(#hard)"><g fill="%s" stroke="%s" stroke-width="%d" stroke-linejoin="round">%s</g></g>' % (EDGE_C, EDGE_C, 2 * (22 + 13), sil),
         '<g fill="%s" stroke="%s" stroke-width="44" stroke-linejoin="round">%s</g>' % (PALE, PALE, sil)]
    o.append('<rect x="%d" y="%s" width="%d" height="%s" rx="26" fill="%s" %s/>' % (x0, K.f(bt), x1 - x0, K.f(yb - bt), PALE, L_))
    o.append('<path d="M%d,%s H%d V%s Q%d,%s %d,%s H%d Q%d,%s %d,%s Z" fill="url(#tag)" %s/>' % (x0, K.f(cy), x1, K.f(yb - 26), x1, K.f(yb), x1 - 26, K.f(yb), x0 + 26, x0, K.f(yb), x0, K.f(yb - 26), L_))
    # 玻璃窗：KT 板（宽对齐窗、顶对齐）+ 横梁和抓爪 + 扭蛋堆 + 出货口挡板 + 玻璃反光
    gw, gh = gx1 - gx0, gy1 - gy0
    o.append('<defs><clipPath id="glass"><rect x="%d" y="%s" width="%d" height="%s" rx="10"/></clipPath></defs>' % (gx0, K.f(gy0), gw, K.f(gh)))
    g = ['<image href="%s" x="%d" y="%s" width="%d" height="%s" preserveAspectRatio="none"/>' % (uri(kt), gx0, K.f(gy0 - 74), gw, K.f(gw * 1000 / 650))]          # 往上挪：窗矮，脸要整个露在扭蛋堆上面（板子顶上那截实物里也压在横杆后面）
    g.append('<rect x="%d" y="%s" width="%d" height="14" fill="#cfd8c0" stroke="%s" stroke-width="5"/>' % (gx0, K.f(gy0 + 30), gw, DARK))          # 横梁
    cxl, cy0 = gx0 + 70, gy0 + 36          # 抓爪吊在左边抱枕上方，不挡脸
    g.append('<rect x="%d" y="%s" width="64" height="34" rx="9" fill="%s" stroke="%s" stroke-width="6"/>' % (cxl - 32, K.f(cy0), PALE, DARK))
    g.append('<path d="M%d,%s V%s" stroke="%s" stroke-width="6"/>' % (cxl, K.f(cy0 + 34), K.f(cy0 + 120), DARK))
    g.append('<rect x="%d" y="%s" width="50" height="44" rx="11" fill="url(#gold)" stroke="%s" stroke-width="7"/>' % (cxl - 25, K.f(cy0 + 120), DARK))
    g.append('<path d="M%d,%s Q%d,%s %d,%s M%d,%s Q%d,%s %d,%s M%d,%s V%s" fill="none" stroke="%s" stroke-width="10" stroke-linecap="round"/>' % (
        cxl - 15, K.f(cy0 + 164), cxl - 60, K.f(cy0 + 202), cxl - 34, K.f(cy0 + 246), cxl + 15, K.f(cy0 + 164), cxl + 60, K.f(cy0 + 202), cxl + 34, K.f(cy0 + 246), cxl, K.f(cy0 + 164), K.f(cy0 + 232), DARK))
    pile = [(0.10, 0, 38, 20, GOLD), (0.27, 6, 36, -40, GREEN), (0.44, 0, 38, 60, '#c4e36a'), (0.61, 4, 38, -15, GOLD2), (0.78, -2, 38, 35, DEEP), (0.94, 6, 34, -60, '#a6d33c'),
            (0.02, 60, 40, 60, DEEP), (0.18, 62, 40, -25, '#a6d33c'), (0.36, 58, 40, 40, GOLD), (0.53, 62, 40, -50, GREEN), (0.70, 58, 40, 15, '#c4e36a'), (0.87, 62, 40, -30, GOLD), (1.0, 58, 38, 10, GREEN)]
    g.append(''.join(capsule(gx0 + fx * gw, gy1 - 78 + dy, r, c, a) for (fx, dy, r, a, c) in pile))
    g.append('<path d="M%d,%s H%d V%s H%d Z" fill="#ffffff" fill-opacity=".55" stroke="%s" stroke-width="6"/>' % (gx0 - 10, K.f(gy1 - 120), gx0 + 104, K.f(gy1 + 10), gx0 - 10, DARK))          # 出货口挡板
    g.append('<path d="M%d,%s L%d,%s L%d,%s L%d,%s Z" fill="#fff" opacity=".28"/><path d="M%d,%s L%d,%s L%d,%s L%d,%s Z" fill="#fff" opacity=".18"/>' % (
        gx0 + 250, K.f(gy0), gx0 + 320, K.f(gy0), gx0 + 140, K.f(gy1), gx0 + 70, K.f(gy1), gx0 + 360, K.f(gy0), gx0 + 388, K.f(gy0), gx0 + 208, K.f(gy1), gx0 + 180, K.f(gy1)))
    o.append('<g clip-path="url(#glass)">%s</g>' % ''.join(g))
    o.append('<rect x="%d" y="%s" width="%d" height="%s" rx="10" fill="none" %s/>' % (gx0, K.f(gy0), gw, K.f(gh), L_))
    # 控制台：比机身两边各凸出一点，上面摇杆和按键
    o.append('<rect x="%d" y="%s" width="%d" height="96" rx="24" fill="%s" %s/><rect x="%d" y="%s" width="%d" height="30" rx="15" fill="#e8f3cc"/><rect x="%d" y="%s" width="%d" height="96" rx="24" fill="none" %s/>' % (
        x0 - 34, K.f(cy), x1 - x0 + 68, PALE, L_, x0 - 28, K.f(cy + 8), x1 - x0 + 56, x0 - 34, K.f(cy), x1 - x0 + 68, L_))
    jx = x0 + 150
    o.append('<path d="M%d,%s V%s" stroke="%s" stroke-width="13" stroke-linecap="round"/><circle cx="%d" cy="%s" r="27" fill="url(#gold)" %s/><ellipse cx="%d" cy="%s" rx="42" ry="13" fill="%s"/>' % (
        jx, K.f(cy + 54), K.f(cy - 6), DARK, jx, K.f(cy - 18), L_, jx, K.f(cy + 58), DARK))
    o.append('<circle cx="%d" cy="%s" r="30" fill="url(#gold)" %s/><circle cx="%d" cy="%s" r="14" fill="%s" opacity=".55"/>' % (x1 - 150, K.f(cy + 46), L_, x1 - 154, K.f(cy + 42), PALE))
    # 投币口（右）、取物口（左）
    o.append('<rect x="%d" y="%s" width="104" height="120" rx="16" fill="%s" %s/><rect x="%d" y="%s" width="13" height="46" rx="6.5" fill="%s"/><rect x="%d" y="%s" width="13" height="46" rx="6.5" fill="%s"/>' % (
        x1 - 190, K.f(cy + 136), PALE, L_, x1 - 166, K.f(cy + 170), DARK, x1 - 122, K.f(cy + 170), DARK))
    o.append('<rect x="%d" y="%s" width="140" height="92" rx="20" fill="%s" stroke="%s" stroke-width="10"/>' % (x0 + 60, K.f(yb - 140), DARK, DARK))
    o.append('<clipPath id="outc"><rect x="%d" y="%s" width="128" height="80"/></clipPath><g clip-path="url(#outc)">%s</g>' % (x0 + 66, K.f(yb - 134), capsule(x0 + 136, yb - 58, 38, GOLD, -20)))
    o.append(''.join('<circle cx="%d" cy="%s" r="30" fill="%s"/><circle cx="%d" cy="%s" r="11" fill="%s"/>' % (x, K.f(yb), DARK, x, K.f(yb), PALE) for x in (x0 + 70, x1 - 70)))
    # 门头（定稿缩小）
    o.append('<image href="%s" x="%s" y="0" width="%d" height="%s" preserveAspectRatio="none"/><rect x="%s" y="0" width="%d" height="%s" rx="16" fill="none" stroke="%s" stroke-width="8"/>' % (
        uri(mt), K.f(mx), mw, K.f(mh), K.f(mx), mw, K.f(mh), DARK))
    k = w / W0; H0 = yb + 30
    return svg(w, H0 * k, '<g transform="scale(%s)">%s</g>' % (K.f(k), ''.join(o)), style='overflow:visible')

def prize(img_html, name, sub=None, h=360, w=None):
    """一件奖品 / 物料：图在上（统一高 h 的格子里垂直居中），名字和小字在下。w：这一列占多宽（贴纸的白边不占排版宽度，排得紧的地方要给够）"""
    return ('<div style="display:flex;flex-direction:column;align-items:center;gap:30px;%s"><div style="height:%dpx;display:flex;align-items:center;justify-content:center">%s</div><div class="cap">%s%s</div></div>'
            % ('flex:none;width:%dpx' % w if w else '', h, img_html, name, '<small>%s</small>' % sub if sub else ''))

def coaster(i):
    co = sorted(f for f in os.listdir(P['coaster']) if f.endswith('.png')); return os.path.join(P['coaster'], co[i])          # 0 剪影 1 生日快乐 2 挥手 3 指向 4 思考 5 竖指

def coaster_stack(ids, size, dx, dy=40, rot=(-10, 9, 0)):
    """几款杯垫叠着放：后面两张往左右错开、各转一点，前面一张正着压在中间（主办 10-18：杯垫可以新增几个款式叠在一起，要有层次感、不拥挤，不用全展示）"""
    (bl, br, fr), out = ids, []
    for i, x, y, r in ((bl, 0, 0, rot[0]), (br, 2 * dx, 0, rot[1]), (fr, dx, dy, rot[2])):
        out.append('<div style="position:absolute;left:%dpx;top:%dpx">%s</div>' % (x, y, stk(coaster(i), size, ring=14, edge=7, circle=90 / 98, style='display:block;transform:rotate(%ddeg)' % r)))
    return '<div style="position:relative;width:%dpx;height:%dpx">%s</div>' % (size + 2 * dx, size + dy, ''.join(out))

# 主办 10-18："扭蛋：200份参与奖 20份三等奖 5份二等奖 2份大奖。参与奖普通贴纸，三等奖杯垫，二等奖立牌，大奖钥匙扣吧"（立牌、钥匙扣按贤者礼遇那两样画）
GACHA = [('大奖', 2, '金属钥匙扣', '纳西妲披风印象'), ('二等奖', 5, '角色立牌', '旅叶知微主题 15cm'), ('三等奖', 20, '杯垫', '款式随机'), ('参与奖', 200, '贴纸', '款式随机')]
def m_gacha(n):
    imgs = [stk(P['keychain'], 230, ring=14, edge=7, thresh=40),
            stk(P['suitcase'], 440, ring=14, edge=7, thresh=60, opened=4, close=24),
            coaster_stack((3, 4, 2), 290, 140),
            '<div style="display:flex;align-items:center;gap:34px">%s%s</div>' % (stk(EMO[0], 200, ring=0, edge=7, thresh=120, style='transform:rotate(-8deg)'), stk(EMO[3], 210, ring=0, edge=7, thresh=120, style='transform:rotate(7deg)'))]
    def tier(i):
        rank, cnt, name, sub = GACHA[i]; hot = i == 0
        chip = '<span class="%s" style="font-size:56px;padding:16px 40px 13px">%s</span>' % ('gchip' if hot else 'chip', rank)
        num = '<div style="display:flex;align-items:baseline;gap:10px;color:%s"><span style="font-size:96px;line-height:1;%s">%d</span><span class="big" style="font-size:48px">份</span></div>' % (DEEP, fv(700), cnt)
        return ('<div style="background:%s;border-radius:44px;padding:44px 50px 52px;%s"><div style="display:flex;justify-content:space-between;align-items:center">%s%s</div>'
                '<div style="height:430px;display:flex;align-items:center;justify-content:center;margin-top:20px">%s</div>'
                '<div class="cap" style="margin-top:34px;font-size:56px">%s<small style="font-size:40px">%s</small></div></div>'
                % ('linear-gradient(160deg,#fff8d4,#ffe691)' if hot else '#eef7d2', 'box-shadow:0 0 0 6px #f0c443' if hot else '', chip, num, imgs[i], name, sub))
    grid = '<div style="display:grid;grid-template-columns:1fr 1fr;gap:44px">%s</div>' % ''.join(tier(i) for i in range(4))
    left = '<div style="flex:none;width:660px;margin:0 0 0 10px">%s</div>' % claw_svg(660)          # 照场方实物画的抓扭蛋机（10-18 前是转旋钮的扭蛋机 gacha_svg，留着给别处用）
    head = ('<div style="flex:1"><div class="big" style="font-size:72px">扭一扭，把纳西妲带回家</div>'
            '<div class="txt" style="margin-top:20px">现场设幸运扭蛋机，奖池共 %d 份奖品</div>'
            '<div style="margin-top:60px">%s</div>'
            '<div class="sub" style="margin-top:44px">奖品随机掉落，数量有限，先到先得</div></div>') % (sum(g[1] for g in GACHA), ''.join(
                '<div style="display:flex;gap:28px;align-items:center;margin-top:%dpx"><div style="flex:none;width:84px;height:84px;border-radius:50%%;background:linear-gradient(180deg,#86b90d,#5a980a);color:%s;display:flex;align-items:center;justify-content:center;font-size:50px;%s">%d</div>'
                '<div><div class="big" style="font-size:56px">%s</div>%s</div></div>' % (0 if i == 0 else 30, PALE, fv(700), i + 1, t, '<div class="sub" style="font-size:40px">%s</div>' % d if d else '')
                for i, (t, d) in enumerate([('获得扭蛋机会', '获得方式以现场公布为准'), ('摇杆移动抓爪', '对准扭蛋，按键抓取'), ('打开扭蛋，领取奖品', '')])))
    return ('<section class="mod" id="m-gacha">%s<div class="card">%s<div style="display:flex;gap:70px;align-items:center">%s%s</div>'
            '<div style="margin-top:80px;border-top:6px dotted #c7e08a;padding-top:70px"><div style="text-align:center;margin-bottom:60px"><span class="chip">奖池一览</span></div>%s</div></div></section>'
            % (deco(2600, 'r', 900, sparks=[(1840, 140, 130, GOLD, 10), (1990, 215, 70, 'white', -6)]), header('幸运扭蛋机', 'GACHA', n), left, head, grid))

def even_row(cells, widths, inner, pad, ring=18):
    """一排物件：两头留的空和物件之间的空看起来一样宽（贴纸白边不占排版宽度，要从空里扣掉）。cells 已经按 widths 定好宽"""
    n = len(cells); x = (inner - sum(widths) - (n - 1) * (pad + ring)) / (n + 1)
    return '<div style="display:flex;justify-content:space-between;align-items:flex-end;padding:0 %dpx">%s</div>' % (max(0, round(x)), ''.join(cells))

def m_games(n):
    # 主办 10-18："所有问答猜歌等和小游戏挑战给妲猫猫贴纸"；"原壶原琴等去掉因为人太多不好展示"（厨力展示整块去掉）
    cells = ''.join('<div style="background:#eef7d2;border-radius:40px;padding:44px 20px 40px;display:flex;flex-direction:column;align-items:center;gap:26px">%s<div class="big" style="font-size:54px">%s</div></div>'
                    % (icon(k, 180), t) for k, t in [('eye', '找异常'), ('phones', '听音乐匹配场景'), ('quiz', '问答')])
    p1 = '<div class="big" style="font-size:66px">现场小游戏挑战</div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:36px;margin-top:40px">%s</div>' % cells
    lg = os.path.join(CACHE, 'hjty_logo.png')
    if not os.path.exists(lg): Image.open(P['hjty']).crop((174, 310, 1487, 1274)).save(lg)
    logo = '<img src="%s" style="width:300px;display:block">' % uri(lg)
    p2 = ('<div style="display:flex;gap:60px;align-items:center"><div style="flex:none;background:%s;border-radius:40px;padding:30px 36px;box-shadow:0 0 0 8px %s">%s</div>'
          '<div style="flex:1"><div class="big" style="font-size:62px">三消小游戏·分数挑战</div><div class="txt" style="margin-top:12px">线上互动会场「花间同游」的三消小游戏<br>现场比拼分数，看看谁是最高分</div></div></div>') % (PALE, '#cfe39b', logo)
    p3 = ('<div style="margin-top:80px;background:%s;border-radius:44px;padding:64px 70px;display:flex;gap:80px;align-items:center"><div style="flex:none">%s</div>'
          '<div style="flex:1"><span class="gchip">挑战奖励</span><div class="big" style="color:%s;font-size:68px;margin-top:34px">参与任意一项挑战<br>领取妲猫猫贴纸</div>'
          '<div class="txt" style="color:#d9ecb0;margin-top:16px">A5 大小，一整张</div></div></div>') % (DEEP, stk(P['catsheet'], 520, ring=14, edge=7, radius=12, style='transform:rotate(-3deg)'), PALE)
    sep = '<div style="border-top:6px dotted #c7e08a;margin:70px 0"></div>'
    return ('<section class="mod" id="m-games">%s<div class="card">%s%s%s%s%s</div></section>'
            % (deco(1900, 'l', 700, sparks=[(330, 150, 110, GOLD, -12)]), header('游戏挑战', 'GAME', n, GAME_TIME), p1, sep, p2, p3))

CLOVER = LIB + '03平面素材/四叶印/四叶印4.png'          # 主办 10-18："挂世界树上的改为你设计的四叶草图案之一了"——没说是哪一款，先拿四叶印 4 示意
def m_spots(n):
    std = P['standees']; im = Image.open(std); a = np.asarray(im.convert('RGBA'))[..., 3]
    cols = np.where((a > 30).any(axis=0))[0]; segs = []; s0 = cols[0]
    for c0, c1 in zip(cols[:-1], cols[1:]):
        if c1 - c0 > 40: segs.append((s0, c0 + 1)); s0 = c1
    segs.append((s0, cols[-1] + 1))
    tot = sum(x1 - x0 for x0, x1 in segs); avail = W - 2 * CARD_X - 2 * 96 - 40 * (len(segs) - 1) - 40; hk = min(520 / 3937, avail / tot)          # 一排放下全部人形立牌
    figs = ''.join('<div style="display:flex;align-items:flex-end;height:%dpx">%s</div>' % (round(3937 * hk) + 20, stk(std, round((x1 - x0) * hk), ring=12, edge=6, crop=(x0, 0, x1, 3937), thresh=80, close=20)) for x0, x1 in segs)
    print('人形立牌：%d 个，高 %d' % (len(segs), 3937 * hk))
    tag = '<div style="position:absolute;right:40px;top:-84px">%s</div>' % stk(CLOVER, 170, ring=12, edge=6, thresh=60, style='transform:rotate(14deg)')          # 四叶草挂件像贴纸一样贴在卡片右上角
    top = ('<div style="display:grid;grid-template-columns:1fr 1fr;gap:40px">'
           '<div class="panel" style="padding:50px 50px 54px"><span class="gchip">主打卡点</span><div class="big" style="margin-top:30px">花车布景·Coser 互动点</div><div class="sub" style="margin-top:10px">主题花车与花卉布景<br>还能和 Coser 合影</div></div>'
           '<div class="panel" style="position:relative;padding:50px 50px 54px"><span class="gchip">世界树</span>%s<div class="big" style="margin-top:30px">写下心愿·挂上世界树</div><div class="sub" style="margin-top:10px">在四叶草上写下给纳西妲的话<br>挂在世界树上，代替签名墙</div></div></div>') % tag
    mid = ('<div style="margin-top:70px;text-align:center"><span class="chip">还有这些</span></div><div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:50px;padding:0 10px">%s</div>'
           '<div class="cap" style="margin-top:40px">人形立牌</div>') % figs
    rp = os.path.join(CACHE, 'rollup_solid.png')          # 易拉宝展示图带一片半透明的地面投影，放在浅色卡片上是一块灰白板：只留不透明的易拉宝本体，投影用和别的物件一样的硬投影
    if not os.path.exists(rp):
        arr = np.asarray(Image.open(P['rollup']).convert('RGBA')).copy(); arr[..., 3] = np.where(arr[..., 3] > 235, 255, 0).astype(np.uint8)
        ys, xs = np.where(arr[..., 3] > 0); Image.fromarray(arr).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).save(rp)
    ru = '<img class="stk" src="%s" style="display:block;height:660px">' % uri(rp)
    bot = ('<div style="display:flex;gap:110px;align-items:center;justify-content:center;margin-top:80px"><div style="flex:none">%s</div>'
           '<div style="flex:none"><div class="big">易拉宝·海报</div><div class="sub" style="margin-top:10px">会场里还有易拉宝、海报和各种主题布置，<br>转一圈找找看</div>'
           '<div style="margin-top:30px;display:flex;gap:18px;flex-wrap:wrap"><span class="gchip">易拉宝 × 6</span><span class="gchip">海报 × 4</span></div></div></div>') % ru
    # 人形立牌没写数量：企划书写 4 个，素材里是 6 款（图上 6 款都放了）
    return ('<section class="mod" id="m-spots">%s<div class="card">%s%s%s%s</div></section>'
            % (deco(1800, 'r', 700, sparks=[(1850, 150, 100, 'white', 10)]), header('打卡美陈', 'PHOTO SPOT', n), top, mid, bot))

def num_steps(steps, gap=44):
    """1 2 3 步骤：暖黄圆底编号 + 粗标题 + 一行小字"""
    return ''.join('<div style="display:flex;gap:30px;align-items:center;margin-top:%dpx"><div style="flex:none;width:96px;height:96px;border-radius:50%%;background:linear-gradient(180deg,#fff0a0,#ffd84a);box-shadow:0 0 0 6px %s;display:flex;align-items:center;justify-content:center;font-size:56px;%s;color:%s">%d</div>'
                   '<div><div class="big" style="font-size:58px">%s</div><div class="sub">%s</div></div></div>' % (0 if i == 0 else gap, EDGE_C, fv(700), DARK, i + 1, t, d) for i, (t, d) in enumerate(steps))

def m_stamps(n):
    card = stk(P['stampcard'], 860, ring=16, edge=7, crop=CUT['visa'], radius=24, style='transform:rotate(-2deg)')
    steps = [('四叶草挂上世界树', '写下给纳西妲的心愿'), ('指定点位打卡', '或与现场 Coser 互动'), ('参与会场限定活动', '详情可咨询场地志愿者')]          # 集章卡背面印的「HOW TO 集章方式」；第一项主办 10-18 改了：世界树上挂四叶草
    st = num_steps(steps)
    # 主办 10-18："集章卡集满给手幅香片"
    rw = [prize(stk(P['banner'], 700, ring=14, edge=7, crop=CUT['banner'], radius=12, style='transform:rotate(-2deg)'), '手幅', h=330),
          '<div class="big" style="align-self:flex-start;margin-top:122px;font-size:90px;line-height:1;color:%s">＋</div>' % GREEN,
          prize(stk(P['scent'], 196, ring=14, edge=7, radius=16, crop=CUT['scent'], style='transform:rotate(4deg)'), '香片小卡', h=330)]
    reward = ('<div class="panel" style="margin-top:84px"><div style="display:flex;align-items:center;justify-content:center;gap:26px"><span class="chip">集章奖励</span><span class="txt">集齐三枚入境章，兑换</span></div>'
              '<div style="display:flex;justify-content:center;align-items:flex-end;gap:80px;margin-top:56px">%s</div></div>') % ''.join(rw)
    return ('<section class="mod" id="m-stamps">%s<div class="card">%s<div style="display:flex;gap:80px;align-items:center"><div style="flex:none;padding:10px 0 10px 16px">%s</div><div style="flex:1">%s</div></div>%s'
            '<div class="note" style="margin-top:44px">每完成一项盖一枚，顺序不限·集章卡随预约入场礼发放</div></div></section>'
            % (deco(1900, 'l', 600, sparks=[(330, 150, 100, GOLD, -10)]), header('集章挑战', 'STAMP RALLY', n), card, st, reward))

def m_freebies(n):
    bnd = first(P['band'], '5'); inner = W - 2 * CARD_X - 2 * 96 - 2 * 60          # 卡片里 .panel 的内宽
    # 预约入场礼：集章卡 + 手环（主办 10-18："手幅从入场环节删除，集章卡集满给手幅香片"）
    g1 = [prize(stk(P['stampcard'], 520, ring=12, edge=6, crop=CUT['visa'], radius=14, style='transform:rotate(-2deg)'), '集章卡', w=520),
          prize(stk(bnd, 720, ring=12, edge=6, radius=8, style='transform:rotate(-6deg)'), '入场手环', h=210, w=720)]          # 手环很扁：图框矮一些，名字贴着手环
    a = ('<div class="panel"><div style="display:flex;align-items:center;gap:26px;justify-content:center"><span class="chip">预约入场礼</span><span class="txt">实名预约的旅行者入场即领</span></div>'
         '<div style="margin-top:56px">%s</div></div>') % even_row(g1, [520, 720], inner, 60, 18)
    emo = ''.join('<div style="display:flex;align-items:center;justify-content:center;height:175px">%s</div>' % stk(EMO[i], 165 if i != 2 else 190, ring=0, edge=6, thresh=120) for i in range(4))
    g2 = [prize('<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px 22px;align-items:center;justify-items:center">%s</div>' % emo, '表情包贴纸 × 2', '4 款选 2', h=380),
          prize(stk(lift_alpha(P['hero']), 360, ring=14, edge=7, opened=6, close=30, thresh=96), '角色插画贴纸 × 1', '2 款选 1', h=380),
          prize('<div style="display:flex;gap:24px">%s%s</div>' % (stk(P['card1'], 180, ring=12, edge=6, radius=12, crop=cardcut(P['card1']), style='transform:rotate(-5deg)'), stk(P['card2'], 180, ring=12, edge=6, radius=12, crop=cardcut(P['card2']), style='transform:rotate(5deg)')), '小卡 × 1', '2 款选 1', h=380)]
    ways = ''.join('<div style="flex:1;background:%s;border-radius:36px;padding:30px 20px;text-align:center;box-shadow:0 0 0 6px #cfe39b"><div class="big" style="font-size:56px">%s</div></div>' % (PALE, w) for w in ('预约入场', 'Coser 互动', '打卡点打卡'))
    b = ('<div class="panel" style="margin-top:56px"><div style="text-align:center"><span class="chip">无料物料组</span></div>'
         '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:30px;margin-top:50px;align-items:end">%s</div>'
         '<div class="txt" style="text-align:center;margin-top:60px">完成以下任意一项，领取一组</div><div style="display:flex;gap:36px;margin-top:30px">%s</div>'
         '<div class="txt" style="text-align:center;margin-top:40px"><span class="x">参与其中两项，就能集齐全部款式</span></div></div>') % (''.join(g2), ways)
    # 主办 10-18："上海场额外做一个杯垫任务，关注场方决定的合作公众号给一个，限量100"
    c = ('<div style="margin-top:56px;background:linear-gradient(160deg,#fff8d4,#ffe691);box-shadow:0 0 0 6px #f0c443;border-radius:44px;padding:64px 80px;display:flex;gap:90px;align-items:center">'
         '<div style="flex:none">%s</div><div style="flex:1"><span class="chip">上海场限定</span><div class="big" style="font-size:76px;margin-top:30px">杯垫任务</div>'
         '<div class="txt" style="margin-top:14px">关注场方合作公众号，领取杯垫一枚</div>'
         '<div style="margin-top:26px;display:flex;align-items:baseline;gap:12px;color:%s"><span class="big" style="font-size:54px;color:%s">限量</span><span style="font-size:116px;line-height:1;%s">100</span><span class="big" style="font-size:54px;color:%s">份</span><span class="sub" style="margin-left:28px">先到先得</span></div>'
         '<div class="sub" style="margin-top:18px">合作公众号以现场公布为准</div></div></div>') % (coaster_stack((0, 5, 1), 320, 140), DEEP, DEEP, fv(700), DEEP)
    arrow = svg(80, 80, '<g transform="scale(%s)">%s</g>' % (K.f(80 / 24), mc('arrow_right', GREEN)), style='flex:none;margin:-8px 0')          # MingCute arrow_right；80 px 时线宽约 6.7，和旁边 48 px 粗体字的笔画差不多
    rows = [('集齐三枚入境章', '手幅 + 香片小卡'), ('问答·猜歌·小游戏挑战', '妲猫猫贴纸 A5 一整张'), ('幸运扭蛋机', '钥匙扣 / 立牌 / 杯垫 / 贴纸')]
    d = ('<div class="panel" style="margin-top:56px"><div style="text-align:center"><span class="chip">其他奖励</span></div>%s</div>'
         % ''.join('<div style="display:flex;align-items:center;gap:30px;margin-top:%dpx;padding:28px 44px;background:%s;border-radius:30px"><div class="big" style="font-size:48px;flex:1">%s</div>%s<div class="big x" style="font-size:48px;flex:1;text-align:right">%s</div></div>'
                   % (44 if i == 0 else 20, PALE, a_, arrow, b_) for i, (a_, b_) in enumerate(rows)))
    return ('<section class="mod" id="m-freebies">%s<div class="card">%s%s%s%s%s</div></section>'
            % (deco(2400, 'r', 800, sparks=[(1850, 140, 120, GOLD, 10), (330, 190, 76, 'white', -12)]), header('无料领取', 'FREEBIES', n), a, b, c, d))

def m_tickets(n):
    s = lambda key, w_, **kw: stk(P[key], w_, ring=12, edge=6, **kw); inner = W - 2 * CARD_X - 2 * 96 - 2 * 60
    badges = '<div style="display:flex">%s</div>' % ''.join(s('badge%d' % i, 130, thresh=60, style='margin:-24px -24px -24px %dpx' % (-24 if i == 1 else -46)) for i in (1, 2, 3))          # 三枚吧唧叠 22
    sw = [260, 310, 220, 350]
    sch = [prize(s('bag', 260, thresh=40), '精致手袋', w=sw[0]), prize(s('ticket', 310, crop=piece(P['ticket'], 0), thresh=40), '限量透光门票', w=sw[1]),
           prize(s('nfc', 170, thresh=40), 'NFC 闪卡', '月草赐慧主题', w=sw[2]), prize(badges, '75mm 双闪吧唧', 'A / B / C 自选一款', w=sw[3])]
    mini = lambda key, w_, **kw: stk(P[key], w_, ring=8, edge=4, **kw)
    inc = ('<div style="flex:none;width:640px;align-self:center;box-sizing:border-box;background:%s;border-radius:40px;box-shadow:0 0 0 6px #cfe39b;padding:44px 30px 50px;text-align:center">'
           '<div class="big" style="font-size:52px;color:%s">＋ 学者礼遇全部内容</div>'
           '<div style="display:flex;justify-content:center;align-items:center;gap:36px;margin-top:40px">%s</div></div>'
           % (PALE, DEEP, mini('bag', 110, thresh=40) + mini('ticket', 140, crop=piece(P['ticket'], 0), thresh=40) + mini('nfc', 72, thresh=40) + mini('badge1', 92, thresh=60)))          # 用户：原来这一格只有一行字，空
    gw = [260, 380, 640]
    sage = [prize(s('keychain', 220, thresh=40), '金属钥匙扣', '纳西妲披风印象', h=390, w=gw[0]), prize(stk(P['suitcase'], 380, ring=12, edge=6, thresh=60, opened=4, close=24), '角色立牌', '旅叶知微主题 15cm', h=390, w=gw[1]), inc]
    tier = lambda name, price, colour, body: ('<div style="background:%s;border-radius:44px;padding:50px 60px 56px"><div style="display:flex;align-items:center;justify-content:space-between">'
                                               '<span class="chip" style="font-size:58px;padding:18px 40px 15px">%s</span><span class="gchip" style="font-size:64px">%s</span></div>%s</div>' % (colour, name, price, body))
    t1 = tier('学者礼遇', '¥27', '#eef7d2', '<div style="margin-top:56px">%s</div>' % even_row(sch, sw, inner, 60))
    t2 = tier('贤者礼遇', '¥57', '#e3f0bd', '<div style="margin-top:56px">%s</div>' % even_row(sage, gw, inner, 60))
    t3 = tier('智慧之众', '免费报名', '#f2f8de', '<div class="txt" style="margin-top:34px">免费报名，实名入场，参与全部活动<br>领取预约入场礼：集章卡、入场手环</div>')          # 合作票务平台票档写的是「智慧之众 免费报名」
    return ('<section class="mod" id="m-tickets">%s<div class="card">%s%s<div style="height:44px"></div>%s<div style="height:44px"></div>%s'
            '<div class="note" style="margin-top:44px">礼遇周边于活动现场凭票领取，领取点以现场指引为准</div></div></section>'
            % (deco(2400, 'l', 800, sparks=[(1850, 150, 110, 'white', -10)]), header('门票礼遇', 'TICKET', n), t1, t2, t3))

JOIN_TITLE = '【上海主会场】旅叶知微·2026 纳西妲生日会线下庆典'          # 合作票务活动页上的标题（用户 10-18 发的截图），主办周边合作店铺
def m_join(n):
    """报名方式：合作票务小程序报名。左边小程序码（白卡，不转角度，好扫），右边三步；下面写活动页标题，方便在合作票务平台里认出来"""
    code = ('<div style="flex:none;width:560px;box-sizing:border-box;background:#fff;border-radius:48px;box-shadow:0 0 0 12px %s,0 0 0 20px %s,14px 22px 0 20px rgba(47,98,5,.5);padding:56px 60px 40px;text-align:center">'
            '<img src="%s" style="display:block;width:440px;height:440px">'
            '<div class="big" style="font-size:54px;margin-top:28px">微信扫码报名</div></div>') % (PALE, EDGE_C, uri(os.path.join(SRC, '报名小程序码.jpeg')))          # 用户 10-18 给的小程序码原图（800 × 800，白底）
    steps = [('微信扫码，进入活动页', '或打开合作票务小程序，搜索「旅叶知微」'), ('选择票档', '学者 ¥27·贤者 ¥57·智慧之众 免费'), ('提交报名', '活动当天到场，实名核验入场')]
    page_ = ('<div class="panel" style="margin-top:84px;text-align:center"><span class="chip">合作票务活动页</span>'
             '<div class="big" style="font-size:54px;margin-top:28px">%s</div><div class="sub" style="margin-top:8px">主办：周边合作店铺</div></div>') % JOIN_TITLE
    return ('<section class="mod" id="m-join">%s<div class="card">%s<div style="display:flex;gap:100px;align-items:center;padding:20px 0 0 30px">%s<div style="flex:1">%s</div></div>%s</div></section>'
            % (deco(1700, 'r', 700, sparks=[(1850, 150, 100, GOLD, 10)]), header('报名方式', 'HOW TO JOIN', n), code, num_steps(steps, 56), page_))

def m_notice(n):
    def col(title, items, colour, cols=1):
        li = ''.join('<div class="txt" style="font-size:46px;display:flex;gap:18px;margin-top:10px"><span class="x" style="flex:none">·</span><span>%s</span></div>' % i for i in items)
        return ('<div style="background:%s;border-radius:40px;padding:44px 50px 48px"><span class="chip">%s</span><div style="margin-top:26px;display:grid;grid-template-columns:repeat(%d,1fr);column-gap:40px">%s</div></div>'
                % (colour, title, cols, li))
    wear = col('推荐着装', ['纳西妲、须弥及《原神》相关角色 Cosplay', '纳西妲主题公式服、联动服、同人服、印象服', '日常装、JK、Lolita、汉服等均可入场'], '#eef7d2')
    nowear = col('不建议 / 禁止着装', ['恶意丑化角色、过度 OOC 的造型', '含攻击性、争议性或易引起不适元素的服饰', '过度暴露等不适宜公开场合的着装'], '#f4f1d4')
    rules = col('场内规范', ['禁止携带火种、喷罐彩带及易燃易爆危险品', '不建议携带大型道具、模型武器等占用场地的道具', '拍摄他人前请先征得对方同意，禁止偷拍、跟拍', '禁止携带宠物入场（工作犬除外）', '请保持现场秩序与卫生，妥善保管个人物品'], '#eef7d2')
    return ('<section class="mod" id="m-notice">%s<div class="card">%s%s<div style="height:36px"></div>%s<div style="height:36px"></div>%s</div></section>'
            % (deco(1400, 'l', 600, sparks=[(1850, 150, 100, 'white', 10)]), header('入场须知', 'NOTICE', n), wear, nowear, rules))

FOOT_GAP = 170          # 页脚色带上沿（右端）离上一块卡片下沿
def m_footer(n=None):
    """页脚：斜 -3° 的主绿色带（上沿斜纹边）+ 妲猫猫从色带后面探出半身。整块往上提、层级比卡片高：妲猫猫叠在上一块卡片的右下角（那里正好空着），
    色带离卡片只留 FOOT_GAP（用户：原来妲猫猫被上面的模块挡住，下面还空出一大片浅绿）"""
    rise = W / 2 * math.tan(math.radians(3)); yr = 420; yl = yr + 2 * rise; h = round(yl + 580)
    s_ = [C.cat('挥手', 1600, yr + 30 + 560 * (1 - .69) - 40, 560)[0],
          '<g filter="url(#lift)"><path d="M-40,%s L%d,%s L%d,%d L-40,%d Z" fill="url(#band)"/></g>' % (K.f(yl), W + 40, K.f(yr), W + 40, h + 40, h + 40),
          '<path d="M-40,%s L%d,%s L%d,%s L-40,%s Z" fill="url(#stripe)"/>' % (K.f(yl), W + 40, K.f(yr), W + 40, K.f(yr + 30), K.f(yl + 30))]
    lines = [('以上图片仅供参考，活动内容以现场为准', 46, PAPER, 700), ('主办：第四届纳西妲生日会制作组　物料：周边合作店铺　插画：@主视觉画师', 38, PAPER, 500),
             ('本活动为同人企划，与《原神》官方无关；《原神》相关素材的权利归米哈游所有', 32, '#d9ecb0', 500)]
    y = yl + 150; o = []
    for s, size, colour, wg in lines:
        o.append(C.t(esc(s), 130, y, size, fill=colour, wght=wg, anchor='start', ls=.03)); y += size * 1.9
    o.append(C.t('「旅叶知微」第四届纳西妲生日会', 130, y + 60, 64, fill=GOLD, wght=700, anchor='start', ls=.04))
    assert y + 60 < h - 120, '页脚的字太靠底'
    return ('<section id="m-footer" style="height:%dpx;margin-top:%dpx;z-index:3">%s</section>'
            % (h, FOOT_GAP - 90 - yr, svg(W, h, '<g filter="url(#ceil)">%s%s</g>' % (''.join(s_), ''.join(o)), style='display:block')))          # 90 是上一块 .mod 的下边距

MODS = dict(头图=m_hero, 活动信息=m_info, 当日流程=m_schedule, Coser=m_coser, 舞台企划=m_stage, 扭蛋机=m_gacha, 游戏挑战=m_games,
            打卡美陈=m_spots, 集章挑战=m_stamps, 无料领取=m_freebies, 门票礼遇=m_tickets, 报名方式=m_join, 入场须知=m_notice, 页脚=m_footer)
# ↓ 长图里模块的顺序。删掉一行就少一块（编号会自动重排），调换行就是调换顺序
MODULES = ['头图', '活动信息', '当日流程', 'Coser', '舞台企划', '扭蛋机', '游戏挑战', '打卡美陈', '集章挑战', '无料领取', '门票礼遇', '报名方式', '入场须知', '页脚']

def page(mods):
    secs = []; n = 0
    for m in mods:
        if m in ('头图', '页脚'): secs.append(MODS[m]())
        else: n += 1; secs.append(MODS[m](n))
    ceil = '<filter id="ceil" filterUnits="userSpaceOnUse" x="-100" y="-100" width="2400" height="40000" color-interpolation-filters="sRGB"><feComponentTransfer>%s</feComponentTransfer></filter>' % ''.join('<feFunc%s type="linear" slope="%s"/>' % (c, K.f(.9 / .935)) for c in 'RGB')
    defs = '<svg width="0" height="0" style="position:absolute"><defs>%s%s</defs></svg>' % (C.DEFS, ceil)
    return ('<!doctype html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s<div id="page">%s</div>'
            '<script>window.addEventListener("load",function(){var r=[];document.querySelectorAll("#page>section").forEach(function(s){r.push([s.id,s.offsetTop,s.offsetHeight])});'
            'document.body.setAttribute("data-m",JSON.stringify({h:document.getElementById("page").offsetHeight,s:r}))})</script></body></html>') % (CSS, defs, ''.join(secs))

def measure(html):
    p = os.path.join(OUT, '_measure_%d.html' % os.getpid()); open(p, 'w', encoding='utf-8').write(html)
    try:
        r = subprocess.run([K.CHROME, '--headless=new', '--disable-gpu', '--allow-file-access-from-files', '--window-size=2160,4000', '--virtual-time-budget=15000', '--dump-dom', 'file://' + p], capture_output=True, timeout=300, text=True)
    finally: os.unlink(p)
    m = re.search(r'data-m="([^"]+)"', r.stdout); assert m, r.stderr[-2000:]
    return json.loads(m.group(1).replace('&quot;', '"'))

def preview(mods, path):
    """只排几块看效果（不出切图和缩略图）：python3 make_yitu.py 预览 头图 活动信息"""
    html = page(mods); H = measure(html)['h']; K.shoot(html, path, W, min(H, 12000), os.path.dirname(path)); print('预览 →', path, H)

def render(mods, name):
    html = page(mods); info = measure(html); H = info['h']; print('长图高 %d px，%d 块' % (H, len(info['s'])))
    T = 6000; tiles = []
    for i, y in enumerate(range(0, H, T)):
        th = min(T, H - y); png = os.path.join(OUT, '_tile_%d.png' % i)
        K.shoot(html.replace('<div id="page">', '<div id="page" style="margin-top:-%dpx">' % y), png, W, th, OUT); tiles.append(png)
    full = Image.new('RGB', (W, H), 'white')
    for i, p in enumerate(tiles):
        t_ = Image.open(p).convert('RGBA'); bg = Image.new('RGBA', t_.size, (255, 255, 255, 255)); bg.alpha_composite(t_); full.paste(bg.convert('RGB'), (0, i * T)); os.unlink(p)
    out = os.path.join(OUT, '%s.png' % name); full.save(out); full.save(out[:-4] + '.jpg', quality=92)
    cut = os.path.join(OUT, '%s_切图' % name); os.makedirs(cut, exist_ok=True)
    for f in os.listdir(cut): os.unlink(os.path.join(cut, f))
    for i, (sid, top, hh) in enumerate(info['s']):
        full.crop((0, top, W, min(H, top + hh))).save(os.path.join(cut, '%02d_%s.png' % (i, sid[2:])))
    small = full.resize((540, round(H * 540 / W)), Image.LANCZOS); small.save(os.path.join(OUT, '_%s_缩略.png' % name))
    print('→', out); return out, info

if __name__ == '__main__':
    SCHEDULE = SCHEDULE_1024; GAME_TIME = '14:30 – 16:00'          # 上海 10.24 的流程（10-22 改：主持人 17:00 撤，小游戏提前）
    args = sys.argv[1:]; mods = MODULES[:]
    if args and args[0] == '预览': preview([m for m in MODULES if m in args[1:]], os.path.join(OUT, '_预览.png')); sys.exit()
    if args and args[0] == '去掉': mods = [m for m in mods if m not in args[1:]]
    render(mods, '一图流_上海主会场_1024' + ('_去掉' + '、'.join(args[1:]) if len(mods) < len(MODULES) else ''))
    print('\n要主办确认的：'); [print(' -', t) for t in TODO]
