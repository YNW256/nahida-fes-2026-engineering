# -*- coding: utf-8 -*-
"""商场中庭的吊旗和双挂布（2026-10-15 需求表「10.25 纳西妲应援 北中庭」），兼做新的易拉宝：
    大吊旗     1.2 × 8 m（宽 × 高）4 幅   → 版面 120 × 800（单位 cm）
    镜面双挂布 1.2 × 3 m 20 幅            → 版面 120 × 300（2:5）
    易拉宝     80 × 200（用户的易拉宝导出图是 80 × 213.3，下面 13.3 cm 进底座）→ 同一版式画到 120 × 320 再按 80 宽出
    python3 make_banners.py           出预览（每厘米 5 像素）和总览
    python3 make_banners.py final [名字…]   出印刷文件（RGB 和 CMYK 都出；大吊旗 72/50/30 dpi，双挂布 100/72/50 dpi，易拉宝 150/112.5 dpi）；
                                         给了名字（如 林中回眸 用户易拉宝）就只出名字里带这几个词的
用户原话："设计用易拉宝那种沉浸式的就好"；三张新柄图"需要和之前的三张插画海报图（行李箱、抬头、林中）一起用"；群里："图你们可以商量自选"，
"用图的话，可以把作者老师的名字都挂上去。算署名"。胡桃吊旗"只是给你看大概样式，设计的并不好，不用抄袭"。
第二版（用户看第一版后）：
  "大吊旗 1.2×8 m 的角色比例太小了，需要参考胡桃那种人物身高比例（纳西妲相对矮一点点，但也不能差太远吧），左右裁剪一些掉是被允许的"
    → 胡桃那几幅人物占旗高约 62%，这里头顶到脚底取 460 cm（57.5%），头顶压在 NAHIDA 下半截上，左右可以出画。
  "现在的'纳'字视觉上严重偏右，'生日快乐'又被挤得有点小" → 竖排时每个字按字身（不含拖出去的笔画尾巴）居中；生日快乐放大。
  "双挂布的新的四张和之前的易拉宝还有比较大的差异，主要是 NAHIDA 的字……阿里妈妈方圆体 bold round，然后转换为形状，仔细调节下方的点，
    来实现粗细不变，纵向拉长" → 直接用用户导出的这份矢量（下载文件夹 nahida文字拉长.svg，上绿 #84b445 下奶白 #f7fce8 的渐变、70% 不透明度）。
    双挂布的各元素位置照用户易拉宝量出来的数对齐（NAHIDA 宽 14.5–104.5、上沿 49；顶上一行 36.5；标题 220.9；日期 267.1）。
  "新的三张图在小图里看起来的大小差别很大" → 每张量出头顶和脚底，按同样的身高摆；站姿是 Q 版大头，身高取九成。
  "后面的文字实在是太细了""大吊旗下面的文字……会完全看不清的，要不就去掉" → 小字全部加粗；大吊旗去掉活动名和主办两行，只留日期和署名，都放大。
  "署名可以稍微更明显一点" → 署名单独放进一枚胶囊，紧跟在日期下面。画师：竖琴 画师B、站姿 画师C（小红书）、花丛 画师D（群里 设计协作者 打的是"画师D"）、
    林中回眸 / 行李箱 / 抬头 主视觉画师。"物料：周边合作店铺"用户说可删可留，这里删了，落款少一行。
  "出血少量预留就行（也就是边缘附近不要放关键元素）"；"RGB 还是 CMYK 都要有，分辨率可以多留一些选项"；"易拉宝可以加，可以直接用双挂布"。
三张新图没有背景：背景用代码画（渐变、网点、光束、光斑）加 Codex 出的枝叶位图（用户同意直接用）和主视觉里的蝴蝶切图，不拿别的画师的画当背景拼。
抬头、行李箱两款双挂布直接用用户的易拉宝样式 1、2（80×200 的上面 200 cm）。不做大面积深绿实地（用户：深绿印刷容易翻车）。
2026-10-17 加第七款「镜框」（画师 画师E，小红书「六神花露水x」里纳西妲那张；用户要到授权："用作线下活动的陈美装饰使用"，回复"可以的～"）：
  用户："需要做一下新的大吊旗、双挂布，还是和之前一样的方法。作者名字见图"；素材就是帖子页的截图（1200 × 2085，"这张就是素材"）。
  画里自带镜子、花和花瓣，只有底是平的浅灰：抠图见 prep_rafa.py。整张画垫在 NAHIDA 下面，人物再单独盖一层（和林中回眸一样，NAHIDA 夹在背景和人物之间）。"""
import os, re, sys, math, json
ME = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(ME); SH = os.path.join(ROOT, '生咖PLUS套餐_交付')
sys.path.insert(0, os.path.join(ROOT, '工具')); sys.path.insert(0, SH)
import numpy as np, cv2
import kit as K
import make_posters as MP
import make_posters_mhy as M
import make_package as PK
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
f = K.f

LIB = '<美术素材库>/'
SRC = os.path.join(ME, '素材（画师授权图，勿外传）')
NAH_SVG = os.path.join(SRC, 'NAHIDA拉长（用户在Affinity里调的矢量，20261015）.svg')
TMP = os.path.join(ME, '_临时'); OUT = os.path.join(ME, '输出'); os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
PXU = 5.0          # 每厘米多少像素（预览）；出印刷文件时改
G, CREAM = M.G, M.CREAM
EVENT = '「旅叶知微」2026第四届纳西妲生日会 · 线下庆典'          # 易拉宝上的写法
HOST = '主办：第四届纳西妲生日会制作组'
DATE = '2026.10.27'
ARTIST = {'镜框': '@画师E', '竖琴': '@画师B', '站姿': '@画师C', '花丛': '@画师D', '行李箱': '@主视觉画师', '林中回眸': '@主视觉画师', '抬头': '@主视觉画师'}

# ---- 位图 ----------------------------------------------------------------------------------
def place(key, im, x, y, w, extra=''):
    """把图按宽度 w（cm）放在 (x, y)，先缩到这个精度需要的像素（只缩不放）"""
    h = w * im.height / im.width; tw = max(2, int(round(w * PXU)))
    if tw < im.width: im = im.resize((tw, max(2, int(round(tw * im.height / im.width)))), Image.LANCZOS)
    p = os.path.join(TMP, '%s_%dpx.png' % (key, im.width))          # 文件名带像素宽：换了大小不会误用旧的缓存
    if not os.path.exists(p): im.save(p)
    return '<image href="file://%s" x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none"%s/>' % (p, f(x), f(y), f(w), f(h), extra)

def sprite(path, cx, cy, h, rot=0, blur=0.0, flip=False, op=1.0, key='sp'):
    """装饰位图（枝叶、蝴蝶）：中心 (cx, cy)、高 h cm，可以转、镜像、虚化（blur 是高斯半径 cm，在预乘透明度上糊，边上不发黑）"""
    name = '%s_%s_%d_%d_%d_%d' % (key, os.path.basename(path)[:-4], int(h), int(rot), int(blur * 10), flip); p = os.path.join(TMP, '%s_%d.png' % (name, int(PXU * 100)))
    if not os.path.exists(p):
        im = Image.open(path).convert('RGBA')
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        k = h * PXU / im.height; im = im.resize((max(2, int(round(im.width * k))), max(2, int(round(im.height * k)))), Image.LANCZOS)
        if rot: im = im.rotate(-rot, resample=Image.BICUBIC, expand=True)
        a = np.asarray(im).astype(np.float32) / 255; sg = blur * PXU
        if sg > .3:
            pad = int(sg * 3) + 2; a = np.pad(a, ((pad, pad), (pad, pad), (0, 0))); pm = cv2.GaussianBlur(a[..., :3] * a[..., 3:4], (0, 0), sg); al = cv2.GaussianBlur(a[..., 3], (0, 0), sg)
            a = np.dstack([pm / np.maximum(al[..., None], 1e-4), al])
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA').save(p)
    w_, h_ = Image.open(p).size; w_, h_ = w_ / PXU, h_ / PXU
    return '<image href="file://%s" x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none"%s/>' % (p, f(cx - w_ / 2), f(cy - h_ / 2), f(w_), f(h_), ' opacity="%s"' % f(op) if op < 1 else '')

LEAF = lambda n: os.path.join(SH, '海报素材_位图（Codex生成，用户同意直接用）', '枝叶_%s.png' % n)
FLY = lambda n: LIB + '07动图工程/Spine/蝴蝶%d.png' % n

