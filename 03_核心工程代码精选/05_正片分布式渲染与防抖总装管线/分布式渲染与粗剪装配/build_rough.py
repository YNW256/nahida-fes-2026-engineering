#!/usr/bin/env python3
"""总装：按 06 节目顺序把包装段、节目本体、占位拼成整片，配 BGM，出时间码表。

用法（在 05_动效工程/ 下）：
  python3 scripts/assemble/build_rough.py            # 粗剪：1280×720 30fps
  python3 scripts/assemble/build_rough.py --only 3   # 只重做第 3 段的中间文件（再拼一次整片）
  python3 scripts/assemble/build_rough.py --v2       # 第二版片序（检查点 6 的新合成），加 --pkg-only 出包装层版
  python3 scripts/assemble/build_rough.py --v2 --hd  # 1080p60 全片（含开场前 10 分钟），由 render_full_1080.py 调用
  python3 scripts/assemble/build_rough.py --v2 --uhd # 4K60 全片，其余同 --hd（包装段在 out/v3x/full4k/pkg）
包装段先用 scripts/assemble/render_pkg.sh 渲好（out/v3x/assemble/pkg_0.5/）；v2 用 render_pkg_v2.sh（pkg_0.5_v2/）。
"""
import argparse, time, csv, hashlib, json, os, re, shutil, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))          # 05_动效工程
PROJ = os.path.dirname(ROOT)                                                       # 纳西妲生日会正片
SRC = f'{PROJ}/02_资料/原始素材'
PKG = f'{ROOT}/out/v3x/assemble/pkg_0.5'
WORK = f'{ROOT}/out/v3x/assemble/work'
OUT = f'{PROJ}/06_总装/粗剪_v1'
FONT = f'{ROOT}/public/fonts/FangYuan-VF.ttf'

W, H, FPS, SR = 1280, 720, 30, 48000
SPF = SR // FPS                     # 每帧 1600 个采样，音画按帧对齐
PAD = '0x4a6301'                    # 补边用三档绿的墨绿，不用纯黑
PROG_LUFS, BED_LUFS = -16, -19      # 节目 -16；包装垫底低 3 LU

V = f'{SRC}/单品视频'
M = f'{SRC}/主线粗剪'
B = f'{SRC}/BGM'

# 包装段的垫底音乐（同一种垫底连着放就是一条，接着上一次停下的地方往下放）
BEDS = {
    'open':   f'{B}/盛会启幕的前韵 Anticipation of the Grand Ceremony - 原创配乐作者（2026生日会原创）.wav',
    'travel': f'{B}/遐风碧絮 Breeze of Fabled Wisps - 原创配乐作者（2026生日会原创）.wav',
    'ticket': f'{B}/幼叶绽生的曲调.mp3',
    'letter': f'{B}/斯露莎的歌.mp3',
    'seats':  f'{B}/HOYO-MiX - 净善的遐歌 Surasthana Fantasia.mp3',
    'ending': f'{B}/净善变奏曲 Surasthana Fantasia Var1 - 主办统筹（2026生日会原创）.wav',
    'credits': f'{B}/生辰的圆舞曲A Waltz for the Birthday - 原创配乐作者（2026生日会原创）.wav',
}

def pkg(comp, label, bed):
    return dict(kind='pkg', comp=comp, label=label, bed=bed)

def prog(path, label, ss=0.0, dur=None, fade=0.0, keep=False):
    """fade = 结尾淡到黑 / 静音的秒数（片序里的「淡出」；10-26《森林之梦》结尾的黑底名单淡到全黑再接 58）
    keep = 声音按原样用、不拉到 -16 LUFS（开场前：开场前会话混好、用户验收过的 -24.8 LUFS，是故意轻的）"""
    return dict(kind='prog', path=path, label=label, ss=ss, dur=dur, fade=fade, keep=keep)

def hold(label, secs, line2):
    return dict(kind='hold', label=label, secs=secs, line2=line2)

# 主线入点：剪掉开头的黑底城市名，从站名卡最后接的那张主线首帧开始（和 screen/frames/main-*.jpg 比对出来的）
MAIN_IN = {'北京': 65 / 30, '重庆': 65 / 30, '上海': 76 / 30, '成都': 94 / 30, '黄山': 77 / 30}

def ticket(item, name, path, shou=True):
    out = [pkg(f'T1-{item}', f'{name}·报幕卡', 'ticket'), prog(path, f'{name}')]
    if shou:
        out.append(pkg(f'T2-{item}', f'{name}·收卡', 'ticket'))
    return out

def letter(n, city):
    return [pkg(f'T3-letters-{n}', f'来信{n}·{city}·来信卡', 'letter'),
            hold(f'来信{n}·{city}（占位）', 216, f'叶间来信·第 {n} 站　{city}（待交付，暂按 3:36 占位）')]

CHAPTERS = [
    ('开场', [
        # 01 开场、02 邀请函 10-25 用户删掉：倒计时结束直接放《夙愿》
        prog(f'{V}/《夙愿 Longing Wish》-主办统筹（开场曲·10-24新版）.mp4', '夙愿（10-24 版）'),
        pkg('A1-Depart', '启程·落在北京', 'travel'),
    ]),
    ('北京', [
        pkg('X16-Sta-04-Beijing', '北京站名卡', 'travel'),
        prog(f'{M}/1_北京_粗剪.mp4', '主线·北京', MAIN_IN['北京']),
        *ticket('item-shuangfen', '双份月亮', f'{V}/《双份月亮：送过纳西妲的生日蛋糕》-单品作者K.mp4', shou=False),   # 09 收卡用户删掉
        pkg('X16-Bz-06-Shilihua', '十里花入梦·报站屏', 'ticket'),
        prog(f'{V}/《十里花入梦》-单品作者G.mp4', '十里花入梦'),
        *letter(1, '北京'),
        pkg('T1-pend-doudou', '单品作者D·报幕卡', 'ticket'),
        hold('单品作者D（占位）', 210, 'MinecraftDa’s travel　单品作者D（待交付，暂按 3:30 占位）'),
        pkg('T2-pend-doudou', '单品作者D·收卡', 'ticket'),
        pkg('H1-Hop-09-Rail', '换站·高铁 北京→重庆', 'travel'),
    ]),
    ('重庆', [
        pkg('X16-Sta-10-Chongqing', '重庆站名卡', 'travel'),
        prog(f'{M}/2_重庆_粗剪.mp4', '主线·重庆', MAIN_IN['重庆']),
        *ticket('item-zuikeai', '还是纳西妲最可爱', f'{V}/《还是纳西妲最可爱》-单品作者G.mp4'),
        *letter(2, '重庆'),
        *ticket('item-xukong', '虚空终端', f'{V}/《虚空终端》-单品作者L.mp4'),
        pkg('H2-Hop-14-Boat', '换站·长江游船 重庆→上海', 'travel'),
    ]),
    ('上海', [
        pkg('X16-Sta-15-Shanghai', '上海站名卡', 'travel'),
        prog(f'{M}/3_上海_粗剪.mp4', '主线·上海', MAIN_IN['上海']),
        *ticket('item-mitang', '蜜糖的曲调', f'{V}/《蜜糖的曲调》-单品作者B.mp4'),
        *ticket('item-huayushu', '花与书', f'{V}/《花与书》-单品作者.mp4'),
        *letter(3, '上海'),
        *ticket('item-huashenyinyou', '花神音游祭', f'{V}/《花神音游祭》-单品作者I.mp4'),
        pkg('H3-Hop-20-Coach', '换站·绿皮 上海→成都', 'travel'),
    ]),
    ('成都', [
        pkg('X16-Sta-21-Chengdu', '成都站名卡', 'travel'),
        prog(f'{M}/4_成都（四川）_粗剪.mp4', '主线·成都', MAIN_IN['成都']),
        *ticket('item-yiqiannian', '一千年以后', f'{V}/《一千年以后》-单品作者H.mp4'),
        *letter(4, '成都'),
        *ticket('item-hongshi', '我不曾忘记', f'{V}/《我不曾忘记（改编版）》-红石音乐.mp4'),
        pkg('H4-Hop-25-Fly', '换站·飞机 成都→黄山', 'travel'),
    ]),
    ('黄山', [
        pkg('X16-Sta-26-Huangshan', '黄山站名卡', 'travel'),
        prog(f'{M}/5_安徽（黄山）_粗剪.mp4', '主线·黄山', MAIN_IN['黄山']),
        *letter(5, '黄山'),
        *ticket('item-renshimao', '人是猫', f'{V}/《人是猫》-单品作者.mp4'),
    ]),
    ('结尾', [
        pkg('T4-Seats', '大合唱·选座图', 'seats'),
        hold('大合唱《旅叶知微》（占位）', 240, '大合唱《旅叶知微》（待交付，暂按 4:00 占位）'),
        pkg('E0-Ending', '结尾引导·花车', 'ending'),
        pkg('Z5-Credits', '片尾名单', 'credits'),
        pkg('K6-End', '结束卡', 'credits'),
    ]),
]

