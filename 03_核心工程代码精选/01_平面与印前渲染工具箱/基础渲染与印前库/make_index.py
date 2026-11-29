"""One sheet with the current version of every piece made in this conversation and its forks (lines A-D).
Only reads the overview pictures that already exist; nothing is re-rendered.

    python3 工具/make_index.py        ->  物料总览_<date>.png in the workspace root
"""
import os, sys, html, tempfile, datetime
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = '现场与线上物料/'
TW, TH = 880, 660                      # thumbnail box
GAP, PAD = 44, 130

# status kinds: ok = usable / fixed, wait = waiting for the user, todo = unfinished, hold = shelved or out of date,
# redo = the user has made his own finished version (copies in 用户成品参考_*/), ours is superseded
# (title, status text, kind, picture, crop box in 0..1 or None, note)
ROWS = [
    [('一 · 小印刷件', '主会话 / 线 A · 集章卡是线 B', [
        ('杯套 · 第二稿', '等你看', 'wait', '杯套/输出/杯套_PREVIEW.png', None, '行李牌一圈；去掉小字、核对过安全区、妲猫猫换掉表情包'),
        ('工作证 · 三套正反面', '你已重做', 'redo', '工作证/输出/工作证_总览_正反面.png', None, '主办方说 1 圆顶或 2 登机牌；还要去深绿、换妲猫猫'),
        ('集章卡 · 签证页 v1', '你已重做', 'redo', '集章卡/输出/集章卡_签证页_总览.png', None, '三个章位是所闻遍计的取景框；背面已去深绿'),
        ('信封信纸 · 四套细化稿', '暂停', 'hold', '信封信纸/输出/四套对比.png', None, '叶子送信 / 猫的足迹 / 菱格与印 / 藤蔓信札；要按国标改规格'),
        ('信封信纸 · 第一稿 A 版', '主办方选中', 'hold', '信封信纸/归档_第一稿/输出/A叶间来信_信封信纸_PREVIEW.png', None, '你说过也许和套组 1 结合；现在在归档里'),
        ('信纸内页 · 方格六款', '等你挑', 'wait', '信封信纸/内页_方格款/预览_六款对比.png', None, '只有方格部分的 SVG，线穿过你点阵款的每一颗点'),
    ])],
    [('二 · 字与元素', '主会话 / 线 A', [
        ('标题字 · 第二版', '已交', 'ok', '标题字_纳西妲生日快乐/核对_参考与矢量.png', (0, .343, 1, .663), '「纳西妲生日快乐」按节点临摹的 SVG；字距和笔重已调'),
        ('取景框与中心印记', '可用', 'ok', V + '元素参考/画稿/核对_取景框与印记.png', None, '按你的干净截图和草图重画；集章卡、签名墙在用'),
        ('气泡 · 猫耳气泡 · 带航迹的叶子', '可用', 'ok', V + '元素参考/画稿/核对_第一批元素.png', None, '第一批里最先画的三个'),
        ('圆顶徽记', '可用 · 等你看', 'wait', V + '元素参考/画稿/核对_圆顶徽记.png', None, '菱格圆顶加枝叶，中间是你的三层四叶印'),
        ('分隔线', '可用 · 等你看', 'wait', V + '元素参考/画稿/核对_分隔线.png', None, '四芒星居中，两端叶子和圆点可关'),
        ('边框转角与小星', '画完未交', 'todo', V + '元素参考/画稿/核对_边框转角与小星.png', None, '核对过两轮，你叫停时还没发给你'),
    ])],
    [('三 · 插画件', '线 C', [
        ('手幅 · 横版四款', '你已重做', 'redo', V + '手幅/输出/手幅_总览.png', None, '林间 / 行李箱 / 登机牌 / 大字，正反面'),
        ('手幅 · 竖版四款', '等你看', 'wait', V + '手幅/输出/手幅竖版_总览.png', None, '同样四款改成竖排'),
        ('易拉宝 · 第三版六张', '你已重做', 'redo', V + '易拉宝/输出/易拉宝_总览.png', None, '插画占七成以上，六张构图各不相同'),
        ('明信片 · 第三版', '等你看', 'wait', V + '明信片/输出/明信片_总览.png', None, '1–4 全屏插画；5 表情包、6 妲猫猫单独重做过'),
        ('拍立得小卡 · 第一轮四个方向', '等参考稿', 'todo', V + '拍立得小卡/输出/拍立得小卡_总览.png', None, '你说完成度不高，等你给别人做的粗稿'),
    ]), ('系统', '线 A', [
        ('视觉系统规范', '过期', 'hold', V + '视觉系统规范/输出/视觉系统规范.png', None, '第一轮的四套系统；太阳已不用、取景框已重画，还没更新'),
    ])],
    [('四 · 现场件', '线 B', [
        ('合影板 · 帖子款和证件照款', '搁置', 'hold', V + '合影板/输出/合影板_总览.png', None, '两款各用一张主插画，开窗都放大了'),
        ('签名墙 · 第三版', '搁置', 'hold', V + '签名墙/输出/签名墙_总览.png', None, '她抬头看，名字签进取景框里'),
        ('花墙 · 第一轮方向稿', '搁置 · 不可用', 'hold', V + '花墙/输出/花墙_方向稿.png', None, '你说全部不能用，没有再做'),
    ]), ('五 · 屏幕件', '线 D', [
        ('倒计时 · 第二版四个方向', '等你看', 'wait', V + '倒计时/输出/倒计时_总览.png', None, '数字各有固定的载体：翻牌、技能按钮、粉色大物件、文字行'),
        ('节目单长图 · 航班屏第二版', '等你看', 'wait', V + '长图/输出/长图_航班屏_完整.png', (0, 0, 1, .209), '只截了头部一屏；内容全是占位'),
    ]), ('不是成品', '只列出', None)],
]
EXTRA = ['印章：只有三张 AI 线稿草稿（仅参考），没有成品',
         'AI 元素表七张、信封套组 4 的灵感图两张（仅参考）',
         '信封国标调查：要点和分区图（线 B）',
         '给你导出的素材：剪影浅色版分层 PNG、技能图标和选中框 SVG',
         '门票、桌面立牌：更早的其他会话做的，没有收进这张图（门票你已重做）']