# 人物的量法（原图像素）：(文件, 两眼中点 x, 两眼中点 y, 脚底 y)。2026-10-15 夜按放大的头部细网格量的（上一版在粗网格上目测，竖琴、站姿、花丛的脸读偏了 120、80、200 像素）。
FIGS = {'竖琴': ('抠图_竖琴.png', 1283, 822, 3400), '站姿': ('抠图_站姿.png', 576, 367, 1750),
        '花丛': ('抠图_花丛.png', 1405, 693, 2650), '行李箱': (LIB + '02插画/主视觉图原图/人物.png', 3305, 920, 3200),
        '镜框': ('抠图_镜框.png', 599, 816, 1936)}          # 镜框：放大两倍量的，两眼 (540, 835) 和 (657.5, 797.5)，眼距 123、头往左歪约 18°；头宽（眼睛那排头发外沿）约 370；脚底这里是垂下来那块白布的下沿
# 画里自带背景的（镜子、花）：整张画垫在 NAHIDA 下面，人物这一层（prep_rafa.py 抠的）再盖在 NAHIDA 上面
LAYERED = {'镜框': '抠图_镜框_人物.png'}
# 摆法：(脸的 x, 脸的 y, 每像素多少 cm, 旋转°，负数是逆时针)，绕脸转。视觉居中不等于脸在正中：看的方向前面要留空间，手里拿东西的那边算进画面的分量。
# 8 m 这四个数是第四轮用户在 Affinity 里摆的示意（"大胆一些做构图和裁切……还可以旋转的……腿可以被文字和柔和渐变挡住"），
#   用特征点把示意里的人物和原图对齐算出来的（每张三百到六百多个内点）；行李箱按他说的"也需要微微下移"往下挪 12 cm。
# 视觉规范（第五轮，用户："当印刷品被并排放置的时候，角色高度不一致等等问题会很难受哦，所以麻烦你再按视觉规范调整一下"）：
#   几张画的头身比、视角都不一样（Q 版、写实、俯视、坐姿），头顶、眼睛、脚底没法同时对齐，按并排挂时最显眼的来：
#   ① 两眼连线：大吊旗都在 165（用户示意里 155–178，取中），双挂布都在 115；② 头宽（眼睛那一排头发外沿）：大吊旗约 132（示意里 123–140），
#   双挂布 56，这样眼距在 37–47 cm，脸看起来一样大；③ 标题、日期、署名的位置完全一样；④ 腿都压到标题后面的渐变里。
#   横向位置照视觉居中：看向哪边前面留空、手里的琴算分量（竖琴 67、花丛 64、站姿 66.5 是用户示意里的，行李箱 52.7 也是）。
EYE320, EYE25 = 165.0, 115.0
POS320 = {
    '竖琴': (67.0, EYE320, 132.0 / 645, 0.0),
    '花丛': (64.0, EYE320, 132.0 / 550, 0.0),
    '站姿': (66.5, EYE320, 132.0 / 420, -9.41),        # 放大以后脚出画了，逆时针转 9.4°（用户："对于第三张这种裁切之后脚不见了的，还可以旋转的"）
    '行李箱': (52.7, 191.0, .172, 0.0),                # 第七轮用户在对齐图上画线：再放大一点、往下挪，脚落到标题上方（头顶约 79、脚约 583）
    '镜框': (60.0, EYE320, .345, 0.0),                  # 看镜头，脸放正中；头宽 128、眼距 42。镜子的边框在旗子两边以外，上面一截是镜面
}
POS25 = {
    '竖琴': (64.0, EYE25, 56.0 / 645, 0.0), '站姿': (61.0, EYE25, 56.0 / 420, -9.41), '花丛': (63.0, EYE25, 56.0 / 550, 0.0),
    '镜框': (60.0, EYE25, 56.0 / 370, 0.0),
}
_CUT = {}
def figure(name, pos, key, fn=None):
    """人物按 pos = (脸的 x, 脸的 y, 每像素多少 cm, 旋转°) 摆，绕脸转。fn 给了就换一个同样大小的图（LAYERED 的人物层）。返回 (svg, 脚底的 y)"""
    fn0, fx, fy, feet = FIGS[name]; cx, cy, s, rot = pos; fn = fn or fn0
    if fn not in _CUT: _CUT[fn] = Image.open(fn if fn.startswith('/') else os.path.join(SRC, fn)).convert('RGBA')
    im = _CUT[fn]; tw = int(round(im.width * s * PXU)); wcm = im.width * s          # 版面上的宽按原图算（下面可能先放大了图）
    if name in LAYERED and tw > im.width * 1.5:          # 镜框只有 1200 宽，8 m 上要放大近 10 倍：交给 Chrome 一次放大，透明边上会出一串一像素一段的短线（印刷精度才看得出）。先自己在预乘透明度上放大
        k_ = min(tw / im.width, math.sqrt(12e6 / (im.width * im.height))); im = up_premul(im, k_, fn)          # 至多约 1200 万像素：放到 4 倍（4800 × 8340）Chrome 直接画不出来，人整个不见了
    body = place('fig_%s_%s%s' % (name, key, '' if fn == fn0 else '_p'), im, -fx * s, -fy * s, wcm)
    return '<g transform="translate(%s,%s) rotate(%s)">%s</g>' % (f(cx), f(cy), f(rot), body), cy + (feet - fy) * s * math.cos(math.radians(rot))