# ---- 第二版片序（10-25 检查点 6）：报幕卡 V5 / 收卡 W5、新来信卡、新大合唱导入、结尾 E1、新片尾 ----
LX = f'{SRC}/预览_他组/叶间来信预览.mp4'
# 来信预览按站切（秒）：起点就是 anchor 来信卡最后一帧接的那一帧（public/v3x/anchor/laixin/cafe_n.jpg）
LX_CUT = {1: (11.3, 195.1), 2: (195.1, 374.7), 3: (374.7, 539.3), 4: (539.3, 722.0), 5: (722.0, 924.0)}
BED_START = {'seats': 27.1}   # 大合唱导入：《净善的遐歌》从 27.1 秒起，炸开那一帧踩原曲 30.4 秒（anchor 建议）
# 片尾曲（10-26 用户：「片尾曲再加一首就好」）：片尾名单变长到 4 分多，一首《生辰的圆舞曲》（3:12）不够，最后约 80 秒没声。
# 前面先放《盛会启幕的前韵》（片里别处没用到、同一位作曲；接在 60「花神诞祭就要开幕」后面也顺），在它自己的段落落点淡出、
# 交叉进圆舞曲安静的开头；圆舞曲整首放完，自然收尾仍落在结束卡最后一帧。前一首从哪起按片尾实际长度倒推（片尾改长短也自动对上），
# 落点挑 89 秒（高潮后落进安静段）、70 秒、120 秒（大停顿）这几个自然段落里能让开头少跳的那个
# 10-26 下午片尾加长到 299.1 秒（+ 结束卡 12 秒 = 311.1），120 秒也不够长（结尾会空 2.2 秒），补一个 131 秒（130.5 秒起落进安静段）
CREDITS_LEAD = (BEDS['open'], (89.0, 70.0, 120.0, 131.0))
CREDITS_XF = 3.0

def ticket5(item, name, path, shou=True):
    out = [pkg(f'V5-{item}', f'{name}·报幕卡', 'ticket'), prog(path, f'{name}')]
    if shou:
        out.append(pkg(f'W5-{item}', f'{name}·收卡', 'ticket'))
    return out

def letter5(n, city):
    a, b = LX_CUT[n]
    return [pkg(f'A3-Letters-{n}', f'来信{n}·{city}·来信卡', 'letter'),
            prog(LX, f'来信{n}·{city}（预览占位）', a, b - a)]

def start_comp():
    """04 启程：transit 的 A1-Switch 渲好了就用它，没有就先用旧的 A1-Depart"""
    return 'A1-Switch' if os.path.exists(f'{PKG}/A1-Switch.mp4') else 'A1-Depart'

def chapters_v2():
    return [
    ('开场', [
        prog(f'{V}/《夙愿 Longing Wish》-主办统筹（开场曲·10-24新版）.mp4', '夙愿（10-24 版）'),
        pkg(start_comp(), '启程', 'travel'),
    ]),
    ('北京', [
        pkg('X16-Sta-04-Beijing', '北京站名卡', 'travel'),
        prog(f'{M}/1_北京_粗剪.mp4', '主线·北京', MAIN_IN['北京']),
        *ticket5('item-shuangfen', '双份月亮', f'{V}/《双份月亮：送过纳西妲的生日蛋糕》-单品作者K.mp4', shou=False),
        pkg('X16-Bz-06-Shilihua', '十里花入梦·报站屏', 'ticket'),
        prog(f'{V}/《十里花入梦》-单品作者G.mp4', '十里花入梦'),
        *letter5(1, '北京'),
        pkg('V5-pend-doudou', '单品作者D·报幕卡', 'ticket'),
        hold('单品作者D（占位）', 210, 'MinecraftDa’s travel　单品作者D（待交付，暂按 3:30 占位）'),
        pkg('W5-pend-doudou', '单品作者D·收卡', 'ticket'),
        pkg('H1-Hop-09-Rail', '换站·高铁 北京→重庆', 'travel'),
    ]),
    ('重庆', [
        pkg('X16-Sta-10-Chongqing', '重庆站名卡', 'travel'),
        prog(f'{M}/2_重庆_粗剪.mp4', '主线·重庆', MAIN_IN['重庆']),
        *ticket5('item-zuikeai', '还是纳西妲最可爱', f'{V}/《还是纳西妲最可爱》-单品作者G.mp4'),
        *letter5(2, '重庆'),
        *ticket5('item-xukong', '虚空终端', f'{V}/《虚空终端》-单品作者L.mp4'),
        pkg('H2-Hop-14-Boat', '换站·长江游船 重庆→上海', 'travel'),
    ]),
    ('上海', [
        pkg('X16-Sta-15-Shanghai', '上海站名卡', 'travel'),
        prog(f'{M}/3_上海_粗剪.mp4', '主线·上海', MAIN_IN['上海']),
        *ticket5('item-mitang', '蜜糖的曲调', f'{V}/《蜜糖的曲调》-单品作者B.mp4'),
        *ticket5('item-huayushu', '花与书', f'{V}/《花与书》-单品作者.mp4'),
        *letter5(3, '上海'),
        *ticket5('item-huashenyinyou', '花神音游祭', f'{V}/《花神音游祭》-单品作者I.mp4'),
        pkg('H3-Hop-20-Coach', '换站·绿皮 上海→成都', 'travel'),
    ]),
    ('成都', [
        pkg('X16-Sta-21-Chengdu', '成都站名卡', 'travel'),
        prog(f'{M}/4_成都（四川）_粗剪.mp4', '主线·成都', MAIN_IN['成都']),
        *ticket5('item-yiqiannian', '一千年以后', f'{V}/《一千年以后》-单品作者H.mp4'),
        *letter5(4, '成都'),
        *ticket5('item-hongshi', '我不曾忘记', f'{V}/《我不曾忘记（改编版）》-红石音乐.mp4'),
        pkg('H4-Fly-25-Land', '换站·飞机 成都→黄山', 'travel'),
    ]),
    ('黄山', [
        pkg('X16-Sta-26-Huangshan', '黄山站名卡', 'travel'),
        prog(f'{M}/5_安徽（黄山）_粗剪.mp4', '主线·黄山', MAIN_IN['黄山']),
        *letter5(5, '黄山'),
        *ticket5('item-renshimao', '人是猫', f'{V}/《人是猫》-单品作者.mp4'),
    ]),
    ('结尾', [
        pkg('A4-Chorus', '大合唱·导入与选座', 'seats'),
        hold('大合唱《旅叶知微》（占位）', 240, '大合唱《旅叶知微》（待交付，暂按 4:00 占位）'),
        pkg('E1-Ending', '结尾引导·花车', 'ending'),
        pkg('C5-Credits', '片尾名单', 'credits'),
        pkg('C6-End', '结束卡', 'credits'),
    ]),
    ]

# 片序表（唯一来源）：主文件夹 旅叶知微_正片/01_片序.json；有它就按它拼，没有才用上面的 chapters_v2()
PLAN = '<正片主目录>/01_片序.json'

def chapters_from_plan():
    plan = json.load(open(PLAN, encoding='utf-8'))
    out = []
    if PRESHOW and not ARGS.no_preshow:   # --hd：开场前 10 分钟放最前面，当一段带自己声音的节目（通用版这类不要开场前的加 --no-preshow）
        out.append(('开场前', [prog(PRESHOW, '开场前 10 分钟', keep=True)]))
    swap = dict(x.split('=', 1) for x in ARGS.swap)   # --swap 60=E1-Ending-Upload：这一版把第 60 段换成另一个合成（片序本身不动）
    for s in plan['段']:
        if s['段号'] in SRC_OVERRIDE:
            seg = prog(*SRC_OVERRIDE[s['段号']])
        elif s['类型'] == '包装':
            comp = swap.get(s['段号'], s['合成'])
            if comp == 'A1-Switch' and os.path.exists(f'{PKG}/A1-Switch7.mp4'):
                comp = 'A1-Switch7'  # 02 验收的是 A1-Switch7（片序里写的是旧 id）
            elif comp == 'A1-Switch' and not os.path.exists(f'{PKG}/A1-Switch.mp4'):
                comp = 'A1-Depart'   # 新启程还没渲出来就先用旧的
            seg = pkg(comp, s['内容'], s['垫底'])
        elif s['类型'] == '节目':
            src = s['源']
            if ARGS.hd and s.get('源_高清') and os.path.exists(f'{PROJ}/{s["源_高清"]}'):   # 10-26：嘉宾口播低清 / 高清是两份文件
                src = s['源_高清']
                if ARGS.uhd:   # 4K：同一个合成的 4K 版在 full4k/pkg；还没渲出来就先放大 1080 那份（文件名进签名，4K 版到了会自动重做）
                    uhd = src.replace('/full1080/', '/full4k/')
                    if os.path.exists(f'{PROJ}/{uhd}'):
                        src = uhd
                    else:
                        print(f'  注意：{uhd} 还没有，「{s["内容"]}」先用 1080 那份放大', flush=True)
            seg = prog(f'{PROJ}/{src}', s['内容'], s.get('入点') or 0.0, s.get('时长'), s.get('淡出') or 0.0)
            seg['pre'] = s.get('声音提前') or 0.0   # 10-26：主线的声音比画面早进（见总装的音频部分）
            seg['under'] = s.get('垫乐')               # 10-26：来信段叠八音盒和底噪（letter_bed）
            seg['keep'] = bool(s.get('原响度'))         # 10-26：嘉宾口播自己混好了（-17.2 LUFS），不再拉到 -16
        else:
            seg = hold(s['内容'], s['占位秒'], s['占位说明'])
        seg['no'] = s['段号']   # 10-26：包装音效按段号对位（SFX_CUES）
        if not out or out[-1][0] != s['章']:
            out.append((s['章'], []))
        out[-1][1].append(seg)
    return out