def thumb(src, crop, out):
    im = Image.open(os.path.join(ROOT, src)).convert('RGB')
    if crop: w, h = im.size; im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
    k = min(TW / im.width, TH / im.height); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    im.save(out, quality=93); return im.size

def build():
    tmp = tempfile.mkdtemp(prefix='index_'); e = html.escape; n = 0; rows_html = ''
    for row in ROWS:
        groups = ''
        for name, owner, cards in row:
            if cards is None:
                body = '<div class="card text"><ul>%s</ul></div>' % ''.join('<li>%s</li>' % e(t) for t in EXTRA); k = 1
            else:
                body = ''; k = len(cards)
                for title, status, kind, src, crop, note in cards:
                    n += 1; p = os.path.join(tmp, 't%02d.jpg' % n); thumb(src, crop, p)
                    folder = os.path.dirname(src).replace('/输出', '').replace('/画稿', '')
                    body += ('<div class="card"><div class="pic"><img src="file://%s"></div><div class="row"><b>%s</b><span class="chip %s">%s</span></div>'
                             '<p>%s</p><code>%s/</code></div>') % (p, e(title), kind, e(status), e(note), e(folder))
            groups += '<section style="width:%dpx"><h2>%s<i></i><em>%s</em></h2><div class="cards">%s</div></section>' % (k * TW + (k - 1) * GAP, e(name), e(owner), body)
        rows_html += '<div class="band">%s</div>' % groups
    W = PAD * 2 + 6 * TW + 5 * GAP; H = 4530
    page = '''<!doctype html><meta charset="utf-8"><style>
:root{--g:#84b403;--c:#f7fce8;--d:#4a6402;--y:#f6dc7a}
*{box-sizing:border-box}html,body{margin:0}
body{width:%(W)dpx;height:%(H)dpx;background:var(--c);font-family:%(font)s;font-variation-settings:'wght' 500,'BEVL' 100;color:var(--d);position:relative;overflow:hidden}
header{position:absolute;left:%(P)dpx;right:%(P)dpx;top:96px;height:230px}
h1{margin:0;font-size:132px;line-height:1;color:var(--g);font-variation-settings:'wght' 700,'BEVL' 100;letter-spacing:6px}
.sub{font-size:46px;margin-top:26px}
.legend{position:absolute;right:0;top:20px;display:flex;gap:34px;align-items:center;font-size:36px}
.legend span{display:flex;gap:14px;align-items:center}
main{position:absolute;left:%(P)dpx;top:372px}
.band{display:flex;gap:%(G)dpx;margin-bottom:54px}
h2{margin:0 0 26px;font-size:50px;line-height:1;color:var(--g);font-variation-settings:'wght' 700,'BEVL' 100;display:flex;align-items:center;gap:24px;white-space:nowrap}
h2 i{flex:1;height:3px;background:var(--g);opacity:.45}h2 em{font-style:normal;font-size:34px;color:var(--d);font-variation-settings:'wght' 500,'BEVL' 100}
.cards{display:flex;gap:%(G)dpx}
.card{width:%(TW)dpx}
.pic{width:%(TW)dpx;height:%(TH)dpx;background:#fff;border:2px solid rgba(132,180,3,.45);border-radius:20px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.pic img{display:block}
.row{display:flex;align-items:center;justify-content:space-between;gap:16px;margin-top:20px}
.row b{font-size:39px;line-height:1.15;color:var(--d);font-variation-settings:'wght' 700,'BEVL' 100;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chip{flex:none;font-size:29px;line-height:1;padding:11px 20px 12px;border-radius:99px;white-space:nowrap;border:2.5px solid var(--g)}
.chip.ok{background:var(--g);color:var(--c)}
.chip.wait{background:var(--y);border-color:var(--y);color:var(--d)}
.chip.todo{color:var(--g)}
.chip.hold{border-color:#a9b592;color:#7d8a66}
.chip.redo{background:var(--d);border-color:var(--d);color:var(--c)}
.card p{margin:12px 0 0;font-size:29px;line-height:1.4;height:82px;overflow:hidden}
code{display:block;margin-top:6px;font-family:Menlo,monospace;font-size:21px;color:#8b9b63;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card.text{height:%(TH)dpx;border:2px dashed rgba(132,180,3,.6);border-radius:20px;padding:34px 34px 0 30px}
.card.text ul{margin:0;padding-left:34px;font-size:31px;line-height:1.42}.card.text li{margin-bottom:22px}
footer{position:absolute;left:0;right:0;bottom:0;height:118px;background:var(--g);color:var(--c);font-size:35px;line-height:118px;padding:0 %(P)dpx;display:flex;justify-content:space-between}
</style>
<header><h1>物料总览</h1><div class="sub">「旅叶知微」2026 第四届纳西妲生日会 · 这条对话和它分出去的四条线做过的稿件，各取当前一版</div>
<div class="legend"><span><b class="chip ok">可用 / 已定</b></span><span><b class="chip wait">等你看</b></span><span><b class="chip redo">你已重做</b></span><span><b class="chip todo">没做完</b></span><span><b class="chip hold">搁置 / 过期</b></span></div></header>
<main>%(rows)s</main>
<footer><span>%(day)s 整理 · 没有移动任何文件，旧版本都在各自的「归档」文件夹里</span><span>尺寸多为假设，我拟的文案都是占位，印刷稿目前只有 RGB</span></footer>''' % dict(
        W=W, H=H, P=PAD, G=GAP, TW=TW, TH=TH, font=K.FONT, rows=rows_html, day=datetime.date.today().strftime('%Y.%m.%d'))
    out = os.path.join(ROOT, '物料总览_%s.png' % datetime.date.today().strftime('%Y%m%d'))
    K.shoot(page, out, W, H, tmp)
    Image.open(out).convert('RGB').save(out, optimize=True)
    print('ok', out, n, 'cards')

if __name__ == '__main__':
    build()