_UP = {}
def up_premul(im, k, fn):
    """在预乘透明度上用双线性放大 k 倍（不用 Lanczos：透明边上会振铃出一圈光边），再除回去"""
    ck = (fn, round(k, 3))
    if ck not in _UP:
        a = np.asarray(im).astype(np.float32) / 255; pm = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]]); w_, h_ = int(round(im.width * k)), int(round(im.height * k))
        pm = cv2.resize(pm, (w_, h_), interpolation=cv2.INTER_LINEAR); al = pm[..., 3:]
        rgb = np.where(al > 1e-3, pm[..., :3] / np.maximum(al, 1e-3), 0)
        _UP.clear(); _UP[ck] = Image.fromarray((np.clip(np.dstack([rgb, al]), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
    return _UP[ck]

def soften(body, y0, y1, sd, uid):
    """往下渐虚（用户易拉宝下方的"渐变模糊"）：y0 以上清楚，往下过渡到糊一半、y1 处糊到高斯半径 sd（cm）。三份叠起来，用渐变蒙版交叉过渡"""
    ym = (y0 + y1) / 2; o = []
    def band(gid, stops):
        return ('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s">%s</linearGradient>' % (gid, f(y0), f(y1), ''.join('<stop offset="%s" stop-color="%s"/>' % (f(o_), c_) for o_, c_ in stops))
                + '<mask id="%sm" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="-200" y="-200" width="600" height="1300"><rect x="-200" y="-200" width="600" height="1300" fill="url(#%s)"/></mask>' % (gid, gid))
    o.append(band(uid + 'a', ((0, '#fff'), (.5, '#000'), (1, '#000'))) + band(uid + 'b', ((0, '#000'), (.5, '#fff'), (1, '#000'))) + band(uid + 'c', ((0, '#000'), (.5, '#000'), (1, '#fff'))))
    o.append(M.blur_def(uid + 'f1', sd * .45) + M.blur_def(uid + 'f2', sd))
    o.append('<g mask="url(#%sam)">%s</g>' % (uid, body) + '<g mask="url(#%sbm)"><g filter="url(#%sf1)">%s</g></g>' % (uid, uid, body) + '<g mask="url(#%scm)"><g filter="url(#%sf2)">%s</g></g>' % (uid, uid, body))
    return ''.join(o)

# ---- 字 ------------------------------------------------------------------------------------
_NH = {}
def nah_src():
    """用户在 Affinity 里调好的 NAHIDA（阿里妈妈方圆体 Bold Round 转曲、下面的点往下拉，笔画粗细不变）。量出六个字母的实际范围，缓存"""
    if not _NH:
        s = open(NAH_SVG, encoding='utf-8').read(); _NH['d'] = re.findall(r'<path d="([^"]+)"', s)
        cache = os.path.join(TMP, '_NAHIDA范围.json')
        if os.path.exists(cache): _NH['box'] = json.load(open(cache))
        else:
            vx, vy, vw, vh, pw = 300.0, 400.0, 3500.0, 1900.0, 1750; ph = int(pw * vh / vw); q = vw / pw
            svg = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s %s %s %s"><rect x="0" y="0" width="5000" height="3000" fill="#fff"/><g fill="#000">%s</g></svg>' % (pw, ph, vx, vy, vw, vh, ''.join('<path d="%s"/>' % d for d in _NH['d']))
            pth = os.path.join(TMP, '_nah.png'); K.render_svg(svg, pth, pw, ph, TMP); a = np.asarray(Image.open(pth).convert('L')) < 128; ys, xs = np.where(a)
            assert xs.min() > 2 and ys.min() > 2 and xs.max() < pw - 3 and ys.max() < ph - 3, '视框太小'
            _NH['box'] = [vx + xs.min() * q, vy + ys.min() * q, vx + (xs.max() + 1) * q, vy + (ys.max() + 1) * q]; json.dump(_NH['box'], open(cache, 'w'))
    return _NH

def nahida(x0, y0, w, uid, top='#84b445', bot='#f7fce8', op=.7):
    """NAHIDA 左上角放在 (x0, y0)、宽 w；渐变和不透明度默认就是用户文件里的（上 #84b445 → 下 #f7fce8，70%）"""
    n = nah_src(); bx = n['box']; k = w / (bx[2] - bx[0]); h = (bx[3] - bx[1]) * k
    g = '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (uid, f(bx[1]), f(bx[3]), top, bot)
    return g + '<g opacity="%s" fill="url(#%s)" transform="translate(%s,%s) scale(%.6f) translate(%s,%s)">%s</g>' % (f(op), uid, f(x0), f(y0), k, f(-bx[0]), f(-bx[1]), ''.join('<path d="%s"/>' % d for d in n['d'])), (x0, y0, x0 + w, y0 + h)

def nahida_v(cx, cy, length, thick, colour, op):
    """大吊旗上竖排的 NAHIDA（第一版的写法，用户说"按之前的旋转90°方案挺好的"）：阿里妈妈方圆体细字，转 90° 从上往下读，墨迹长 length、字高 thick"""
    gd = ''
    if isinstance(colour, tuple):          # (上, 下) 两个颜色：竖着渐变（字先横排再转 90°，所以沿字的走向渐变）
        gid = 'nv%d' % (abs(hash(colour)) % 10 ** 6); gd = '<linearGradient id="%s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (gid, *colour); colour = 'url(#%s)' % gid
    l, r, t_, b_ = M.ink('NAHIDA', 10.0, 250, .04); s_, _ = M.put('NAHIDA', 0, 0, 10.0, colour, 250, .04)
    sx, sy = length / (r - l), thick / (b_ - t_)
    return gd + '<g opacity="%s" transform="translate(%s,%s) rotate(90) scale(%.5f,%.5f) translate(%s,%s)">%s</g>' % (f(op), f(cx), f(cy), sx, sy, f(-(r - l) / 2), f(-(b_ - t_) / 2), s_)

def size_for(s_, ink_h, wght, ls=0):
    """要让这行字的墨迹高 ink_h，字号该是多少"""
    l, r, t_, b_ = M.ink(s_, 10.0, wght, ls); return 10.0 * ink_h / (b_ - t_)

def phrase(y, ink_h, colour, flower, fx=(23.3, 96.7)):
    """✿ —— 这一次，在现实里与你相约 —— ✿（照易拉宝：两朵描边四叶花在 23.3 和 96.7，中间细线）"""
    sz = size_for(M.PHRASE, ink_h, 700, .14); s_, b = M.put(M.PHRASE, 60, y, sz, colour, 700, .14, ax='c'); my = (b[1] + b[3]) / 2; o = [s_]
    for sg, fx_ in ((-1, fx[0]), (1, fx[1])):
        e0 = b[2] if sg > 0 else b[0]
        o.append('<path d="M%s,%sH%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (f(e0 + sg * ink_h * .55), f(my), f(fx_ - sg * ink_h * 1.05), colour, f(ink_h * .085)))
        o.append(M.ring_flower(fx_, my, ink_h * 1.15, flower))
    return ''.join(o), b

def dated(y, ink_h, colour):
    sz = size_for(DATE, ink_h, 800, .32); s_, b = M.put(DATE, 60, y, sz, colour, 800, .32, ax='c'); my = (b[1] + b[3]) / 2
    return s_ + ''.join('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(x_), f(my), f(ink_h * .14), colour) for x_ in (b[0] - ink_h * 1.3, b[2] + ink_h * 1.3)), b

def credit_pill(y, ink_h, artist, colour, fill, line, fill_op=.62):
    """署名胶囊：「插画 @画师」，上沿在 y"""
    s_ = '插画　' + artist; sz = size_for(s_, ink_h, 800, .06); l, r, t_, b_ = M.ink(s_, sz, 800, .06)
    ph = ink_h * 2.15; pw = (r - l) + ph * 1.5; tx, _ = M.put(s_, 60, y + (ph - ink_h) / 2, sz, colour, 800, .06, ax='c')
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" fill-opacity="%s" stroke="%s" stroke-width="%s"/>' % (f(60 - pw / 2), f(y), f(pw), f(ph), f(ph / 2), fill, f(fill_op), line, f(ink_h * .07)) + tx), (60 - pw / 2, y, 60 + pw / 2, y + ph)

def small_lines(y, ink_h, colour, lines, gap=1.75):
    o = []; yb = y
    for i, s_ in enumerate(lines):
        sz = size_for(s_, ink_h, 750, .06); t_, b = M.put(s_, 60, y + i * ink_h * gap, sz, colour, 750, .06, ax='c'); o.append(t_); yb = b[3]
    return ''.join(o), yb

_GL = {}
def glyphs():
    """用户标题字（组合版）逐字拆开：九条路径按行分开；每行里高的路径是字的主体（每字一条），矮的是从字底下拖出去的笔画尾巴，归到横向重叠最多的那个字。
    每条路径的范围渲染一次量出来，缓存在 _临时"""
    if not _GL:
        s = open(M.FLAT + '艺术字/纳西妲生日快乐（组合，带蝴蝶和四叶印，矢量）.svg', encoding='utf-8').read()
        ps = [re.sub(r' (fill|opacity)="[^"]*"', '', p_) for p_ in re.findall(r'<path [^>]*/>', s) if 'opacity' not in p_]
        cache = os.path.join(TMP, '_标题字逐条路径范围.json')
        if os.path.exists(cache) and len(json.load(open(cache))) == len(ps): boxes = json.load(open(cache))
        else:
            VW, VH, M_ = 2915.659, 1177.239, 100.0; pw = 1558; ph = int(round(pw * (VH + 2 * M_) / (VW + 2 * M_))); q = (VW + 2 * M_) / pw; boxes = []
            for p_ in ps:
                svg = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s %s %s %s"><rect x="-200" y="-200" width="4000" height="2000" fill="#fff"/><g fill="#000">%s</g></svg>' % (pw, ph, -M_, -M_, VW + 2 * M_, VH + 2 * M_, p_)
                pth = os.path.join(TMP, '_glyph.png'); K.render_svg(svg, pth, pw, ph, TMP); a = np.asarray(Image.open(pth).convert('L')) < 128; ys, xs = np.where(a)
                boxes.append([xs.min() * q - M_, ys.min() * q - M_, (xs.max() + 1) * q - M_, (ys.max() + 1) * q - M_])
            json.dump(boxes, open(cache, 'w'))
        T = M.title_src(); mid = (T['line1_bot'] + T['line2_top']) / 2; lines = {1: [], 2: []}
        for p_, b in zip(ps, boxes): lines[1 if (b[1] + b[3]) / 2 < mid else 2].append((b, p_))
        for ln, items in lines.items():
            hmax = max(b[3] - b[1] for b, _ in items); mains = sorted([it for it in items if it[0][3] - it[0][1] > .6 * hmax], key=lambda it: it[0][0])
            gs = [{'box': list(b), 'main': list(b), 'paths': [p_]} for b, p_ in mains]
            for b, p_ in items:
                if any(p_ is m[1] for m in mains): continue
                g = max(gs, key=lambda g: min(b[2], g['box'][2]) - max(b[0], g['box'][0])); g['paths'].append(p_)
                g['box'] = [min(g['box'][0], b[0]), min(g['box'][1], b[1]), max(g['box'][2], b[2]), max(g['box'][3], b[3])]
            _GL[ln] = gs
        _GL['rows'] = {1: (T['chars_box'][1], T['line1_bot']), 2: (T['line2_top'], T['chars_box'][3])}
    return _GL

def title_v(cx, top, ch, line, uid, pitch=1.06, tones=('#96c414', '#84b403', '#578f08'), edge=CREAM, glow='#fbfee9', ew=.8, glow_op=.75):
    """标题字竖排：第 line 行的字逐个往下摞。字高 ch 按这一行的行高算；每个字按字身（不含拖出去的尾巴）的中线对准 cx。颜色和效果同 title_fx"""
    Gl = glyphs(); y0, y1 = Gl['rows'][line]; k = ch / (y1 - y0); o = []; fx = ch / 24.0
    o.append('<linearGradient id="%sg" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="%s"/><stop offset=".45" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (uid, f(y0), f(y1), *tones))
    o.append(M.blur_def(uid + 'b', 1.15 * fx)); boxes = []
    for i, g in enumerate(Gl[line]):
        gx = (g['main'][0] + g['main'][2]) / 2; ty = top + i * ch * pitch; tr = 'translate(%s,%s) scale(%.6f) translate(%s,%s)' % (f(cx), f(ty), k, f(-gx), f(-y0)); body = ''.join(g['paths'])
        o.append('<g filter="url(#%sb)" opacity="%s"><g transform="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round">%s</g></g>' % (uid, f(glow_op), tr, glow, glow, f(2 * 1.3 * fx / k), body))
        o.append('<g transform="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round">%s</g>' % (tr, edge, edge, f(2 * ew * fx / k), body))
        o.append('<g transform="%s" fill="url(#%sg)">%s</g>' % (tr, uid, body))
        bx = g['box']; boxes.append((cx + (bx[0] - gx) * k, ty + (bx[1] - y0) * k, cx + (bx[2] - gx) * k, ty + (bx[3] - y0) * k))
    return ''.join(o), (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)), boxes

def title_h(cx, top, iw, uid, deco, **kw):
    """用户的组合版标题字（两行，带弧线和四叶印），字的墨迹宽 iw"""
    left = cx - iw / 2; tt, box = M.title_fx(left, top, iw, uid, **kw)
    return M.title_deco(left, top, iw, deco) + tt, box

# ---- 背景 ----------------------------------------------------------------------------------
def backdrop(W, H, pal, uid, blobs=(), glows=(), rays=None, specks=()):
    """代码画的背景：竖向渐变 + 几团柔光 + 网点（45°，中间连成片、往外变小）+ 斜照的光束 + 光斑"""
    o = ['<linearGradient id="%sbg" x1="0" y1="0" x2="0" y2="1">%s</linearGradient><rect x="-2" y="-2" width="%s" height="%s" fill="url(#%sbg)"/>'
         % (uid, ''.join('<stop offset="%s" stop-color="%s"/>' % (f(o_), c_) for o_, c_ in pal['grad']), f(W + 4), f(H + 4), uid)]
    for i, (cx, cy, r, col, op) in enumerate(glows): o.append(M.halo(cx, cy, r, col, op, '%sh%d' % (uid, i)))
    for cx, cy, rx, ry, col, op, pitch in blobs:
        o.append('<g opacity="%s">%s</g>' % (f(op), MP.dots(MP.blob(cx, cy, rx, ry, fade=.55), pitch, rmin=pitch * .09, colour=col, box=(0, 0, W, H))))
    if rays: o.append(M.beams(*rays[:2], rays[2], colour=rays[3], uid=uid + 'bm', blur=rays[4]))
    if specks: o.append(M.bokeh(specks, colour='#fffef0', uid=uid + 'bk'))
    return ''.join(o)

def specks(seed, W, H, n, rr=(.25, .9), op=(.25, .7), y=(0, 1)):
    rng = np.random.default_rng(seed)
    return [(float(rng.uniform(4, W - 4)), float(rng.uniform(H * y[0], H * y[1])), float(rng.uniform(*rr)), float(rng.uniform(*op))) for _ in range(n)]

def fade(W, y0, y1, colour, op, uid, H):
    """人物下半截渐隐到底色（用户易拉宝的做法：底部渐到纯色再放字）：y0 处全透明，y1 处不透明度 op，再往下保持"""
    return ('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="%s" stop-opacity="0"/><stop offset="1" stop-color="%s" stop-opacity="%s"/></linearGradient>'
            '<rect x="-2" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (uid, f(y0), f(y1), colour, colour, f(op), f(y0), f(W + 4), f(H - y0 + 2), uid))

# ---- 每张图的配色 ----------------------------------------------------------------------------
#   grad 背景渐变；base 底部渐隐到的颜色；dot 网点；text 小字；deco 标题字装饰和四叶花；pill 署名胶囊的底
PAL = {
    '竖琴': dict(grad=[(0, '#f3fbf4'), (.38, '#ddf0e2'), (.72, '#bfe0c6'), (1, '#e8f4e8')], base='#eef7ec', dot='#ffffff', text='#3f7a2c', deco='#86bd78', nah=('#6fae74', .46), glow='#ffffff'),
    '花丛': dict(grad=[(0, '#fffae0'), (.38, '#f8f0bc'), (.72, '#e3e89e'), (1, '#f7f5d6')], base='#faf7dc', dot='#ffffff', text='#577c0e', deco='#a9c94c', nah=('#aebd3c', .46), glow='#fff7cf'),
    '站姿': dict(grad=[(0, '#f7fce8'), (.38, '#e7f0cd'), (.72, '#d1e3a4'), (1, '#eff5da')], base='#f3f8e2', dot='#ffffff', text='#4f8a0c', deco='#a6c95a', nah=('#8fb83c', .46), glow='#ffffff'),
    '行李箱': dict(grad=[(0, '#f4faea'), (.38, '#ddecc2'), (.72, '#bcda8e'), (1, '#e9f2d4')], base='#f0f7e0', dot='#ffffff', text='#4f8a0c', deco='#9cc556', nah=('#84b43a', .46), glow='#ffffff'),
    # 镜框：画里是橄榄绿的镜面、橙黄的花和花瓣，底取暖一点的奶黄；NAHIDA 大半压在镜面上，用奶白（8 m 的竖排往下渐到绿，下半截在浅底上）
    '镜框': dict(grad=[(0, '#fdfbec'), (.38, '#f5f0d2'), (.72, '#e7e6b4'), (1, '#f8f5e0')], base='#faf6e2', dot='#ffffff', text='#5a7f12', deco='#b3c35a',
               nah=(('#f8faea', '#a9bb4c'), .5), glow='#fffbe6', top25=(40.0, 64.0)),
}

# ---- 装饰：枝叶（Codex 生成的位图，生咖海报那批，用户同意直接用）和蝴蝶（主视觉里的切图）。每张换一套，不重复（用户第四轮："可以改成不重复的吗"）----
#   每项 (种类, 编号, x, y, 高, 转°, 虚化 cm, 不透明度[, 镜像])；种类 L 是枝叶、F 是蝴蝶。后层在人物后面，前层压在人物前面（近处大而虚）
def decos(items, key):
    o = []
    for it in items:
        kind, n, x, y, h, rot, bl, op = it[:8]; fl = len(it) > 8 and it[8]
        o.append(sprite(LEAF(n) if kind == 'L' else FLY(n), x, y, h, rot=rot, blur=bl, op=op, flip=fl, key=key))
    return ''.join(o)

DECO25 = {
    '竖琴': ([('L', 'A05', 10, 30, 40, -10, .8, .85), ('L', 'B11', 112, 152, 30, 150, .4, .9), ('F', 6, 104, 104, 8, 10, 0, .85), ('F', 8, 12, 142, 6.5, -12, 0, .7)],
             [('L', 'A12', 114, 6, 50, 205, 2.2, .9), ('L', 'B09', 5, 210, 42, -30, 1.6, .85), ('F', 6, 108, 190, 16, -14, 1.0, .8)]),
    '花丛': ([('L', 'B03', 110, 28, 44, 15, .8, .85, True), ('L', 'A11', 8, 160, 30, 30, .4, .9), ('F', 4, 14, 100, 8, -10, 0, .85), ('F', 7, 108, 134, 6.5, 12, 0, .7)],
             [('L', 'A08', 6, 4, 52, 25, 2.4, .9), ('L', 'A06', 116, 205, 40, 160, 1.6, .85), ('F', 1, 12, 192, 18, 14, .6, .85, True)]),
    '站姿': ([('L', 'A04', 12, 28, 42, -15, .8, .85), ('L', 'B05', 110, 158, 30, 20, .4, .9), ('F', 3, 104, 106, 8, 12, 0, .85), ('F', 5, 14, 136, 6.5, -10, 0, .7)],
             [('L', 'A07', 115, 4, 52, 200, 2.2, .9), ('L', 'B08', 4, 208, 40, -35, 1.6, .85), ('F', 2, 107, 190, 16, -10, 1.0, .8)]),    '镜框': ([('L', 'B12', 112, 30, 40, 15, .8, .85, True), ('F', 6, 12, 150, 7, -10, 0, .8)],
             [('L', 'A09', 6, 4, 50, 25, 2.4, .9), ('L', 'B10', 116, 208, 40, 160, 1.6, .85), ('F', 1, 108, 186, 15, -12, .8, .85)]),
}
DECO320 = {
    '竖琴': ([('L', 'A01', 12, 40, 60, -15, 1.2, .8), ('L', 'B04', 110, 300, 36, 20, .4, .9), ('F', 6, 106, 60, 10, 14, 0, .85), ('F', 8, 10, 470, 8, -8, 0, .7)],
             [('L', 'A12', 116, 4, 60, 205, 3.0, .9), ('L', 'B09', 3, 520, 56, -35, 2.2, .85), ('L', 'A06', 117, 760, 50, 160, 2.6, .8)]),
    '花丛': ([('L', 'B02', 108, 40, 58, 20, 1.2, .8, True), ('F', 4, 12, 70, 10, -10, 0, .85), ('F', 7, 110, 470, 8, 12, 0, .7)],
             [('L', 'A08', 4, 6, 60, 25, 3.0, .9), ('L', 'A11', 117, 520, 50, 160, 2.2, .85), ('L', 'B11', 3, 760, 50, -20, 2.6, .8)]),
    '站姿': ([('L', 'A04', 10, 40, 60, -20, 1.2, .8), ('F', 3, 108, 60, 10, 14, 0, .85), ('F', 5, 12, 480, 8, -8, 0, .7)],
             [('L', 'A07', 117, 2, 60, 200, 3.0, .9), ('L', 'B08', 3, 470, 58, -35, 2.2, .85), ('L', 'B06', 117, 760, 50, 160, 2.6, .8)]),
    '行李箱': ([('L', 'A03', 10, 92, 62, -20, 1.4, .8), ('L', 'B05', 108, 300, 38, 20, .4, .9), ('F', 4, 106, 150, 11, 14, 0, .85), ('F', 7, 12, 260, 8, -8, 0, .7), ('F', 2, 104, 515, 10, -20, 0, .8)],
              [('L', 'A07', 117, 2, 60, 200, 3.0, .9), ('L', 'B07', 3, 470, 58, -35, 2.2, .85), ('F', 1, 110, 420, 24, -14, .8, .85), ('L', 'A08', 117, 760, 50, 160, 2.6, .8)]),    '镜框': ([('L', 'B01', 110, 40, 58, 20, 1.2, .8, True), ('F', 6, 12, 300, 10, -10, 0, .85)],
             [('L', 'A02', 4, 6, 60, 25, 3.0, .9), ('L', 'A10', 117, 520, 50, 160, 2.2, .85), ('L', 'B10', 3, 760, 50, -20, 2.6, .8), ('F', 1, 108, 470, 22, -14, .8, .85)]),
}

# ---- 双挂布 / 易拉宝（2:5）-------------------------------------------------------------------
#   位置照用户易拉宝（80×200 导出图按 120 宽换算）：顶上一行墨迹 36.5–39.7；NAHIDA 14.5–104.5、上沿 49；标题字 220.9 起、字宽 71.2；日期 267.1 起、墨迹高约 4
Y25 = dict(phrase=36.5, phrase_h=3.2, nah=(14.5, 49.0, 90.0), title=220.9, iw=71.2, date=267.1, date_h=4.0)

def B25(name, H=300.0):
    W = 120.0; pal = PAL[name]; u = 'q%s' % {'竖琴': 'sq', '花丛': 'hc', '站姿': 'zz', '镜框': 'jk'}[name]
    o = [backdrop(W, H, pal, u + 'bd', blobs=((60, 120, 66, 92, pal['dot'], .55, 1.5), (60, 250, 70, 34, pal['dot'], .5, 1.4)),
                  glows=((60, 110, 70, pal['glow'], .65), (60, 250, 62, pal['glow'], .8), (95, 20, 60, '#fffdf0', .7)),
                  rays=(-6, -12, ((52, 9, 300, .3), (60, 5, 280, .22), (44, 4, 240, .18)), '#fffbe6', 1.6), specks=specks(3, W, 300, 26))]
    back, front = DECO25[name]; o.append(decos(back, 'b25'))
    if name in LAYERED:          # 整张画（镜子、花）垫在 NAHIDA 下面；镜框顶上的雕花正好在「这一次，在现实里与你相约」那一行，往上渐隐到底色，让这行字落在干净的底上
        art = soften(figure(name, POS25[name], '25')[0], 232, 278, .9, u + 'sa'); t0, t1 = pal['top25']
        o.append('<linearGradient id="%stg" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient>'
                 '<mask id="%stm" maskUnits="userSpaceOnUse" maskContentUnits="userSpaceOnUse" x="-200" y="-200" width="600" height="1300"><rect x="-200" y="-200" width="600" height="1300" fill="url(#%stg)"/></mask><g mask="url(#%stm)">%s</g>' % (u, f(t0), f(t1), u, u, u, art))
    nx, ny, nw = Y25['nah']; o.append(nahida(nx, ny, nw, u + 'nh')[0])
    fg, foot = figure(name, POS25[name], '25', LAYERED.get(name)); o.append(soften(fg, 232, 278, .9, u + 'sf'))
    o.append(decos(front, 'f25'))
    o.append(fade(W, 238, 272, pal['base'], .9, u + 'fd', H))
    o.append(phrase(Y25['phrase'], Y25['phrase_h'], pal['text'], pal['deco'])[0])
    tt, tb = title_h(60, Y25['title'], Y25['iw'], u + 'th', pal['deco']); o.append(tt)
    d_, db = dated(Y25['date'], Y25['date_h'], pal['text']); o.append(d_)
    p_, pb = credit_pill(db[3] + 3.4, 2.7, ARTIST[name], pal['text'], '#ffffff', pal['deco']); o.append(p_)
    c_, cb = small_lines(pb[3] + 3.0, 2.1, pal['text'], (EVENT, HOST)); o.append(c_)
    return ''.join(o), W, H

# ---- 有原背景的两张（林中回眸、抬头）：人物抠出来再放回去，和背景保持原来的对位 ----------------------------------
#   林中回眸没有分层（用户："你是需要自己去把图片抠出来再放回去，你可以使用Codex辅助抠图"）：抠图_林中回眸/ 里——原图缩一半 → 系统主体分离粗抠 →
#     放灰底让 Codex 只清边 → 只取它的透明度套回（和系统蒙版重合度 0.940）。颜色全用原画的。
#   抬头：线下主插画完整版 + 用户给的人物抠图对齐出来的蒙版（B 站封面那次用 SIFT 对的）。
#   背景加景深：上面虚；下面照用户易拉宝样式 1"渐变模糊"再压暗成橄榄绿；画面以外的部分用边上的颜色拉出去、糊开。NAHIDA 夹在背景和人物之间。
LIN_FULL = os.path.join(SH, '海报素材_插画（用户给的，勿外传）', '林中回眸_原图（用户给的 49E082AB….jpg）.jpg')
SCENES = {
    '林中回眸': dict(src=os.path.join(ME, '抠图_林中回眸', '林中回眸_原图.jpg'), full=LIN_FULL, mask=os.path.join(ME, '抠图_林中回眸', '林中回眸_蒙版.png'), face=(2832, 2780)),   # 半尺寸图上量的两眼中点
    '抬头': dict(src=LIB + '02插画/线下活动大屏原图/线下活动.jpg', full=None, mask=os.path.join(SRC, '抬头_人物蒙版（对齐线下活动.jpg，7680x4320）.png'), face=(3065, 1313),
               bgonly=(LIB + '02插画/线下活动大屏原图/大屏22938948.png', (400, 520, 7150, 4320)),
               cutout=(LIB + '02插画/线下活动大屏原图/大屏229384984.png', (1.09925045, -535.28549, -345.52367), (3.1, 4.07, 1.02))),
    # 成品原画把她的头顶裁掉了（人物蒙版在最上面一排就有 1200 多像素宽），放到竖的旗上头顶会被切成一道横线。分层里的人物抠图（大屏229384984）比成品小一圈、头是完整的：
    #   人物层改用它，按 B 站封面那次 SIFT 对出来的变换（缩放 1.09925、平移 -535.3, -345.5）放回成品的坐标；它比成品里的人物平均亮 3–4 个色阶，套回时扣掉。
    # 原画是横的，竖着用上下不够。照用户教的做法补（第五轮）："保持现有的背景和角色关系不变……复制一份背景，把背景放大到比较合适的程度，将下半部分延伸出来的用原来的背景
    #   放大后的背景进行填充，然后对原背景的底部进行模糊处理，并叠加一个渐变蒙版，对后面那一层背景也使用高斯模糊处理"；"如果一层不够的话，可以重复这个步骤进行多层，
    #   但是要注意，重复之后，千万不能让图案在视觉上出现重复，你可以左右错位一下"。后层用分层里的纯背景（大屏22938948，不带人；四周有白边，只取 bgonly 那块）。
    #   上一版用两边的林间光斑铺上下，用户："那个林间光斑很诡异"。
}
POSSC = {          # (脸的 x, 脸的 y, 每个原图像素多少 cm, 旋转°)
    ('林中回眸', 25): (66.0, EYE25, 56.0 / 1213, 0.0),      # 回头往左看：脸放中线偏右；眼线、头宽和另外三张一样
    ('林中回眸', 320): (68.0, 195.0, 132.0 / 1213, 0.0),     # 第七轮用户画线：整体往下挪约 30 cm
    ('抬头', 320): (60.0, 236.0, .0975, 32.0),              # 第七轮用户画线：再多转，身体从右上斜到左下、头往另一边歪（"旋转的角度也还需要再多尝试一下，不要严格按照我的来"）。试了 26/32/38°：26° 脸正了显呆，38° 发饰出画多，取 32°；头顶约 85、脚约 560
}

EXT = dict(far=(2.5, .64, 5.0), near=(1.6, .22, 2.4), edge_blur=60.0, edge_fade=40.0)
#   补上下的参数：far / near = 后层（放大倍数、横向取背景的哪里（0–1）、高斯半径 cm）；两层取的横向位置和原画（脸在 0.4 附近）错开，图案不会撞上；
#   edge_blur 原画上下边往里多少 cm 开始越来越糊；edge_fade 最后多少 cm 用渐变蒙版透出后层

def scene(name, fmt, W, H, dof_top, blur_bot, pos=None):
    """返回 (背景 PNG 的路径, 人物的 svg)。背景只要糊的，按每厘米至多 12 像素算；人物按需要的精度裁一块 RGBA，用同一个变换摆"""
    sc = SCENES[name]; cx, cy, s, rot = pos or POSSC[(name, fmt)]; fx, fy = sc['face']; tag = '%s_%s_%d_%s' % (name, fmt, int(PXU * 10), '_'.join('%g' % v for v in (cx, cy, s, rot)))
    kb = os.path.join(TMP, 'scene_bg_%s.png' % tag); kf = os.path.join(TMP, 'scene_fg_%s.png' % tag)
    use_full = sc['full'] is not None and s * PXU > .55; q = 2.0 if use_full else 1.0; ext = sc.get('bgonly')
    if not (os.path.exists(kb) and os.path.exists(kf)):
        src = Image.open(sc['full'] if use_full else sc['src']).convert('RGB'); mk = Image.open(sc['mask']).convert('L')
        if mk.size != src.size: mk = mk.resize(src.size, Image.BICUBIC)
        # 人物：蒙版范围外扩一点裁下来，缩到用得着的精度
        ma = np.asarray(mk); ys, xs = np.where(ma > 5); pad = 20; x0, y0 = max(0, xs.min() - pad), max(0, ys.min() - pad); x1, y1 = min(src.width, xs.max() + pad), min(src.height, ys.max() + pad)
        k = min(1.0, s / q * PXU * 1.15); cw, ch = int((x1 - x0) * k), int((y1 - y0) * k)
        if sc.get('cutout'):          # 人物用分层里完整的抠图（见 SCENES 的说明）；记下它在成品坐标里的外框，摆的时候换算
            cp_, (ka, ta, tb_), off = sc['cutout']; cu = Image.open(cp_).convert('RGBA'); ca = np.asarray(cu); ys, xs = np.where(ca[..., 3] > 5)
            u0, v0, u1, v1 = max(0, xs.min() - 20), max(0, ys.min() - 20), min(cu.width, xs.max() + 20), min(cu.height, ys.max() + 20)
            arr = ca[v0:v1, u0:u1].astype(np.float32); arr[..., :3] = np.clip(arr[..., :3] - np.float32(off), 0, 255)
            # 抠图外面那圈很淡的白色光晕在第 309 行被齐齐截断了（大概是在 Affinity 里被成品画框裁掉的），放到竖旗上就是一道横线（121 cm）。
            # 只动光晕（离实心人物 8 像素以外的半透明像素）：从 309 行往下 160 行渐渐出来；头发的边不动
            solid = cv2.dilate((arr[..., 3] > 200).astype(np.uint8), np.ones((17, 17), np.uint8)).astype(bool)
            ramp = np.clip((np.arange(v0, v1, dtype=np.float32) - 309) / 160, 0, 1)[:, None]
            arr[..., 3] = np.where(solid, arr[..., 3], arr[..., 3] * ramp)
            kc = min(1.0, s * ka * PXU * 1.15); Image.fromarray(arr.astype(np.uint8), 'RGBA').resize((int((u1 - u0) * kc), int((v1 - v0) * kc)), Image.LANCZOS).save(kf)
            json.dump([u0 * ka + ta, v0 * ka + tb_, u1 * ka + ta, v1 * ka + tb_], open(kf + '.json', 'w'))
        else:
            fa = np.asarray(mk.crop((x0, y0, x1, y1))).astype(np.float32)
            fg = Image.merge('RGBA', (*src.crop((x0, y0, x1, y1)).split(), Image.fromarray(fa.astype(np.uint8)))).resize((cw, ch), Image.LANCZOS); fg.save(kf)
            json.dump([int(x0), int(y0), int(x1), int(y1)], open(kf + '.json', 'w'))
        # 背景：先缩小再按同一个变换铺到低精度画布上
        BP = min(PXU, 12.0); bw_, bh_ = int(round(W * BP)), int(round(H * BP)); k0 = min(1.0, s / q * BP * 1.6)
        a = np.asarray(src.resize((int(src.width * k0), int(src.height * k0)), Image.LANCZOS)).astype(np.float32); m = np.asarray(mk.resize((a.shape[1], a.shape[0]), Image.BILINEAR)).astype(np.float32) / 255
        if ext:          # 背景里不能留成品原画的人物：人物另用抠图，抠图和成品的轮廓不完全一样（成品头顶被画框切掉、头发多一截），留着就会从发饰缝里透出一道白边。
            # 在原画坐标里抹（人物比旗还宽，旗上那几行左右没有背景可借；原画里人物两边还有大片背景）：缩到 1/8，由粗到细用四周的背景填，再放大回来
            md = cv2.dilate((m > .03).astype(np.uint8), np.ones((int(.012 * a.shape[1]) | 1,) * 2, np.uint8)).astype(np.float32); md = np.clip(cv2.GaussianBlur(md, (0, 0), .004 * a.shape[1]), 0, 1)
            sm = (max(2, a.shape[1] // 8), max(2, a.shape[0] // 8)); a_s = cv2.resize(a, sm, interpolation=cv2.INTER_AREA); w_s = 1 - cv2.resize(md, sm, interpolation=cv2.INTER_AREA)
            fill = np.zeros_like(a_s); got = np.zeros(a_s.shape[:2], np.float32)
            for sg in (sm[0] * f_ for f_ in (.2, .1, .05, .025, .012)):          # 先用最大的把整片铺满，再用小的往细里改
                den = cv2.GaussianBlur(w_s, (0, 0), sg); est = cv2.GaussianBlur(a_s * w_s[..., None], (0, 0), sg) / np.maximum(den, 1e-4)[..., None]
                ok_ = np.clip(den / .15, 0, 1)[..., None] if got.any() else np.ones_like(den)[..., None]; fill = fill * (1 - ok_) + est * ok_; got = np.maximum(got, ok_[..., 0])
            fill = cv2.resize(fill, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
            a = a * (1 - md[..., None]) + fill * md[..., None]
        t = math.radians(rot); sk = s / q / k0 * BP; R = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]) * sk
        T = np.array([cx * BP, cy * BP]) - R @ (np.array([fx * q, fy * q]) * k0); A = np.hstack([R, T[:, None]]).astype(np.float32)
        valid = cv2.warpAffine(np.ones(m.shape, np.float32), A, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        mm = cv2.warpAffine(m, A, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        yy = np.arange(bh_) / BP
        if ext:
            rgb = cv2.warpAffine(a, A, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            # 后层：纯背景放大、高斯模糊，竖着铺满整幅；近层放大得少一点、糊得轻一点，只铺在原画上下边附近，过渡得更顺
            bgo = Image.open(ext[0]).convert('RGB').crop(ext[1]); kb0 = min(1.0, BP * H * 1.1 / bgo.height); b_ = np.asarray(bgo.resize((max(2, int(bgo.width * kb0)), max(2, int(bgo.height * kb0))), Image.LANCZOS)).astype(np.float32)
            def layer(F, fxr, sig, cy_):
                sb = s / q * F * BP * (bgo.width / b_.shape[1])          # 画布像素 / b_ 像素（纯背景和原画是同一个分辨率）
                Ab = np.float32([[sb, 0, bw_ / 2 - fxr * b_.shape[1] * sb], [0, sb, cy_ * BP - b_.shape[0] / 2 * sb]])
                return cv2.GaussianBlur(cv2.warpAffine(b_, Ab, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), (0, 0), sig * BP)
            vy = np.where(valid[:, bw_ // 2] > .5)[0]; at, ab = vy.min() / BP, vy.max() / BP          # 原画在画布中线上的上下沿（cm），近层以它为中心
            vb = (valid > .5).astype(np.uint8)          # 转过角度以后原画的边是斜的：离边多远按距离变换算，不按水平线算
            din_ = cv2.distanceTransform(np.pad(vb, 1, constant_values=1), cv2.DIST_L2, 5)[1:-1, 1:-1] / BP
            dout_ = cv2.distanceTransform(np.pad(1 - vb, 1, constant_values=1), cv2.DIST_L2, 5)[1:-1, 1:-1] / BP
            Ff, xf, sgf = EXT['far']; Ff = max(Ff, H * 1.05 / (bgo.height * s / q)); far = layer(Ff, xf, sgf, H / 2)
            Fn, xn, sgn = EXT['near']; near = layer(Fn, xn, sgn, (at + ab) / 2)
            dout = dout_[..., None]; an = np.clip(1 - (dout - 50) / 90, 0, 1)
            back = near * an + far * (1 - an)
            din = np.where(vb > 0, din_, -dout_)                                              # 离原画边多远（在原画里为正）
            wv = np.clip(1 - din / EXT['edge_blur'], 0, 1)
            wv = np.maximum(wv, np.clip(1 - yy / dof_top, 0, 1)[:, None])          # 上面再叠景深
            alpha = np.clip(din / EXT['edge_fade'], 0, 1); alpha = (alpha * alpha * (3 - 2 * alpha))[..., None]
        else:
            # 原画以外的部分：不能镜像（抬头那张头贴着上边，镜像会把头翻上去成一个虚影），先把人物去掉、用四周背景的颜色糊出一张干净的底，再从边上拉出去
            w0 = 1 - m; sg = .04 * max(a.shape[:2]); clean = cv2.GaussianBlur(a * w0[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(w0, (0, 0), sg), 1e-3)[..., None]
            vf = np.clip(cv2.GaussianBlur(cv2.erode(valid, np.ones((int(4 * BP) | 1,) * 2, np.uint8)), (0, 0), 3 * BP), 0, 1)[..., None]          # 接缝往里羽化 3 cm，不留一道直边
            rgb = cv2.warpAffine(a, A, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * vf \
                + cv2.warpAffine(clean, A, (bw_, bh_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1 - vf)
            wv = np.maximum(np.clip(1 - yy / dof_top, 0, 1), np.clip((yy - blur_bot) / (H - blur_bot), 0, 1))[:, None] * np.ones((1, bw_))
            wv = np.maximum(wv, cv2.GaussianBlur(1 - valid, (0, 0), 3 * BP))          # 画面以外拉出去的部分糊到最虚
        if ext: mm = np.zeros_like(mm)          # 人物已经在原画里抹掉了（见上），背景整张都当背景糊
        wt = ((1 - mm) * (valid if ext else 1))[..., None]; lv = (0, .25, .5, .75, 1.0); smax = 1.6 * BP; st = [rgb]
        for l in lv[1:]:
            num = cv2.GaussianBlur(rgb * wt, (0, 0), smax * l); den = cv2.GaussianBlur(wt, (0, 0), smax * l)
            den = den[..., None] if den.ndim == 2 else den; st.append(np.where(den > 1e-3, num / np.maximum(den, 1e-3), rgb))
        bg = np.empty_like(rgb); idx = np.clip(wv * (len(lv) - 1), 0, len(lv) - 1 - 1e-6); i0 = idx.astype(int); fr = (idx - i0)[..., None]
        for i in range(len(lv) - 1):
            sel = i0 == i
            if sel.any(): bg[sel] = st[i][sel] * (1 - fr[sel]) + st[i + 1][sel] * fr[sel]
        if ext:
            bg = bg * alpha + back * (1 - alpha)
            if blur_bot < H:          # 最下面一段（标题后面）再整体往下渐虚，和别的几幅一样
                wb = np.clip((yy - blur_bot) / (H - blur_bot), 0, 1)[:, None, None]; bg = bg * (1 - wb) + cv2.GaussianBlur(bg, (0, 0), 2.5 * BP) * wb
        Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).save(kb)
    x0, y0, x1, y1 = json.load(open(kf + '.json')); sp = s / q
    fg_svg = '<g transform="translate(%s,%s) rotate(%s)"><image href="file://%s" x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none"/></g>' % (
        f(cx), f(cy), f(rot), kf, f((x0 - fx * q) * sp), f((y0 - fy * q) * sp), f((x1 - x0) * sp), f((y1 - y0) * sp))
    return kb, fg_svg

def grad_rect(uid, W, y0, y1, colour, op0, op1, H):
    return ('<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="0" y1="%s" x2="0" y2="%s"><stop offset="0" stop-color="%s" stop-opacity="%s"/><stop offset="1" stop-color="%s" stop-opacity="%s"/></linearGradient>'
            '<rect x="-2" y="-2" width="%s" height="%s" fill="url(#%s)"/>' % (uid, f(y0), f(y1), colour, f(op0), colour, f(op1), f(W + 4), f(H + 4), uid))

DARK = dict(text='#f4f9de', deco='#d7ea9c', tones=('#f6fbe2', '#ddeeaa', '#acd35a'), olive='#1d3209')
def title_h_dark(cx, top, iw, uid):
    """深色画面上的标题字：照用户易拉宝样式 1——奶白往下渐到浅绿，没有深色描边和浓影子（第四轮用户："文字阴影太浓了"）"""
    left = cx - iw / 2; tt, box = M.title_fx(left, top, iw, uid, tones=DARK['tones'], edge='#eef6d4', ew=.12, glow='#0e1f04', sheen=.22)
    return M.title_deco(left, top, iw, DARK['deco']) + tt.replace('opacity=".72"', 'opacity=".22"', 1), box

def L25(H=300.0):
    """林中回眸（双挂布 / 易拉宝）：照用户易拉宝样式 1（深色林间那款）"""
    W = 120.0; kb, fg = scene('林中回眸', 25, W, H, dof_top=150.0, blur_bot=205.0)
    o = ['<image href="file://%s" x="0" y="0" width="%s" height="%s" preserveAspectRatio="none"/>' % (kb, f(W), f(H))]
    o.append(grad_rect('lntop', W, 0, 120, '#14290a', .38, 0, H) + grad_rect('lnbot', W, 200, 300, DARK['olive'], 0, .62, H))
    nx, ny, nw = Y25['nah']; o.append(nahida(nx, ny, nw, 'lnnh', top='#eef5da', bot='#cfe3a0', op=.55)[0])
    o.append(soften(fg, 226, 272, .9, 'lnsf'))
    o.append(fade(W, 232, 276, DARK['olive'], .55, 'lnfd', H))
    o.append(phrase(Y25['phrase'], Y25['phrase_h'], DARK['text'], DARK['deco'])[0])
    tt, tb = title_h_dark(60, Y25['title'], Y25['iw'], 'lnth'); o.append(tt)
    d_, db = dated(Y25['date'], Y25['date_h'], DARK['text']); o.append(d_)
    p_, pb = credit_pill(db[3] + 3.4, 2.7, ARTIST['林中回眸'], DARK['text'], '#132506', DARK['deco'], fill_op=.35); o.append(p_)
    c_, cb = small_lines(pb[3] + 3.0, 2.1, DARK['text'], (EVENT, HOST)); o.append(c_)
    return ''.join(o), W, H

def user_ylb(style, H=300.0):
    """用户自己的易拉宝（导出图 80×213.3，下面 13.3 cm 进底座）：取上面 H/120×80 cm"""
    im = Image.open(LIB + '05印制品/易拉宝/易拉宝样式%d（80x200-印刷）.png' % style).convert('RGB'); return im.crop((0, 0, im.width, int(round(im.width * H / 120))))

# ---- 大吊旗（3:20），六幅：竖琴、花丛、站姿、行李箱、抬头、林中回眸（第四轮用户：大吊旗也做成和双挂布一样的六种）------------------------
#   NAHIDA 竖排在人物后面（第一版的写法），拉长到 14–542，从头顶上和腿两边露出来；人物照用户示意放大，腿压在标题后面（渐变模糊 + 柔和渐变）。
#   标题「纳西妲」竖排大字在左、「生日快乐」竖排在右；下面只留日期和署名（活动名、主办那两行在 8 m 的旗上看不清，去掉）
Y320 = dict(nahv=(60.0, 278.0, 528.0, 98.0), t1=(50.0, 562.0, 52.0), t2=(99.0, 575.0, 25.0), date_h=6.2, pill_h=4.6)

def titles320(o, u, text, deco, dark=False):
    kw = dict(tones=DARK['tones'], edge='#eef6d4', glow='#0e1f04', ew=.15, glow_op=.2) if dark else {}
    cx1, top1, ch1 = Y320['t1']; t1, b1, _ = title_v(cx1, top1, ch1, 1, u + 'tv1', pitch=1.05, **kw); o.append(t1)
    cx2, top2, ch2 = Y320['t2']; t2, b2, _ = title_v(cx2, top2, ch2, 2, u + 'tv2', pitch=1.1, **kw); o.append(t2)
    o.append(M.ring_flower(cx2, b2[1] - 8.5, 8.5, deco) + M.star4(cx2, b2[3] + 8, 2.2, fill=deco))
    d_, db = dated(max(b1[3], b2[3]) + 16, Y320['date_h'], text); o.append(d_)
    return db

def B320(name):
    W, H = 120.0, 800.0; pal = PAL[name]; u = 'd%s' % {'竖琴': 'sq', '花丛': 'hc', '站姿': 'zz', '行李箱': 'xl', '镜框': 'jk'}[name]
    o = [backdrop(W, H, pal, u + 'bd', blobs=((60, 250, 70, 210, pal['dot'], .55, 1.6), (56, 640, 66, 120, pal['dot'], .45, 1.5)),
                  glows=((60, 230, 90, pal['glow'], .6), (55, 640, 80, pal['glow'], .8), (90, 30, 90, '#fffdf0', .7)),
                  rays=(-10, -20, ((62, 7, 700, .3), (70, 4, 640, .2), (55, 3, 560, .16)), '#fffbe6', 2.4), specks=specks(5, W, H, 60))]
    back, front = DECO320[name]; o.append(decos(back, 'b320'))
    if name in LAYERED: o.append(soften(figure(name, POS320[name], '320')[0], 520, 640, 1.6, u + 'sa'))
    cx, cy, ln, th = Y320['nahv']; o.append(nahida_v(cx, cy, ln, th, pal['nah'][0], pal['nah'][1]))
    fg, foot = figure(name, POS320[name], '320', LAYERED.get(name)); o.append(soften(fg, 520, 640, 1.6, u + 'sf'))
    o.append(decos(front, 'f320'))
    o.append(fade(W, 528, 640, pal['base'], .86, u + 'fd', H))          # 腿压在标题后面，用柔和的渐变挡住（用户："腿可以被文字和柔和渐变挡住"）
    db = titles320(o, u, pal['text'], pal['deco'])
    p_, pb = credit_pill(db[3] + 6, Y320['pill_h'], ARTIST[name], pal['text'], '#ffffff', pal['deco']); o.append(p_)
    return ''.join(o), W, H

def S320(name, pos=None):
    """抬头、林中回眸的大吊旗：原背景（景深 + 下方渐变模糊压暗），深色画面，字照易拉宝样式 1"""
    W, H = 120.0, 800.0; u = {'抬头': 'stt', '林中回眸': 'slz'}[name]; kb, fg = scene(name, 320, W, H, dof_top=330.0, blur_bot=520.0, pos=pos)
    o = ['<image href="file://%s" x="0" y="0" width="%s" height="%s" preserveAspectRatio="none"/>' % (kb, f(W), f(H))]
    o.append(grad_rect(u + 'top', W, 0, 260, '#14290a', .35, 0, H) + grad_rect(u + 'bot', W, 500, 800, DARK['olive'], 0, .66, H))
    cx, cy, ln, th = Y320['nahv']; o.append(nahida_v(cx, cy, ln, th, '#e8f2cc', .4))
    o.append(soften(fg, 520, 640, 1.6, u + 'sf'))
    o.append(fade(W, 528, 640, DARK['olive'], .55, u + 'fd', H))
    db = titles320(o, u, DARK['text'], DARK['deco'], dark=True)
    p_, pb = credit_pill(db[3] + 6, Y320['pill_h'], ARTIST[name], DARK['text'], '#132506', DARK['deco'], fill_op=.35); o.append(p_)
    return ''.join(o), W, H

# ---- 出图 ----------------------------------------------------------------------------------
BIG = ('竖琴', '花丛', '站姿', '行李箱', '抬头', '林中回眸', '镜框')
NEW25 = ('竖琴', '花丛', '站姿', '镜框')

def render(body, W, H, tag, tile_px=6000):
    """按 PXU 渲染；太高的分成几段（每段不超过 tile_px 像素）分别渲染再拼起来"""
    pw = int(round(W * PXU)); ph = int(round(H * PXU)); out = Image.new('RGB', (pw, ph)); y = 0
    while y < ph:
        th = min(tile_px, ph - y); svg, a, b = K.svg_doc(body, 0, y / PXU, W, th / PXU, PXU * 25.4); p = os.path.join(TMP, 'r_%s_%d.png' % (tag, y))
        K.render_svg(svg, p, a, b, TMP); out.paste(Image.open(p).convert('RGB').resize((pw, th)) if (a, b) != (pw, th) else Image.open(p).convert('RGB'), (0, y)); os.unlink(p); y += th
    return out

def jobs():
    j = [('大吊旗_%s' % n, (lambda n=n: S320(n) if n in SCENES else B320(n)), 'big') for n in BIG]
    j += [('双挂布_%s' % n, (lambda n=n: B25(n)), 'mid') for n in NEW25] + [('双挂布_林中回眸', L25, 'mid')]
    return j

def overview(res, path):
    """上排 6 幅大吊旗，下排 6 款双挂布（后两张是用户的易拉宝），同一比例尺"""
    big = [res[n] for n in res if n.startswith('大吊旗')]; small = [res[n] for n in res if n.startswith('双挂布')] + [user_ylb(1), user_ylb(2)]
    hb = 1800; hs = int(hb * 300 / 800.0); gap = 36; wb = int(hb * 120 / 800.0); ws = int(hs * 120 / 300.0)
    Wt = max(len(big) * (wb + gap) + gap, len(small) * (ws + gap) + gap); sheet = Image.new('RGB', (Wt, hb + hs + 3 * gap), (238, 238, 232)); x = gap
    for im in big: sheet.paste(im.resize((wb, hb), Image.LANCZOS), (x, gap)); x += wb + gap
    x = gap
    for im in small: sheet.paste(im.resize((ws, hs), Image.LANCZOS), (x, hb + 2 * gap)); x += ws + gap
    sheet.save(path, quality=90)

FINAL = {'big': (120, 800, (72, 50, 30)), 'mid': (120, 300, (100, 72, 50)), 'ylb': (80, 213.333, (150, 112.5))}          # 用户："8米100dpi也太可怕了，应该不用这么清晰的吧"——8 m 挂在高处远看，30–50 dpi 是常规，72 已经宽裕

def final(only=()):
    """先按最高的分辨率渲染一次，再缩出低的几档；RGB 和 CMYK 各一份。易拉宝 = 2:5 的版式画到 120×320（下面 20 是底座），按 80 cm 宽出"""
    global PXU
    out = os.path.join(OUT, '印刷文件')
    def save_all(im, kind, folder, name, wcm, hcm):
        for dpi in FINAL[kind][2]:
            pw = int(round(wcm / 2.54 * dpi)); ph = int(round(hcm / 2.54 * dpi)); im2 = im if im.size == (pw, ph) else im.resize((pw, ph), Image.LANCZOS)
            for mode in ('RGB', 'CMYK'):
                PK.save(im2, os.path.join(out, folder, mode, '%s（%sx%scm，%sdpi，%s）.jpg' % (name, f(wcm), f(round(hcm, 1)), f(dpi), mode)), dpi, mode == 'CMYK')
    for name, fn, kind in jobs():
        if only and not any(w in name for w in only): continue
        wcm, hcm, dpis = FINAL[kind]; PXU = dpis[0] / 2.54; body, W, H = fn(); im = render(body, W, H, name)
        save_all(im, kind, '大吊旗（120x800cm）' if kind == 'big' else '双挂布（120x300cm）', name, wcm, hcm); del im
        if kind == 'mid':          # 同一张版式做易拉宝：底下接 20 单位（= 80 宽时的 13.3 cm）的底座
            PXU = FINAL['ylb'][2][0] / 2.54 * 80 / 120; nm = name.replace('双挂布', '易拉宝'); body, W, H = (L25(320.0) if '林中' in name else B25(name.split('_')[1], 320.0)); im = render(body, W, H, nm)
            save_all(im, 'ylb', '易拉宝（80x200cm，含底座共213.3cm）', nm, 80, 213.333); del im
    for st, nm in (((1, '抬头'), (2, '行李箱')) if not only or '用户易拉宝' in only else ()):          # 用户自己的易拉宝直接当双挂布：只有 3544 宽（在 1.2 m 上约 75 dpi），出 72 和 100 两档
        im = user_ylb(st)
        for dpi in (100, 72):
            pw = int(round(120 / 2.54 * dpi)); im2 = im.resize((pw, int(round(pw * 2.5))), Image.LANCZOS)
            for mode in ('RGB', 'CMYK'): PK.save(im2, os.path.join(out, '双挂布（120x300cm）', mode, '双挂布_%s（用户易拉宝样式%d）（120x300cm，%ddpi，%s）.jpg' % (nm, st, dpi, mode)), dpi, mode == 'CMYK')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'final': final(tuple(sys.argv[2:])); sys.exit()
    only = tuple(sys.argv[1:]); res = {}; d = os.path.join(OUT, '第五版预览'); os.makedirs(d, exist_ok=True); old = os.path.join(OUT, '第四版预览')
    for name, fn, kind in jobs():
        if only and not any(w in name for w in only):          # 这次没出的，总览里用上一版的预览（第五版只加了镜框，别的没动）
            p_ = next((os.path.join(x_, '%s（预览）.jpg' % name) for x_ in (d, old) if os.path.exists(os.path.join(x_, '%s（预览）.jpg' % name))), None)
            if p_: res[name] = Image.open(p_).convert('RGB')
            continue
        body, W, H = fn(); res[name] = render(body, W, H, name); res[name].save(os.path.join(d, '%s（预览）.jpg' % name), quality=90); print('ok', name, res[name].size)
    overview(res, os.path.join(d, '总览（上：大吊旗 1.2x8m %d 幅；下：双挂布 1.2x3m，最后两张是你的易拉宝）.jpg' % sum(n.startswith('大吊旗') for n in res)))