# --hd 用：片序里还是粗剪 / 占位的段，换成手头有的新素材（只在这次全片测试里换，不改片序）
SRC_OVERRIDE = {}
PRESHOW = None

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f'失败：{" ".join(cmd[:12])}…\n{r.stderr[-2000:]}')
    return r

def probe_dur(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).stdout)

def probe_frames(path):
    r = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', path])
    return int(re.findall(r'\d+', r.stdout)[0])

_loud = {}
def loudness(path):
    """积分响度（LUFS），缓存在 work/loudness.json"""
    cache = f'{WORK}/loudness.json'
    if not _loud and os.path.exists(cache):
        _loud.update(json.load(open(cache)))
    st = os.stat(path)
    key = f'{path}|{st.st_size}|{int(st.st_mtime)}'   # 10-26：同名覆盖的文件（开场前换音轨这种）不再沿用旧响度
    if key not in _loud:
        r = subprocess.run(['ffmpeg', '-nostats', '-hide_banner', '-i', path, '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
        i = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
        _loud[key] = float(i[-1])
        json.dump(_loud, open(cache, 'w'), ensure_ascii=False, indent=1)
    return _loud[key]

def font(size):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([700, 100])
    return f

def label_png(text, path):
    """左上角段名：墨绿半透明底、奶白字"""
    f = font(22)
    x0, y0, x1, y1 = f.getbbox(text)
    img = Image.new('RGBA', (x1 + 28, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, img.width - 1, 39), 10, fill=(74, 99, 1, 190))
    d.text((14, 20), text, font=f, fill=(247, 252, 232, 255), anchor='lm')
    img.save(path)

def hold_png(line1, line2, path):
    img = Image.new('RGB', (W, H), (74, 99, 1))
    d = ImageDraw.Draw(img)
    d.text((W / 2, H / 2 - 30), line1, font=font(48), fill=(247, 252, 232), anchor='mm')
    d.text((W / 2, H / 2 + 36), line2, font=font(26), fill=(201, 222, 147), anchor='mm')
    img.save(path)

ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60',
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-an']

# 10-26 夜用户：「色彩范围这次一起统一成电视范围」「原则就是以后尽可能不要再踩坑」「尽量渲染出来的东西能直接拼接」。
#   以前包装段、嘉宾口播是 Remotion 出的全范围（pc），节目是电视范围（tv）：整片的编码头一段一段地变，
#   拼好以后再叠东西（抖音版加角标）ffmpeg 会在切换处重建滤镜图、丢掉叠加层。现在所有中间文件都转成电视范围，
#   拼接前 check_concat 逐个核对；渲出来的包装段本身已经是这套编码（电视范围、编码头一样），就不转码，只拷贝画面流。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h264_headers_equal import NORM as H264_NORM, headers as h264_headers

def src_range(path):
    """源片第一路画面的色彩范围：pc / tv / unknown；图片（占位卡）算 rgb"""
    if path.lower().endswith('.png'):
        return 'rgb'
    r = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_range', '-of', 'csv=p=0', path])
    return (r.stdout.strip().split(',')[0] or 'unknown')

_ref = {}
def ref_headers():
    """这台机器按 ENC 编出来的编码头（SPS/PPS）：渲出来的包装段和它一字不差才能直接拼"""
    if (W, H) not in _ref:
        ref = f'{WORK}/_ref_{W}x{H}_{hashlib.sha1(json.dumps(ENC).encode()).hexdigest()[:8]}.mp4'
        if not os.path.exists(ref):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=black:s={W}x{H}:r={FPS}', '-frames:v', '2', *ENC, ref], check=True)
        _ref[W, H] = h264_headers(ref, norm=True)
    return _ref[W, H]

def direct_ok(src):
    """包装段能不能不转码直接拼：h264、尺寸帧率对、yuv420p 电视范围、编码头和 ENC 编的一样"""
    r = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_name,width,height,r_frame_rate,pix_fmt,color_range', '-of', 'json', src])
    v = (json.loads(r.stdout or '{}').get('streams') or [{}])[0]
    if (v.get('codec_name'), v.get('width'), v.get('height'), v.get('r_frame_rate'), v.get('pix_fmt'), v.get('color_range')) != ('h264', W, H, f'{FPS}/1', 'yuv420p', 'tv'):
        return False
    try:
        return h264_headers(src, norm=True) == ref_headers()
    except subprocess.CalledProcessError:
        return False

def check_concat(files):
    """拼接前核对：每个中间文件都是 yuv420p 电视范围、编码头（SPS/PPS）和第一个一字不差，才 -c copy 直接拼；不然停下，说是哪几段"""
    bad, first = [], None
    for f in dict.fromkeys(files):
        p = f'{WORK}/{f}'
        r = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=pix_fmt,color_range', '-of', 'csv=p=0', p])
        pix, rng = (r.stdout.strip().split(',') + ['', ''])[:2]
        hd = h264_headers(p, norm=True)   # 颜色标签先统一（见 h264_headers_equal.NORM），其余一字不差
        first = first or (f, hd)
        if pix != 'yuv420p' or rng not in ('tv', 'unknown'):
            bad.append(f'{f}：{pix} {rng}（应为 yuv420p 电视范围）')
        elif hd != first[1]:
            bad.append(f'{f}：编码头和 {first[0]} 不一样')
    if bad:
        sys.exit('这些中间文件不能直接拼（-c copy 会花屏或颜色跳），先删掉重做：\n  ' + '\n  '.join(bad))
    print(f'拼接前核对：{len(dict.fromkeys(files))} 个中间文件都是电视范围，编码头一致')

def make_video(i, s):
    """第 i 段的画面中间文件（无声），返回帧数；文件名记在 s['file']（拼片时用）"""
    lab = f'{WORK}/lab{i:03d}.png'
    if not ARGS.hd:
        label_png(f'{i:02d}  {s["label"]}', lab)
    # 10-26 查过颜色：Remotion 渲的是 BT.601 + 全范围（yuvj420p），这里自动转格式时 ffmpeg 已经按源的标记转成 709，
    #   和 Remotion 直接出的静帧比平均只差 0.4（手动指定矩阵反而差 1.3），所以不用另外写颜色转换
    #   10-26 夜统一成电视范围：out_range=tv 按源的标记转；不加 accurate_rnd 整体偏暗约 1 级（A1 实测，和源片比 RGB 平均差 1.84，加了 1.52，原来 1.44）
    fit = f'scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos+accurate_rnd+full_chroma_int:out_range=tv,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={PAD},setsar=1'
    if s['kind'] == 'pkg':
        src = f'{PKG}/{s["comp"]}.mp4'
        n = probe_frames(src) if FPS == 60 else (probe_frames(src) + 1) // 2
        inp = ['-i', src]
    elif s['kind'] == 'prog':
        n = int((s.get('dur') or probe_dur(s['path']) - s['ss']) * FPS)
        inp = ['-ss', f'{s["ss"]:.4f}', '-i', s['path']]
    else:
        n = s['secs'] * FPS
        bg = f'{WORK}/hold{i:03d}.png'
        hold_png(s['label'], s['line2'], bg)
        inp = ['-loop', '1', '-framerate', str(FPS), '-i', bg]
    # 10-26：中间文件按内容命名（签名 = 用了哪些源文件、大小、修改时间、入点、段名、淡出），不按第几段：
    #   片源换成同样长的新版会重做（以前只看帧数会沿用旧画面）；片序里插段、删段，别的段照样复用（以前按位置命名，后面的全要重做）。
    #   局部替换：改哪段只重做哪段，其余直接拼（拼片是 -c copy，不重新压缩）
    srcs = [a for a in inp if os.path.isfile(a) and not a.startswith(WORK)]
    direct = s['kind'] == 'pkg' and ARGS.hd and not s.get('fade') and bool(srcs) and direct_ok(srcs[0])   # 源片还没渲出来（空跑时）就当不能直接拼
    extra = {'direct': 1} if direct else {'to_tv': 1} if srcs and src_range(srcs[0]) == 'pc' else {}   # 电视范围的源签名不变，以前的中间文件照用
    sig = json.dumps({'inp': inp, 'files': [[p, os.path.getsize(p), os.path.getmtime(p)] for p in srcs], 'label': s['label'], 'fade': s.get('fade') or 0,
                      'size': [W, H, FPS], 'hd': bool(ARGS.hd), 'pos': None if ARGS.hd else i, **extra}, ensure_ascii=False, sort_keys=True)   # 低清版左上角贴了段号，位置也算进去
    out = f'{WORK}/v_{hashlib.sha1(sig.encode()).hexdigest()[:16]}.mp4'
    s['file'] = os.path.basename(out)
    if os.path.exists(out) and not ARGS.force and i not in ARGS.only:
        got = probe_frames(out)
        if abs(got - n) <= 3:   # 源片比算的短一两帧的，上次就按实际帧数存了
            return got
    if direct:   # 渲出来就是这套编码：只拷贝画面流，不转码（声音另外混）
        run(['ffmpeg', '-v', 'error', '-y', '-i', srcs[0], '-map', '0:v:0', '-c', 'copy', '-an', out])
        print(f'  第 {i} 段 {s["comp"]}：编码一致，直接拼（没转码）')
        return probe_frames(out)
    fade = f',fade=t=out:st={max(0.0, n / FPS - s["fade"]):.3f}:d={s["fade"]}' if s.get('fade') else ''
    fc = f'[0:v]fps={FPS},{fit}{fade},format=yuv420p[b];[b][1:v]overlay=24:24[v]'
    labin = ['-i', lab]
    if ARGS.hd:   # 全片：不贴段名
        fc, labin = f'[0:v]fps={FPS},{fit}{fade},format=yuv420p[v]', []
    run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-y', *inp, *labin, '-filter_complex', fc, '-map', '[v]',
         '-frames:v', str(n), '-threads', '4', *ENC, out])
    got = probe_frames(out)
    if got != n:   # 源片比算的短一两帧：按实际帧数算
        print(f'  第 {i} 段帧数 {got}（预计 {n}）')
    return got

CARD_SECS = 5

def make_card(i, s):
    """只留包装层时，节目和占位换成 5 秒静态说明卡：节目里取一帧压暗，中间写是什么、原来多长"""
    out = f'{WORK}/c{i:03d}.mp4'
    png = f'{WORK}/card{i:03d}.png'
    if s['kind'] == 'prog':
        dur = s.get('dur') or probe_dur(s['path']) - s['ss']
        still = f'{WORK}/still{i:03d}.png'
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s["ss"] + dur * 0.4:.3f}', '-i', s['path'], '-frames:v', '1',
             '-vf', f'scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={PAD}', still])
        bg = Image.open(still).convert('RGB').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.34))
        note = '节目本体'
    else:
        dur = s['secs']
        bg = Image.new('RGB', (W, H), (74, 99, 1))
        note = '待交付'
    m, sec = divmod(int(round(dur)), 60)
    d = ImageDraw.Draw(bg)
    d.text((W / 2, H / 2 - 34), s['label'].replace('（占位）', ''), font=font(52), fill=(247, 252, 232), anchor='mm')
    d.text((W / 2, H / 2 + 34), f'{note}，正片里约 {m}:{sec:02d}，这里先剪掉', font=font(26), fill=(201, 222, 147), anchor='mm')
    bg.save(png)
    lab = f'{WORK}/labc{i:03d}.png'
    label_png(f'{i:02d}  {s["label"].replace("（占位）", "")}（已剪掉）', lab)
    n = CARD_SECS * FPS
    run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', png, '-i', lab,
         '-filter_complex', '[0:v][1:v]overlay=24:24,format=yuv420p[v]', '-map', '[v]', '-frames:v', str(n), *ENC, out])
    return n

def read_pcm(path, ss, n_samples, gain_db, fade_in=0.0, fade_out=0.0, tag=''):
    """从 path 的 ss 秒起取 n_samples 个采样，48k 立体声 s16，套增益、淡入淡出，返回 bytes"""
    tmp = f'{WORK}/a_{tag}.raw'
    af = [f'volume={gain_db:.2f}dB']
    dur = n_samples / SR
    if fade_in:
        af.append(f'afade=t=in:st=0:d={fade_in}')
    if fade_out:
        af.append(f'afade=t=out:st={max(0, dur - fade_out):.4f}:d={fade_out}')
    af += ['alimiter=limit=0.84:level=false', 'apad', f'atrim=end_sample={n_samples}']
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.4f}', '-i', path, '-vn', '-af', ','.join(af),
         '-ac', '2', '-ar', str(SR), '-f', 's16le', tmp])
    data = open(tmp, 'rb').read()
    os.remove(tmp)
    need = n_samples * 4
    return data[:need] + b'\0' * max(0, need - len(data))

# 来信垫乐（10-26 用户：「来信活动需要加BGM，和之前的技巧差不多，微弱的白噪声+轻轻的八音盒音乐就好」）：
# 八音盒两首轮流（五段来信接着上一段停下的地方往下放），比人声低 LETTER_MUSIC LU；纳西妲说话时再压 LETTER_DUCK dB、停顿时浮起来；
# 底下一层咖啡馆底噪（13.6 秒接成无缝循环），再低一大截。片序节目段写「垫乐」：「来信八音盒」就叠上
LETTER_MUSIC, LETTER_AIR, LETTER_DUCK = -15.0, -27.0, -4.0
# 10-26 用户：「音乐可以叠加环境中八音盒的那种效果，放在场景的一侧？不用完全正中」——八音盒当成店里一角在放的声音：
# 偏左 LETTER_PAN（-1 最左），远的一侧晚到 0.4 毫秒；只留 250 Hz–6.5 kHz（小盒子的声音），叠一层很短的房间混响（干 / 湿 = 1 / LETTER_WET）
LETTER_PAN, LETTER_WET = -0.35, 0.3

def widen_air(loop):
    """10-26 用户：「背景白噪声可以更有空间感吗」——原录音左右完全一样（相关 1.0），听着是贴在耳边的窄窄一条。
    左右各过一个不同的 30 毫秒去相关滤波（散开但不挪时间：末尾那两下杯碟声不会左右各响一次），
    再叠一层 1.2 秒、左右各自独立的房间尾巴，高频轻轻收掉往后退。全程按循环算（首尾接着），接缝不断；响度和原来一样"""
    import numpy as np
    from scipy import signal
    m = loop.mean(1)
    L = len(m)
    r = np.random.default_rng(1027)
    def circ(x, ir):                                                       # 循环卷积：尾巴绕回开头，循环接缝不断
        return np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(ir, L)))
    t = np.arange(int(0.03 * SR)) / SR
    t2 = np.arange(int(1.6 * SR)) / SR
    chans = []
    for ch in range(2):
        dec = r.standard_normal(len(t)) * np.exp(-6.9 * t / 0.03)
        dec[0] += 1.0                                                      # 留一点直达声，散开但不糊
        dec /= np.sqrt((dec ** 2).sum())
        x = circ(m, dec)
        ir = r.standard_normal(len(t2)) * np.exp(-6.9 * t2 / 1.2)
        ir = signal.sosfilt(signal.butter(1, 2500, 'low', fs=SR, output='sos'), ir)
        ir[:int(0.02 * SR)] = 0
        ir /= np.sqrt((ir ** 2).sum())
        chans.append(x + 0.6 * circ(x, ir))
    out = np.stack(chans, 1)
    k = SR // 2                                                            # 滤波前首尾各接半秒，接缝处不出毛刺
    pad = np.concatenate([out[-k:], out, out[:k]])
    pad = signal.sosfiltfilt(signal.butter(1, 7000, 'low', fs=SR, output='sos'), pad, axis=0)
    pad = signal.sosfiltfilt(signal.butter(1, 120, 'high', fs=SR, output='sos'), pad, axis=0)
    out = pad[k:-k]
    return (out * np.sqrt(np.mean(loop ** 2) / (np.mean(out ** 2, 0) + 1e-9))).astype(np.float32)   # 左右各自对齐，不偏

def place_in_room(x):
    """x：float32 立体声（八音盒）。转单声道 → 小盒子频段 → 短房间混响 → 声像偏一侧（等功率 + 远侧晚到）"""
    import numpy as np
    from scipy import signal
    mono = x.mean(1)
    mono = signal.sosfilt(signal.butter(2, [250, 6500], 'band', fs=SR, output='sos'), mono)
    r = np.random.default_rng(27)
    t = np.arange(int(0.7 * SR)) / SR
    irs = []
    for ch in range(2):                                                    # 左右不相关的尾巴：0.45 秒衰减，越往后越暗，几下早期反射
        ir = r.standard_normal(len(t)) * np.exp(-6.9 * t / 0.45)
        ir = signal.sosfilt(signal.butter(1, 3500, 'low', fs=SR, output='sos'), ir)
        ir[:int(0.012 * SR)] = 0
        for k in range(5):
            ir[int(r.uniform(.013, .045) * SR)] += r.uniform(.3, .6)
        irs.append(ir / np.sqrt((ir ** 2).sum()))
    th = (LETTER_PAN + 1) * np.pi / 4
    gl, gr = np.cos(th), np.sin(th)
    d = int(abs(LETTER_PAN) * 0.0004 / 0.35 * SR)                          # 远的一侧晚到约 0.4 毫秒
    dry = np.zeros((len(mono), 2), np.float32)
    near, far = (0, 1) if LETTER_PAN < 0 else (1, 0)
    dry[:, near] = mono * (gl if near == 0 else gr)
    dry[d:, far] = mono[:len(mono) - d] * (gr if far == 1 else gl)
    wet = np.stack([signal.oaconvolve(mono, irs[ch])[:len(mono)] for ch in range(2)], 1)
    out = dry + LETTER_WET * wet
    return (out * np.sqrt(np.mean(x ** 2) / (np.mean(out ** 2) + 1e-9))).astype(np.float32)   # 响度和原来一样，后面照常按 LETTER_MUSIC 压
LB = f'{SRC}/BGM/来信垫乐'
_lb = {}

def letter_bed(voice, n):
    import numpy as np
    if 'music' not in _lb:
        parts = []
        for f in ('几初的智愿_八音盒.wav', '净善的遐歌_八音盒.wav'):
            p = f'{LB}/{f}'
            k = int(probe_dur(p) * SR)
            parts.append(np.frombuffer(read_pcm(p, 0, k, PROG_LUFS + LETTER_MUSIC - loudness(p), tag='lbm'), np.int16).reshape(-1, 2).astype(np.float32))
            parts.append(np.zeros((int(1.2 * SR), 2), np.float32))          # 两首之间留一口气
        _lb['music'] = place_in_room(np.concatenate(parts))
        p = f'{LB}/咖啡馆底噪_cafe_night_02.wav'
        a = np.frombuffer(read_pcm(p, 0, int(probe_dur(p) * SR), PROG_LUFS + LETTER_AIR - loudness(p), tag='lba'), np.int16).reshape(-1, 2).astype(np.float32)
        f = 2 * SR                                                          # 首尾 2 秒等功率交叉，接成无缝循环
        th = np.linspace(0, np.pi / 2, f)[:, None]
        loop = a[f:].copy(); loop[-f:] = a[-f:] * np.cos(th) + a[:f] * np.sin(th)
        _lb['air'], _lb['pos'] = widen_air(loop), 0
    v = np.frombuffer(voice, np.int16).reshape(-1, 2).astype(np.float32)
    mus, air = _lb['music'], _lb['air']
    idx = (_lb['pos'] + np.arange(n)) % len(mus)
    m = mus[idx]
    _lb['pos'] = int((_lb['pos'] + n) % len(mus))
    ai = air[np.arange(n) % len(air)]
    # 人声包络：50 ms 一格，比 -38 dBFS 响算在说话；起 0.15 秒、收 0.6 秒，平滑后插值到每个采样
    hop = SR // 20
    mono = v.mean(1) / 32768
    rms = np.array([np.sqrt(np.mean(mono[i:i + hop] ** 2)) for i in range(0, n, hop)])
    act = (20 * np.log10(rms + 1e-9) > -38).astype(np.float32)
    env, g = np.zeros_like(act), 0.0
    for i, x in enumerate(act):
        c = np.exp(-1 / (0.15 * 20)) if x > g else np.exp(-1 / (0.6 * 20))
        g = c * g + (1 - c) * x; env[i] = g
    duck = 10 ** (LETTER_DUCK * np.interp(np.arange(n), np.arange(len(env)) * hop, env) / 20)
    fade = np.ones(n, np.float32); fl = min(int(1.5 * SR), n // 3)
    fade[:fl] = np.linspace(0, 1, fl); fade[-fl:] = np.linspace(1, 0, fl)
    out = v + (m * duck[:, None] + ai) * fade[:, None]
    return np.clip(out, -32768, 32767).astype(np.int16).tobytes()

# ───────── 包装音效（10-26 用户从试听里挑了 30 条：「这些可以用，但可能需要注意音量大小等等细节」） ─────────
# 编号对 06_总装/试听/试听清单.md，文件在 public/v3x/sfx（Freesound CC0）。只叠在包装段上，节目段不动；配乐混完以后再叠（add_sfx）。
# 三档音量：
#   「底」环境底噪（灯管、山风、咖啡馆、值机大厅……）：积分响度压到包装垫底以下 SFX_BED_LU，衬在音乐下面；
#   「点」小动作（夹子、钩子、扫码、翻页、胶带）、「重」撞击 / 烟花 / 风 / riser：短音效的积分响度不准，按最响的 50 毫秒对齐到 SFX_PEAK（dBFS）
SFX_DIR = f'{ROOT}/public/v3x/sfx'
SFX_FILE = {
    'S02': 'firework_launch_02.wav', 'S06': 'firework_burst_03.wav', 'S08': 'star_shimmer_02.wav', 'S10': 'shooting_star_01.wav',
    'S13': 'theatre_murmur_03.wav', 'S15': 'page_turn_02.wav', 'S18': 'tape_stick_05.wav', 'S20': 'paperclip_01.wav',
    'S24': 'hook_clink_02.wav', 'S27': 'paper_whoosh_02.wav', 'S28': 'wind_whoosh_01.wav', 'S30': 'mountain_wind_01.wav',
    'S34': 'birds_distant_01.wav', 'S37': 'tube_hum_02.wav', 'S38': 'light_flicker_01.wav', 'S40': 'insect_buzz_01.wav',
    'S45': 'cart_wheels_02.wav', 'S46': 'ribbon_swish_01.wav', 'S50': 'neon_buzz_02.wav', 'S52': 'crowd_cheer_02.wav',
    'S53': 'plastic_sleeve_01.wav', 'S56': 'riser_02.wav', 'S58': 'boom_impact_02.wav', 'S62': 'swoosh_short_03.wav',
    'S64': 'door_chime_02.wav', 'S66': 'door_hiss_02.wav', 'S67': 'airport_amb_01.wav', 'S70': 'scan_beep_02.wav',
    'S71': 'cafe_night_01.wav', 'S73': 'phone_swipe_01.wav',
    # 10-26 用户：「有些地铁之类的，可以加白噪声，我记得有白噪声资源呀」——第一批（B+序号，见 02_资料/原始素材/音效/00_下载清单.md）和第三批车站白噪声（W+序号）
    'B11': 'subway_arrive_01.wav', 'B17': 'train_night_interior_01.wav', 'B41': 'train_clack_01.wav',
    'W03': 'station_hall_03.wav', 'W05': 'station_amb_02.wav',
}
SFX_BED_LU = -15.0
SFX_PEAK = {'点': -26.0, '重': -21.0}
# 每条：(段号, 段内秒, 编号, 档[, 选项])。选项：at='onset'（默认，声音起头对准这一刻）或 'peak'（最响处对准：riser、呼一类）；
#   fi / fo = 点 / 重的淡入 / 淡出秒数（从录音中间截一段时用）；ss = 从文件第几秒起取；dur = 只取多长（底噪按 dur 铺满，比文件长就首尾交叉接成循环）；fade = 底噪淡入淡出秒数（默认 1）；gain = 在档位上再加减 dB
# 时间点是各合成里的帧 / 60（10-26 从代码里查的：动作开始、落定、擦屏最快那一帧……），合成改了时间要跟着改
SFX_CUES = [
    # 02 启程（A1-Switch7 = Switch8）：六次地图硬切「咚」（地球那一下最重），光柱 666 帧落地；切前 12–14 帧「呼」，跃迁 395 帧爆发
    *[('02', fr / 60, 'S58', '重', dict(gain=g)) for fr, g in ((145, -3), (183, -3), (221, -3), (436, 0), (487, -3), (537, -3), (666, -4))],
    *[('02', fr / 60, 'S62', '点', dict(gain=-6)) for fr in (131, 171, 209, 475, 525)],
    ('02', 395 / 60, 'S62', '点', dict(gain=-3)),
    # 07 十里花：车门 0–26 帧关上，开头就响关门提示
    ('07', 0.0, 'S64', '点', dict(gain=-3)),
    # 09 / 20 / 34 / 45 来信卡：夜里露台咖啡馆，整张卡铺满，结尾和来信里的咖啡馆底噪交叉
    *[(no, 0.0, 'S71', '底', dict(dur=8.0, fade=1.0)) for no in ('09', '20', '34', '45')],
    # 25 长江航道：645 帧江面铺满、上海卡开始落，riser 在这里到顶
    ('25', 645 / 60, 'S56', '重', dict(at='peak', gain=-3)),
    # 50 降落：59 帧进云；51 黄山站名卡：云带 384 帧盖满换主线；黄山户外山风（51 的 0–384、53 夜景 0–416、55 白天 19–435）
    ('50', 59 / 60, 'S28', '重', dict(gain=-6)),
    ('51', 372 / 60, 'S28', '重', dict(at='peak', gain=-5)),
    ('51', 0.0, 'S30', '底', dict(dur=384 / 60, fade=.8)),
    ('53', 0.0, 'S30', '底', dict(dur=416 / 60, fade=.8)),
    ('55', 19 / 60, 'S30', '底', dict(dur=(435 - 19) / 60, fade=.8)),
    # 55 人是猫报幕卡：两群鸟 88–435 帧飞过（取录音里鸟叫最密的一段）
    ('55', 88 / 60, 'S34', '底', dict(ss=13.0, dur=(435 - 88) / 60, fade=.8, gain=3)),
    # 车站 / 车厢白噪声（整段铺，淡入淡出）：03 北京地下站台（空站地铁进站）、07 十里花地铁车厢、13 单品作者D收卡高铁站台、15 重庆站台、39 绿皮车换站（铁轨咔嗒）、40 成都站台
    ('03', 0.0, 'B11', '底', dict(ss=2.0, dur=420 / 60, fade=.8, gain=2)),
    ('07', 0.0, 'B17', '底', dict(ss=1.0, dur=480 / 60, fade=.8, gain=1)),
    ('13', 0.0, 'W05', '底', dict(ss=143.0, dur=194 / 60, fade=.5)),
    ('15', 0.0, 'W05', '底', dict(ss=150.0, dur=420 / 60, fade=.8)),
    ('39', 0.0, 'B41', '底', dict(dur=240 / 60, fade=.5, gain=1)),
    ('40', 0.0, 'W03', '底', dict(ss=138.0, dur=420 / 60, fade=.8)),
    # 13 收卡·单品作者D：复兴号车门 80 帧重新打开
    ('13', 78 / 60, 'S66', '重', dict(gain=-4)),
    # 19 / 49 收卡的回形针（S20）：用户 10-26「撕下副卷的声效不好听，去掉」——两处都拿掉
    # 28 蜜糖报幕卡：霓虹 16 帧开始闪亮，473 帧被转场盖完
    ('28', 16 / 60, 'S50', '底', dict(dur=(473 - 16) / 60, fade=.5)),
    # 36 花神音游祭报幕卡：408 帧起推进大屏，欢呼在 460 帧最响，带过切进节目
    #   （用户 10-26：「演唱会那边的音频有个人喊了一句话，需要去掉」「最后两秒还有喊话」——这条录音最响的 9.2–10.3 秒本身就是一个人在喊，6.2 秒也有一声；
    #    按周期性查过，只有 6.5–8.4 秒是纯人群嘈杂，36 / 38 都只用这 1.9 秒，淡入淡出）
    ('36', 416 / 60, 'S52', '重', dict(ss=6.5, dur=1.9, fi=.5, fo=.8, gain=-6)),
    # 38 收卡：从大屏拉回来，观众 25 帧前后最响；90 帧透明卡套落定
    ('38', 0.0, 'S52', '重', dict(ss=6.5, dur=1.9, fi=.2, fo=.8, gain=-7)),
    ('38', 90 / 60, 'S53', '点', dict(at='peak')),
    # 42 一千年以后报幕卡：卧铺牌挂钩滑进来，50 帧摆到最远、83 帧回摆落定（代码里没有碰撞，按摆动算的）
    ('42', 50 / 60, 'S24', '点', dict(gain=-2)),
    ('42', 83 / 60, 'S24', '点', dict(gain=-7)),
    # 47 我不曾忘记报幕卡：值机大厅 20 帧看得见，422 帧起被翻牌转场换掉
    ('47', 20 / 60, 'S67', '底', dict(dur=(464 - 20) / 60, fade=.8)),
    # 49 收卡：86 帧扫码完成、「已登机」弹出
    ('49', 86 / 60, 'S70', '点', dict(gain=2)),
    # 50 降落：登机牌擦屏，432 帧过画面中线最快
    ('50', 432 / 60, 'S27', '重', dict(at='peak', gain=-4)),
    # 58 大合唱：90 帧烟花升空；200 / 216 / 230 帧三朵炸开；258 帧星点开始凝字、382 帧亮度涟漪；流星挑五颗（最亮那一帧）；467–1632 帧选座页下面剧场人声
    ('58', 90 / 60, 'S02', '重', dict(gain=-4)),
    ('58', 200 / 60, 'S06', '重'),
    ('58', 216 / 60, 'S06', '重', dict(gain=-8)),
    ('58', 230 / 60, 'S06', '重', dict(gain=-9)),
    ('58', 258 / 60, 'S08', '点'),
    ('58', 382 / 60, 'S08', '点', dict(gain=-5)),
    *[('58', fr / 60, 'S10', '点', dict(at='peak', gain=-6)) for fr in (602, 754, 971, 1162, 1296)],
    ('58', 467 / 60, 'S13', '底', dict(dur=(1632 - 467) / 60, fade=1.4)),
    # 60 结尾：手机下拉通知（最快在 ~175 帧）、点开（330）、上推回主屏（1648）；1642 帧起候车亭灯管嗡嗡到擦完；
    #   1792 帧灯管闪一下、灯箱背光闪（1913、2464）；小虫两下；花车进站车轮 2632–2732、出站 4093 起；飘带两下
    ('60', 175 / 60, 'S73', '点', dict(at='peak')),
    ('60', 330 / 60, 'S73', '点', dict(at='peak', gain=-3)),
    ('60', 1648 / 60, 'S73', '点', dict(at='peak')),
    ('60', 1642 / 60, 'S37', '底', dict(dur=(4174 - 1642) / 60, fade=.6, gain=-2)),
    ('60', 1792 / 60, 'S38', '点', dict(at='peak', ss=2.4, dur=1.0, gain=-4)),
    ('60', 1913 / 60, 'S38', '点', dict(at='peak', ss=2.4, dur=1.0, gain=-9)),
    ('60', 2464 / 60, 'S38', '点', dict(at='peak', ss=2.4, dur=1.0, gain=-9)),
    ('60', 1720 / 60, 'S40', '点', dict(gain=-10)),
    ('60', 2250 / 60, 'S40', '点', dict(gain=-10)),
    ('60', 2632 / 60, 'S45', '重', dict(dur=1.7, gain=-4)),
    ('60', 4093 / 60, 'S45', '重', dict(dur=2.0, gain=-4)),
    ('60', 2700 / 60, 'S46', '点', dict(gain=-8)),
    ('60', 4100 / 60, 'S46', '点', dict(gain=-8)),
]
_sfx = {}

def sfx_pcm(cid):
    """解码成 48k 立体声 float32（原响度），缓存"""
    import numpy as np
    if cid not in _sfx:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SFX_DIR}/{SFX_FILE[cid]}', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
        _sfx[cid] = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()
    return _sfx[cid]

def sfx_clip(cid, lvl, at='onset', ss=0.0, dur=None, fade=1.0, gain=0.0, fi=0.0, fo=0.0):
    """一条音效套好档位增益，返回（int16 刻度的 float32 立体声，对准点的采样位置）"""
    import numpy as np
    x = sfx_pcm(cid)[int(ss * SR):]
    if lvl == '底':
        n = int((dur or len(x) / SR) * SR)
        if n > len(x):                                                     # 循环：首尾 2 秒等功率交叉
            f = min(2 * SR, len(x) // 4)
            th = np.linspace(0, np.pi / 2, f)[:, None]
            loop = x[f:].copy(); loop[-f:] = x[-f:] * np.cos(th) + x[:f] * np.sin(th)
            x = loop[np.arange(n) % len(loop)]
        else:
            x = x[:n]
        g = 10 ** ((BED_LUFS + SFX_BED_LU + gain - loudness(f'{SFX_DIR}/{SFX_FILE[cid]}')) / 20)
        fl = min(int(fade * SR), n // 3)
        ramp = np.ones(n, np.float32); ramp[:fl] = np.linspace(0, 1, fl); ramp[n - fl:] = np.linspace(1, 0, fl)
        return x * (g * 32767) * ramp[:, None], 0
    if dur:
        x = x[:int(dur * SR)].copy()
        k = min(len(x), SR * 3 // 100); x[len(x) - k:] *= np.linspace(1, 0, k)[:, None]
    if fi:                                                                 # 从录音中间截起时淡入，不硬起
        x = x.copy(); k = min(len(x), int(fi * SR)); x[:k] *= np.linspace(0, 1, k)[:, None]
    if fo:                                                                 # 截在中间时淡出
        x = x.copy(); k = min(len(x), int(fo * SR)); x[len(x) - k:] *= np.linspace(1, 0, k)[:, None]
    h = SR // 20
    env = np.sqrt(np.convolve(x.mean(1) ** 2, np.ones(h) / h, 'same')) + 1e-9
    g = 10 ** ((SFX_PEAK[lvl] + gain - 20 * np.log10(env.max())) / 20)
    a = int(np.argmax(env)) if at == 'peak' else int(np.argmax(env > env.max() * 10 ** (-30 / 20)))
    return x * (g * 32767), a

# 10-26 夜：结尾的投稿版 E1-Ending-Upload（用户：「投稿版花车这样可以」）= 保守版的时间线去掉引导那一句（第 3203–4050 帧，正好 32 拍）。
#   配乐、音效都照没剪的时间线排，再把这一段剪掉：配乐 40 毫秒交叉、同一个拍位接上；剪掉那段里的点状音效不放，铺底的音效跟着缩短
CUTS = {'E1-Ending-Upload': [(3203, 4050)]}
CUT_XF = 0.04

def cut_map(comp, fr, clamp=False):
    """comp 里按没剪的时间线算的第 fr 帧 → 剪完以后的帧；落在剪掉那段里：clamp 就贴到剪口，否则返回 None"""
    d = 0
    for a, b in CUTS.get(comp, []):
        if fr >= b:
            d += b - a
        elif fr >= a:
            return a - d if clamp else None
    return fr - d

def cut_pcm(data, group):
    """一组连着放的包装段的配乐（按没剪的时间线读的，bytes）→ 剪掉 CUTS 里那几段，剪口交叉淡化"""
    import numpy as np
    spans, t = [], 0
    for x in group:
        spans += [((t + a) * SPF, (t + b) * SPF) for a, b in CUTS.get(x.get('comp'), [])]
        t += x['n'] + sum(b - a for a, b in CUTS.get(x.get('comp'), []))
    if not spans:
        return data
    a = np.frombuffer(data, np.int16).reshape(-1, 2).astype(np.float32)
    xf = int(CUT_XF * SR)
    for p0, p1 in reversed(spans):
        ramp = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
        mid = a[p0 - xf:p0] * (1 - ramp) + a[p1 - xf:p1] * ramp
        a = np.concatenate([a[:p0 - xf], mid, a[p1:]])
    return np.clip(a, -32768, 32767).astype(np.int16).tobytes()

def add_sfx(wav, segs):
    """配乐混好的 mix.wav 上原地叠音效（memmap，不整条读进内存），段号 → 这一段在整片里的起点"""
    import numpy as np
    off = open(wav, 'rb').read(4096).index(b'data') + 8
    mm = np.memmap(wav, np.int16, 'r+', offset=off)
    mm = mm[:len(mm) // 2 * 2].reshape(-1, 2)
    start, t = {}, 0
    for s in segs:
        if s['kind'] == 'pkg' and s.get('no'):
            start[s['no']] = (t * SPF, s)
        t += s['n']
    for no, sec, cid, lvl, *opt in SFX_CUES:
        if no not in start:
            continue
        comp, o = start[no][1].get('comp'), dict(opt[0]) if opt else {}
        if comp in CUTS:   # 投稿版结尾这类剪过的：时间点换到剪过的时间线上
            m = cut_map(comp, sec * FPS)
            if m is None:
                continue
            if 'dur' in o:
                o['dur'] = (cut_map(comp, sec * FPS + o['dur'] * FPS, clamp=True) - m) / FPS
            sec = m / FPS
        x, a = sfx_clip(cid, lvl, **o)
        p0 = start[no][0] + int(round(sec * SR)) - a
        if p0 < 0:
            x, p0 = x[-p0:], 0
        p1 = min(len(mm), p0 + len(x))
        mm[p0:p1] = np.clip(mm[p0:p1].astype(np.float32) + x[:p1 - p0], -32768, 32767).astype(np.int16)
        start[no][1].setdefault('sfx', []).append(cid)
    mm.flush()
    del mm
    for s in segs:
        if s.get('sfx'):
            s['bgm'] += '，音效 ' + ' '.join(sorted(set(s['sfx'])))

def credits_bed(n):
    """片尾 + 结束卡的配乐（n 个采样）：前一首取 [a, b]，b 落点淡出 CREDITS_XF 秒、同时圆舞曲从头进，圆舞曲放完正好到结尾"""
    import numpy as np
    lead, ends = CREDITS_LEAD
    main_ = BEDS['credits']
    T, Lm = n / SR, probe_dur(main_)
    cand = [(b, b - CREDITS_XF + Lm - T) for b in ends]          # a = b − 交叉 + 圆舞曲长 − 总长
    ok = [c for c in cand if 0 <= c[1] <= 15]                    # 开头最多跳过 15 秒（跳了就淡入）
    longer = [c for c in cand if c[1] > 15]
    b, a = ok[0] if ok else min(longer, key=lambda c: c[1]) if longer else (max(ends), 0.0)
    lead_n = int(round((b - a) * SR))
    x = np.frombuffer(read_pcm(lead, a, lead_n, BED_LUFS - loudness(lead), fade_in=1.5 if a > 0 else 0.0, fade_out=CREDITS_XF, tag='cl'), np.int16)
    off = lead_n - int(CREDITS_XF * SR)
    m = np.frombuffer(read_pcm(main_, 0, max(0, n - off), BED_LUFS - loudness(main_), tag='cm'), np.int16)
    out = np.zeros(n * 2, np.int32)
    out[:min(len(x), n * 2)] += x[:n * 2]
    out[off * 2:off * 2 + len(m)] += m[:max(0, n * 2 - off * 2)]
    note = f'{os.path.basename(lead)} {a:.1f}–{b:.1f}s → {os.path.basename(main_)} 整首'
    if not ok:
        note += '（片尾长度超出两首能对齐的范围，结尾可能留静音或开头跳得多，要重挑落点）'
    return np.clip(out, -32768, 32767).astype(np.int16).tobytes(), note

def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    segs = []
    if ARGS.v2:
        chapters = chapters_from_plan() if os.path.exists(PLAN) else chapters_v2()
    else:
        chapters = CHAPTERS
    for ch, items in chapters:
        for s in items:
            s['chapter'] = ch
            segs.append(s)
    if ARGS.trim:   # 10-26 用户：「单品（包括主线、来信等）只需要前10秒和后10秒」——看包装和节目怎么接，节目中间换成一张 2 秒的说明卡
        T, out_ = ARGS.trim, []
        for s in segs:
            dur = (s.get('dur') or probe_dur(s['path']) - s['ss']) if s['kind'] == 'prog' else 0
            if s['kind'] != 'prog' or dur <= 2 * T + 4:
                out_.append(s); continue
            m, sec = divmod(int(dur - 2 * T), 60)
            head = prog(s['path'], f"{s['label']}（前 {T} 秒）", s['ss'], T)
            head['pre'] = s.get('pre') or 0.0
            mid = hold(s['label'], 2, f'中间省略 {m}:{sec:02d}')
            tail = prog(s['path'], f"{s['label']}（后 {T} 秒）", s['ss'] + dur - T, T, s.get('fade') or 0.0)
            head['under'] = tail['under'] = s.get('under')
            head['keep'] = tail['keep'] = s.get('keep')
            for x in (head, mid, tail):
                x['chapter'] = s['chapter']
            out_ += [head, mid, tail]
        segs = out_
    for i, s in enumerate(segs, 1):
        s['i'] = i
        if ARGS.prep:   # 包装段还在渲：先把节目和占位做掉、量好响度
            if s['kind'] != 'pkg':
                s['n'] = make_video(i, s)
                if s['kind'] == 'prog':
                    loudness(s['path'])
                print(f'{i:02d} {s["label"]} {s["n"]} 帧', flush=True)
            continue
        if ARGS.pkg_only and s['kind'] != 'pkg':
            s['n'] = make_card(i, s)
            s['card'] = True
        else:
            s['n'] = make_video(i, s)
        print(f'{i:02d} {s["label"]} {s["n"]} 帧', flush=True)
    if ARGS.prep:
        for p in BEDS.values():
            loudness(p)
        return

    # 音频：节目用自己的声音（-16），包装段按垫底分组连着放（-19），占位静音
    wav = f'{WORK}/mix.wav'
    ww = wave.open(wav, 'wb')
    ww.setnchannels(2); ww.setsampwidth(2); ww.setframerate(SR)
    import numpy as np

    class Mix:
        """10-26：最后 HOLD 秒先压着不写。后面的节目要「声音先进」（片序「声音提前」秒）时，把它开头那段叠进压着的尾巴里，
        原来的声音（站名卡的垫底）在这段里线性淡出——主线开头黑底城市名那几秒的音乐和旁白不再被入点切掉（用户：「重庆似乎也被切的有点多，BGM不太对劲」）"""
        HOLD = 5 * SR
        def __init__(self, w): self.w, self.buf = w, np.zeros((0, 2), np.int32)
        def writeframes(self, data):
            a = np.frombuffer(data, np.int16).reshape(-1, 2).astype(np.int32)
            self.buf = np.concatenate([self.buf, a])
            if len(self.buf) > self.HOLD:
                k = len(self.buf) - self.HOLD
                self.w.writeframes(np.clip(self.buf[:k], -32768, 32767).astype(np.int16).tobytes())
                self.buf = self.buf[k:]
        def under(self, data):
            a = np.frombuffer(data, np.int16).reshape(-1, 2).astype(np.int32)
            m = min(len(a), len(self.buf))
            if not m: return
            tail = self.buf[len(self.buf) - m:] * np.linspace(1, 0, m)[:, None]
            self.buf[len(self.buf) - m:] = tail.astype(np.int32) + a[len(a) - m:]
        def close(self):
            self.w.writeframes(np.clip(self.buf, -32768, 32767).astype(np.int16).tobytes())
            self.w.close()
    w = Mix(ww)
    pos = {k: (BED_START.get(k, 0.0) if ARGS.v2 else 0.0) for k in BEDS}
    i = 0
    while i < len(segs):
        s = segs[i]
        if s['kind'] == 'pkg':
            j = i
            while j + 1 < len(segs) and segs[j + 1]['kind'] == 'pkg' and segs[j + 1]['bed'] == s['bed']:
                j += 1
            n = sum(x['n'] for x in segs[i:j + 1]) * SPF
            cut = sum(b - a for x in segs[i:j + 1] for a, b in CUTS.get(x.get('comp'), [])) * SPF   # 剪掉的那几段也照读，读完再剪
            if s['bed'] == 'credits' and ARGS.v2:   # 片尾两首连放，见 CREDITS_LEAD
                data, s['bgm'] = credits_bed(n)
                w.writeframes(data)
                for x in segs[i + 1:j + 1]:
                    x['bgm'] = '（同上，连着放）'
                i = j + 1
                continue
            path = BEDS[s['bed']]
            length = probe_dur(path)
            if pos[s['bed']] + n / SR > length - 2:
                pos[s['bed']] = 0.0
            ss = pos[s['bed']]
            first = ss == (BED_START.get(s['bed'], 0.0) if ARGS.v2 else 0.0)
            s['bgm'] = f'{os.path.basename(path)} 从 {ss:.1f}s'
            for x in segs[i + 1:j + 1]:
                x['bgm'] = '（同上，连着放）'
            w.writeframes(cut_pcm(read_pcm(path, ss, n + cut, BED_LUFS - loudness(path), fade_in=0.0 if ss == 0 else (0.15 if first else 0.4), fade_out=0.6, tag=f'{i}'), segs[i:j + 1]))
            pos[s['bed']] = ss + (n + cut) / SR
            i = j + 1
        elif s.get('card'):
            w.writeframes(b'\0' * (s['n'] * SPF * 4))
            s['bgm'] = '静音（说明卡）'
            i += 1
        elif s['kind'] == 'prog':
            n = s['n'] * SPF
            pre = min(s.get('pre') or 0.0, s['ss'])
            gain = 0.0 if s.get('keep') else PROG_LUFS - loudness(s['path'])
            # 10-26：按原响度用的段（开场前、嘉宾）旁边有同名 .wav 就读它——无损母带，不从 mp4 里的 AAC 再解一遍
            apath = os.path.splitext(s['path'])[0] + '.wav'
            apath = apath if s.get('keep') and os.path.exists(apath) else s['path']
            if ARGS.uhd and '/full4k/' in apath and not run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', apath]).stdout.strip():
                apath = apath.replace('/full4k/', '/full1080/')   # 4K 合成按「包装」静音渲的：声音读 1080 那份（同一个合成，帧数、声音一样）
            if pre > 0:   # 声音先进：从入点前 pre 秒起读，前 pre 秒叠到上一段尾巴上（渐入），其余照常接
                k = int(round(pre * SR))
                data = read_pcm(apath, s['ss'] - pre, n + k, gain, fade_in=pre, fade_out=s.get('fade') or 0.0, tag=f'{i}')
                w.under(data[:k * 4]); w.writeframes(data[k * 4:])
            else:
                data = read_pcm(apath, s['ss'], n, gain, fade_out=s.get('fade') or 0.0, tag=f'{i}')
                if s.get('under') == '来信八音盒':
                    data = letter_bed(data, n)
                w.writeframes(data)
            s['bgm'] = (f'节目原声（{loudness(apath):.1f} LUFS，按原样{"，读同名 wav" if apath != s["path"] else ""}）' if s.get('keep') else f'节目原声（{loudness(s["path"]):.1f} → -16 LUFS）') + (f'，声音提前 {pre:.2f} 秒进' if pre > 0 else '') + ('，叠八音盒 + 咖啡馆底噪' if s.get('under') == '来信八音盒' else '')
            i += 1
        else:
            w.writeframes(b'\0' * (s['n'] * SPF * 4))
            s['bgm'] = '静音（占位）'
            i += 1
    w.close()
    if SFX_CUES:
        add_sfx(wav, segs)

    lst = f'{WORK}/list.txt'
    files = ['c%03d.mp4' % s['i'] if s.get('card') else s['file'] for s in segs]
    check_concat(files)   # 范围、编码头不一致就停在这里，不出一个看着正常、换个播放器就花的成片
    with open(lst, 'w') as f:
        for name in files:
            f.write(f"file '{name}'\n")
    total = sum(s['n'] for s in segs)
    out = f'{OUT}/旅叶知微_正片_{NAME}_{H}p{FPS}.mp4'
    run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav,
         '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-bsf:v', H264_NORM, '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out])   # 整片颜色标签统一成 bt709
    got = probe_frames(out)
    print(f'整片 {got} 帧（应为 {total}），{got / FPS / 60:.1f} 分钟')

    # 时间码表
    def tc(fr):
        s_, f_ = divmod(fr, FPS)
        h, s_ = divmod(s_, 3600)
        m, s_ = divmod(s_, 60)
        return f'{h:d}:{m:02d}:{s_:02d}.{f_:02d}'
    rows, t = [], 0
    for s in segs:
        kind = '说明卡' if s.get('card') else {'pkg': '包装', 'prog': '节目', 'hold': '占位'}[s['kind']]
        src = s.get('comp') or os.path.basename(s.get('path', '')) or '—'
        rows.append([f'{s["i"]:02d}', s['chapter'], kind, s['label'], tc(t), tc(t + s['n']), f'{s["n"] / FPS:.2f}', src, s['bgm']])
        t += s['n']
    head = ['段', '章', '类型', '内容', '开始', '结束', '时长(秒)', '来源', '声音']
    with open(f'{OUT}/时间码表.csv', 'w', newline='', encoding='utf-8-sig') as f:
        csv.writer(f).writerows([head, *rows])
    with open(f'{OUT}/时间码表.md', 'w') as f:
        f.write(f'# 旅叶知微 正片 {NAME} 时间码表\n\n整片 {tc(total)}（{total} 帧，{FPS} fps）。时间码格式 时:分:秒.帧。\n\n')
        f.write('| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head) + '\n')
        for r in rows:
            f.write('| ' + ' | '.join(r) + ' |\n')
    for ext in ('csv', 'md'):   # 10-27：几个版本接连出到同一个文件夹，另存一份带版本名的，不互相覆盖
        shutil.copy2(f'{OUT}/时间码表.{ext}', f'{OUT}/时间码表_{NAME}.{ext}')
    print(out)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', type=int, nargs='*', default=[])
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--prep', action='store_true')
    ap.add_argument('--pkg-only', action='store_true', help='只留包装层，节目和占位换成 5 秒说明卡')
    ap.add_argument('--v2', action='store_true', help='第二版片序（检查点 6 的新合成）')
    ap.add_argument('--hd', action='store_true', help='1080p60 全片：包装段读 out/v3x/full1080/pkg，不贴段名，前面接开场前 10 分钟')
    ap.add_argument('--trim', type=int, default=0, help='小样：每个节目只留前后各 N 秒（10-26 用户要的看包装衔接版）')
    ap.add_argument('--preshow', default='', help='低清版前面也接开场前（给文件路径）')
    ap.add_argument('--final', action='store_true', help='和 --hd 一起用：终版，出到 06_总装/终版_1080p60/（文件名带出片时刻，不覆盖上一版）')
    # 10-27 凌晨用户：「我们需要有完整的各个模块，然后也需要有一些预制的版本，面对不同的场景需求」——同一份片序出不同版本：
    #   平台通用版 = --no-preshow --swap 60=E1-Ending-Upload --tag 通用版（从嘉宾口播开始、花车不写引导、完整片尾）
    ap.add_argument('--swap', action='append', default=[], help='段号=合成：这一版把某段换成另一个合成，可以给多个')
    ap.add_argument('--no-preshow', action='store_true', help='不接开场前 10 分钟（通用版）')
    ap.add_argument('--tag', default='', help='版本名，写进输出文件名和时间码表名（比如 通用版）')
    ap.add_argument('--uhd', action='store_true', help='4K60 全片：其余和 --hd 一样，包装段读 out/v3x/full4k/pkg，中间文件放 full4k/work，--final 出到 06_总装/终版_4K60/')
    ARGS = ap.parse_args()
    ARGS.hd = ARGS.hd or ARGS.uhd
    ver = 'v2' if ARGS.v2 else 'v1'
    NAME = f'包装层{ver}' if ARGS.pkg_only else f'粗剪{ver}'
    OUT = f'{PROJ}/06_总装/{"包装层" if ARGS.pkg_only else "粗剪"}_{ver}'
    if ARGS.v2:   # 第二版的中间文件、包装段分开放，不覆盖第一版
        PKG = f'{ROOT}/out/v3x/assemble/pkg_0.5_v2'
        WORK = f'{ROOT}/out/v3x/assemble/work_v2'
    if ARGS.trim:
        NAME, OUT = f'小样_节目只留头尾{ARGS.trim}秒', f'{PROJ}/06_总装/小样_节目只留头尾'
    if ARGS.preshow:
        PRESHOW = ARGS.preshow
    if ARGS.hd:
        W, H, FPS = 1920, 1080, 60
        SPF = SR // FPS
        ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '120',
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-an']
        PKG = f'{ROOT}/out/v3x/full1080/pkg'
        WORK = f'{ROOT}/out/v3x/full1080/work'
        NAME, OUT = '全片测试', f'{PROJ}/06_总装/全片_1080p60_测试'
        if ARGS.final:   # 10-26 最终渲染会话问终版放哪：先出到 06_总装/终版_1080p60（带时刻，不覆盖上一版），用户认可后再拷进主文件夹 20_成片（那里「只放你认可的版本」）
            NAME, OUT = f'终版_{ARGS.tag + "_" if ARGS.tag else ""}{time.strftime("%m%d_%H%M")}', f'{PROJ}/06_总装/终版_1080p60'
        PRESHOW = f'{ROOT}/out/v3x/full1080/preshow_1080p60.mp4'
        U = f'{SRC}/单品视频'
        # 10-26 起所有片源都写在片序里（《MinecraftDa's travel》12:19 交了最终定稿），不再临时替换
        SRC_OVERRIDE = {}
    if ARGS.uhd:   # 10-26 用户：「你就按照4K的全部需求来做……后续我们只要拼接就能用的那种」——编码、片序、声音都和 --hd 一样，只换尺寸和目录
        W, H = 3840, 2160
        PKG = f'{ROOT}/out/v3x/full4k/pkg'
        WORK = f'{ROOT}/out/v3x/full4k/work'
        NAME, OUT = '全片测试', f'{PROJ}/06_总装/全片_4K60_测试'
        if ARGS.final:
            NAME, OUT = f'终版_{ARGS.tag + "_" if ARGS.tag else ""}{time.strftime("%m%d_%H%M")}', f'{PROJ}/06_总装/终版_4K60'
        if os.path.exists(f'{ROOT}/out/v3x/full4k/preshow_2160p60.mp4'):   # 开场前出了原生 4K 就用它，没有就把 1080 那份放大
            PRESHOW = f'{ROOT}/out/v3x/full4k/preshow_2160p60.mp4'
        os.makedirs(WORK, exist_ok=True)
        if not os.path.exists(f'{WORK}/loudness.json') and os.path.exists(f'{ROOT}/out/v3x/full1080/work/loudness.json'):
            shutil.copy2(f'{ROOT}/out/v3x/full1080/work/loudness.json', f'{WORK}/loudness.json')   # 片源一样，响度直接借 1080 量好的（键里有大小和修改时间）
    main()
