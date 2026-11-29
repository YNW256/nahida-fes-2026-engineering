#!/usr/bin/env python3
"""正片终渲：Mac + Windows 台式机分着渲（10-26 用户：「我计划拿到台式机（windows，可能需要一定的跨平台）上进行并行最终渲染，
来提高效率，windows上会有codex gpt接手」）。

分工（详见 06_总装/最终渲染_交接/00_方案_Mac与台式机并行渲染.md）：
  Mac 打包（out/v3x/full1080/bundle/<入口>），整份拷给台式机；台式机只渲染，不自己打包，所以两边画的是同一份代码。
  台式机渲片序里的包装段（长段切块并行），Mac 同时用 build_rough.py --v2 --hd --prep 转节目；
  台式机交回 pkg/<合成>.mp4，Mac collect 收进 out/v3x/full1080/pkg，再 render_full_1080.py --skip-render 总装。

两台机器用同一个脚本，只用 Python 标准库（compare 除外，它只在 Mac 上跑、要 numpy + PIL）。
Remotion 直接用 node 跑工程里的 @remotion/cli（不经 npx，Windows 上不过 cmd.exe）；
ffprobe / ffmpeg 优先用系统的，没有就用 Remotion 自带的（remotion ffprobe / remotion ffmpeg）。

子命令（在哪台跑）：
  bundle   （Mac）重新打包几个入口（打好了才换掉旧包）
  plan     （Mac）按片序和包里的实际帧数出任务单 jobs.json：哪台渲哪段、长段怎么切块、每个包的指纹、对照帧；
           --hold 没定稿的入口（段先不渲）；节目里 源_高清 指向 full1080/pkg 的合成（嘉宾口播）自动加上、带声音
  pack     （Mac）把要给台式机的东西放进 out/v3x/dist/outbox（包用 APFS 克隆，不占空间）
  doctor   （两边）查环境：Node、Remotion、浏览器、GPU、像素字体、内存、磁盘，结果写 doctor.json
  verify   （两边）核对包的指纹和帧数和任务单一致（对不上 = 代码版本不一样，别渲）
  stills   （两边）按任务单里的对照帧出静帧，两边一比就知道字和滤镜画得一不一样
  bench    （台式机）测速：几段各渲 240 帧，比 angle / 默认渲染器、一个进程 / 两个进程
  tune     （台式机）调优：几个进程 × 几个标签页（× 编码预设）的组合各渲同样多帧，记 CPU / 显卡占用，挑总吞吐最高的
  render   （两边）渲本机分到的段；中断了重跑会跳过已经渲好的块；切块的段齐了自动拼起来、核帧数
  stop     （两边）停掉本机正在跑的 render（整个进程树，只停这个脚本自己起的）
  collect  （Mac）收台式机交回的 pkg：核帧数、校验和、版本，放进 out/v3x/full1080/pkg（旧的挪进备份）
  compare  （Mac）两边的对照静帧逐张比（PSNR、差异最大的地方放大并排）

目录（自动认）：脚本在 05_动效工程/scripts/assemble 下 = Mac 布局；否则 = 台式机布局，HOME 是脚本所在文件夹的上一层：
  Mac    ：node_modules = 05_动效工程/，包 = out/v3x/full1080/bundle，成片 = out/v3x/full1080/pkg，其余 = out/v3x/dist
  台式机 ：node_modules = HOME/env，包 = HOME/bundle，成片 = HOME/results/pkg，其余 = HOME/results
  环境变量 NAHIDA_RENDER_HOME 可以指定台式机的 HOME。
"""
import argparse, hashlib, json, os, platform, re, shutil, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, wait

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows 控制台默认 GBK，打印中文名会报错
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:
    pass

WIN = os.name == 'nt'
HERE = os.path.dirname(os.path.abspath(__file__))
MAC_ROOT = os.path.abspath(os.path.join(HERE, '../..'))
IN_PROJECT = os.path.basename(HERE) == 'assemble' and os.path.exists(os.path.join(MAC_ROOT, 'package.json'))
if IN_PROJECT:
    ROOT = MAC_ROOT
    ENV = ROOT
    BUNDLES = f'{ROOT}/out/v3x/full1080/bundle'
    OUT = f'{ROOT}/out/v3x/full1080/pkg'
    WORKDIR = f'{ROOT}/out/v3x/dist'
    MACHINE = 'mac'
else:
    ROOT = os.environ.get('NAHIDA_RENDER_HOME') or os.path.dirname(HERE)
    ENV = f'{ROOT}/env'
    BUNDLES = f'{ROOT}/bundle'
    OUT = f'{ROOT}/results/pkg'
    WORKDIR = f'{ROOT}/results'
    MACHINE = 'win' if WIN else 'mac'
JOBS = f'{WORKDIR}/jobs.json' if IN_PROJECT else f'{ROOT}/jobs.json'
CLI_JS = f'{ENV}/node_modules/@remotion/cli/remotion-cli.js'
PIDFILE = f'{WORKDIR}/render.pid'
_lock = threading.Lock()
_children = set()
STOP = threading.Event()


# ───────── 小工具 ─────────

def now():
    return time.strftime('%m-%d %H:%M:%S')


def say(*a):
    with _lock:
        print(f'[{now()}]', *a, flush=True)


def node():
    return shutil.which('node') or 'node'


def cli(*args):
    return [node(), CLI_JS, *args]


def ffprobe():
    p = shutil.which('ffprobe')
    return [p] if p else cli('ffprobe')


def ffmpeg():
    p = shutil.which('ffmpeg')
    return [p] if p else cli('ffmpeg')


def low_priority(cmd):
    """重活降优先级：Mac / Linux 加 nice -n 10；Windows 用「低于正常」优先级启动（子进程 Chrome 会跟着继承）"""
    if WIN:
        return cmd, dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    return ['nice', '-n', '10', *cmd], {}


def run(cmd, low=False, **kw):
    """跑一条命令，输出按 UTF-8 收（Windows 默认按 GBK 解会报错）；子进程记下来，停的时候整棵树一起停"""
    extra = {}
    if low:
        cmd, extra = low_priority(cmd)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=kw.pop('cwd', ENV if os.path.isdir(ENV) else ROOT), **extra, **kw)
    with _lock:
        _children.add(p)
    try:
        out, err = p.communicate()
    finally:
        with _lock:
            _children.discard(p)
    return p.returncode, out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace')


def frames_of(path):
    if not os.path.exists(path):
        return 0
    rc, out, _ = run([*ffprobe(), '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets',
                      '-of', 'csv=p=0', path])
    m = re.findall(r'\d+', out)
    return int(m[0]) if rc == 0 and m else 0


def probe(path):
    rc, out, _ = run([*ffprobe(), '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,width,height,r_frame_rate:format=duration',
                      '-of', 'json', path])
    return json.loads(out) if rc == 0 else {}


def sha256(path, cache=None):
    st = os.stat(path)
    key = f'{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}'
    if cache is not None and key in cache:
        return cache[key]
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    if cache is not None:
        cache[key] = h.hexdigest()
    return h.hexdigest()


def load_cache():
    p = f'{WORKDIR}/sha_cache.json'
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_cache(c):
    os.makedirs(WORKDIR, exist_ok=True)
    json.dump(c, open(f'{WORKDIR}/sha_cache.json', 'w', encoding='utf-8'))


# 包里不用传的：public/v3x/sfx 是总装混音用的音效（822 MB），画面代码不读它，渲染一律 --muted。指纹和出件夹都跳过它
SKIP = ('public/v3x/sfx/',)


FONT_REL = 'public/fonts/FangYuan-VF.ttf'   # 10-26：台式机换成修复版（STAT 删了一条越界记录，Windows 才加载得了），Mac 不动


def fp_of(jobs, e, machine=None):
    """这台机器该对的包指纹：台式机的包换了修复版方圆体，指纹另算（指纹_win），其余文件两边一样"""
    v = jobs['入口'][e]
    return v.get('指纹_win', v['指纹']) if (machine or MACHINE) == 'win' else v['指纹']


def fingerprint(entry_dir, cache, override=None):
    """包的指纹：所有文件的相对路径 + 内容哈希，合成一个。拷过去以后两边算出来一样 = 同一份代码和素材。
    override = {相对路径: sha256}：算「换了某个文件以后」的指纹（台式机换字体用）"""
    h = hashlib.sha256()
    n = size = 0
    for d, ds, fs in os.walk(entry_dir):
        ds.sort()
        for f in sorted(fs):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, entry_dir).replace('\\', '/')
            if rel.startswith(SKIP):
                continue
            h.update(f'{rel}\0{(override or {}).get(rel) or sha256(p, cache)}\n'.encode())
            n += 1
            size += os.path.getsize(p)
    return dict(指纹=h.hexdigest()[:20], 文件数=n, 字节=size)


_comps = {}


def compositions(entry_dir):
    if entry_dir in _comps:
        return _comps[entry_dir]
    rc, out, err = run(cli('compositions', entry_dir))
    d = {}
    for line in out.splitlines():
        m = re.match(r'^(\S+)\s+\d+\s+\d+x\d+\s+(\d+)\s+\(', line)
        if m:
            d[m.group(1)] = int(m.group(2))
    if not d:
        sys.exit(f'读不出 {entry_dir} 的合成：\n{err[-1500:]}')
    _comps[entry_dir] = d
    return d


def load_jobs(path=None):
    p = path or JOBS
    if not os.path.exists(p):
        sys.exit(f'没有任务单：{p}')
    return json.load(open(p, encoding='utf-8'))


def browser_args(a):
    """浏览器：--browser / REMOTION_BROWSER 指定可执行文件；NAHIDA_CHROME_MODE=chrome-for-testing 换成完整版 Chrome（10-26：Windows 上的
    headless shell 不认方圆体的圆角轴 BEVL，字变成方头）"""
    b = getattr(a, 'browser', None) or os.environ.get('REMOTION_BROWSER')
    m = getattr(a, 'chrome_mode', None) or os.environ.get('NAHIDA_CHROME_MODE')
    if not m and os.path.exists(JOBS):   # 任务单里按机器写了浏览器（plan --win-chrome-mode）就照它
        m = json.load(open(JOBS, encoding='utf-8'))['规格'].get('浏览器', {}).get(MACHINE)
    return ([f'--browser-executable={b}'] if b else []) + ([f'--chrome-mode={m}'] if m else [])


# ───────── plan（Mac）─────────

# 对照帧：字多的、点阵 / 针打字的、带模糊滤镜的各挑一两帧（跨平台最容易不一样的地方）
STILLS = {
    'C5-Credits': [900, 9000], 'C6-End': [600], 'E1-Ending': [700, 3000],
    'V5-item-xukong': [150, 400], 'W5-item-xukong': [100],
    'X16-Sta-10-Chongqing': [300], 'X16-Bz-06-Shilihua': [300],
    'A3-Letters-2': [300], 'A4-Chorus-A': [1200], 'A1-Switch7': [400], 'H2-Hop-14-Boat': [400], 'G1-Guests': [430],
    # 开场前：第 7 段拿 Mac 渲的 parts_hd/seg7.mp4 抽帧比；第 8、9 段是 rebuild_preshow.py 核对的三帧（470 / 508 / 520.5 秒，520.5 秒登车计数应为 00239），台式机先出了看
    'P-Preshow-7': [600, 2400], 'P-Preshow-8': [2520, 4800], 'P-Preshow-9': [270],
}


def plan_path():
    """片序表（唯一来源）：环境变量 NAHIDA_PLAN，没有就按相对位置找 <工作区目录>/旅叶知微_正片/01_片序.json"""
    return os.environ.get('NAHIDA_PLAN') or os.path.join(os.path.dirname(os.path.dirname(MAC_ROOT)), '旅叶知微_正片', '01_片序.json')


def cmd_plan(a):
    plan = json.load(open(plan_path(), encoding='utf-8'))
    segs = []
    for s in [] if a.only_add else plan['段']:   # --only-add：只渲 --add 列的（开场前那种片序以外的单独任务单）
        if s['类型'] != '包装':
            continue
        c = 'A1-Switch7' if s['合成'] == 'A1-Switch' else s['合成']   # 02 验收的是 A1-Switch7（片序里写的是旧 id），和总装一致
        segs.append((s['段号'], s['入口'], c))
    for s in [] if a.only_add else plan['段']:   # 10-26：嘉宾口播 G1-Guests 是「节目」，源_高清 指向 full1080/pkg/<合成>.mp4，要带声音另渲（不加 --muted、不切块）
        m = re.search(r'out/v3x/full1080/pkg/([^/]+)\.mp4$', s.get('源_高清') or '')
        if s['类型'] == '节目' and m:
            e = next((x for x in sorted(os.listdir(BUNDLES)) if x != 'root' and m.group(1) in compositions(f'{BUNDLES}/{x}')), None)
            if not e:
                sys.exit(f'哪个包里都没有 {m.group(1)}（第 {s["段号"]} 段的 源_高清），先打包它的入口')
            segs.append((s['段号'], e, m.group(1) + '/声音'))
    for extra in a.add or []:   # 片序以外还要渲的：入口/合成[/声音]
        e, c, *flag = extra.split('/')
        segs.append(('附加', e, c + ('/声音' if flag else '')))
    entries = sorted({e for _, e, _ in segs})
    stale = stale_files(entries)   # 10-26：嘉宾口播 15:48 打包后又改了字幕和转场，差点用旧包渲了 4K
    if stale and not a.allow_stale:
        for e, fs in stale.items():
            say(f'✗ {e} 的包比源码旧（打包后改过 {len(fs)} 个文件）：' + '、'.join(fs[:6]) + ('……' if len(fs) > 6 else ''))
        sys.exit('先重新打包这些入口（dist_render.py bundle 入口……）；确定这些改动不影响画面就加 --allow-stale')
    cache = load_cache()
    info, frames = {}, {}
    for e in entries:
        d = f'{BUNDLES}/{e}'
        if not os.path.isdir(d):
            sys.exit(f'没有包：{d}（先打包：npx remotion bundle src/v3x/{e}/index.ts --out-dir={d}）')
        say('核对包', e)
        info[e] = {**fingerprint(d, cache), '打包时间': time.strftime('%m-%d %H:%M', time.localtime(max(
            os.path.getmtime(os.path.join(x, f)) for x, _, fs in os.walk(d) for f in fs)))}
        if a.win_font and os.path.exists(f'{d}/{FONT_REL}'):
            info[e]['指纹_win'] = fingerprint(d, cache, {FONT_REL: sha256(a.win_font)})['指纹']
        frames[e] = compositions(d)
    save_cache(cache)
    hold = set(a.hold.split(',')) if a.hold else set()
    win = None if a.win == 'all' else set(a.win.split(','))
    mac = set(a.mac.split(',')) if a.mac else set()
    ref = set(a.ref.split(',')) if a.ref else set()
    jobs = []
    for no, e, c in segs:
        audio = c.endswith('/声音')
        c = c.removesuffix('/声音')
        if c not in frames[e]:
            sys.exit(f'{e} 的包里没有合成 {c}（包是旧的？先重新打包）')
        n = frames[e][c]
        who = 'mac' if c in mac or (win is not None and c not in win) else 'win'
        if e in hold:   # 入口还没定稿：包先带着（给 stills / bench 用），段先不渲
            who = '暂缓'
        if c in ref:   # 只出对照帧、谁都不渲（开场前第 7 段：Mac 那边用现成的 seg7.mp4 抽帧来比）
            who = '对照'
        k = a.chunk
        blocks = [[i, min(i + k, n) - 1] for i in range(0, n, k)] if n > k * 1.25 and not audio else [[0, n - 1]]   # 带声音的不切块（AAC 拼接处会有缝）
        gl = '' if c.startswith('P-Preshow') else 'angle'   # 开场前照 rebuild_preshow.py 用默认 gl，不加 --gl=angle
        jobs.append(dict(段号=no, 入口=e, 合成=c, 帧数=n, gl=gl, 声音=audio, 机器=who, 块=blocks))
    out = dict(
        说明='正片终渲任务单（dist_render.py plan 生成，别手改；要改分工就重跑 plan）',
        生成=time.strftime('%Y-%m-%d %H:%M'), 片序=os.path.basename(plan_path()), 片序更新=plan.get('更新'),
        规格=dict(宽=1920, 高=1080, fps=60, 编码='h264', crf=18, scale=a.scale, **({'浏览器': {'win': a.win_chrome_mode}} if a.win_chrome_mode else {}),
                **({'台式机字体': {'替换': FONT_REL, '来源': os.path.abspath(a.win_font), 'sha256': sha256(a.win_font)}} if a.win_font else {})),
        入口=info, 任务=jobs,
        对照帧=[dict(入口=j['入口'], 合成=j['合成'], 帧=STILLS[j['合成']]) for j in jobs if j['合成'] in STILLS],
    )
    os.makedirs(os.path.dirname(JOBS), exist_ok=True)
    json.dump(out, open(JOBS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tot = {m: sum(j['帧数'] for j in jobs if j['机器'] == m) for m in ('mac', 'win', '暂缓')}
    say(f'任务单 → {JOBS}')
    say(f'{len(jobs)} 段：台式机 {tot["win"]} 帧（{sum(j["机器"] == "win" for j in jobs)} 段），Mac {tot["mac"]} 帧，暂缓 {tot["暂缓"]} 帧'
        + (f'（{", ".join(sorted(hold))} 没定稿）' if hold else ''))
    for j in sorted(jobs, key=lambda j: -j['帧数'])[:6]:
        say(f'  {j["合成"]:24s} {j["帧数"]:6d} 帧  {len(j["块"])} 块  → {j["机器"]}')


# ───────── bundle（Mac）─────────

def cmd_bundle(a):
    """重新打包：先打到 <入口>.new，成功了再换掉旧包（打失败不会把能用的旧包弄没）。root 入口 = src/index.ts，其余 = src/v3x/<入口>/index.ts"""
    for e in a.entries:
        src = 'src/index.ts' if e == 'root' else f'src/v3x/{e}/index.ts'
        dst, new = f'{BUNDLES}/{e}', f'{BUNDLES}/{e}.new'
        if os.path.exists(new):
            shutil.rmtree(new)
        t = time.time()
        rc, out, err = run(cli('bundle', src, f'--out-dir={new}'), low=True, cwd=ROOT)
        if rc != 0 or not os.path.exists(f'{new}/index.html'):
            sys.exit(f'{e} 打包失败：\n{(out + err)[-1500:]}')
        for sk in SKIP:   # 10-26：包里的音效副本画面用不到，每个包 822 MB，Mac 硬盘紧，打完就删
            shutil.rmtree(f'{new}/{sk}', ignore_errors=True)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        os.rename(new, dst)
        say(f'✓ {e} 打好了（{time.time() - t:.0f}s）→ {dst}')


ENTRIES = ('anchor', 'credits', 'ending', 'guest', 'paper', 'screen', 'transit', 'root')


def stale_files(entries):
    """打包之后改过的源码 / 素材。源码按包里 source map 记的实际引用来查（10-26：transit 引用了 screen/Sta.tsx，
    只看入口自己目录的老办法没拦住）；素材查 public/（除了 sfx 和 _旧），宁可多报不漏报"""
    import glob
    out = {}
    pub = [os.path.join(d, f) for d, _, ff in os.walk(os.path.join(ROOT, 'public')) for f in ff
           if '/v3x/sfx/' not in os.path.join(d, f) and '/_旧' not in d and not f.endswith('.md')]
    for e in entries:
        idx = f'{BUNDLES}/{e}/index.html'
        if not os.path.exists(idx):
            continue
        t = os.path.getmtime(idx)
        srcs = set()
        for m in glob.glob(f'{BUNDLES}/{e}/*.map'):
            try:
                srcs |= {x for x in json.load(open(m, encoding='utf-8')).get('sources', []) if 'node_modules' not in x}
            except (OSError, ValueError):
                pass
        fs = []
        for x in sorted(srcs):
            p = os.path.normpath(os.path.join(ROOT, x.split('://')[-1].lstrip('/') if '://' in x else x))
            if os.path.exists(p) and os.path.getmtime(p) > t:
                fs.append(os.path.relpath(p, ROOT))
        if not srcs:   # 没有 source map：退回按目录查
            for r in [f'src/v3x/{e}', 'src/v3x/_shared', 'src/v3x/svg', 'src/fonts.ts', 'src/theme.ts']:
                q = os.path.join(ROOT, r)
                items = [q] if os.path.isfile(q) else [os.path.join(d, f) for d, _, ff in os.walk(q) for f in ff] if os.path.isdir(q) else []
                fs += [os.path.relpath(x, ROOT) for x in items if os.path.getmtime(x) > t]
        others = tuple(f'/public/v3x/{o}/' for o in ENTRIES if o != e)   # 别的入口专属的素材目录不算（比如 guest 的配音不会进 anchor）
        fs += [os.path.relpath(x, ROOT) for x in pub if os.path.getmtime(x) > t and not any(o in x for o in others)]
        if fs:
            out[e] = fs
    return out


# ───────── pack（Mac）─────────

def clone_tree(src, dst):
    """APFS 克隆（cp -c）：不占额外空间，之后原包重打也不影响这份"""
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if sys.platform == 'darwin' and subprocess.run(['cp', '-cR', src, dst]).returncode == 0:
        return
    shutil.copytree(src, dst)


def cmd_pack(a):
    jobs = load_jobs()
    box = a.outbox or f'{WORKDIR}/outbox'
    os.makedirs(box, exist_ok=True)
    need = sorted(jobs['入口'])
    for e in need:
        say('放包', e)
        clone_tree(f'{BUNDLES}/{e}', f'{box}/bundle/{e}')
        for sk in SKIP:
            shutil.rmtree(f'{box}/bundle/{e}/{sk}', ignore_errors=True)
        wf = jobs['规格'].get('台式机字体')
        if wf and os.path.exists(f'{box}/bundle/{e}/{wf["替换"]}'):
            os.remove(f'{box}/bundle/{e}/{wf["替换"]}')
            shutil.copy2(wf['来源'], f'{box}/bundle/{e}/{wf["替换"]}')
    import glob   # 10-26：开场前单独一份任务单只用 root；只删所有任务单（jobs*.json）都用不到的包，别把 1080 / 4K 正在用的删了
    keep = set(need).union(*(json.load(open(f, encoding='utf-8'))['入口'] for f in glob.glob(f'{os.path.dirname(JOBS)}/jobs*.json')))
    for old in os.listdir(f'{box}/bundle') if os.path.isdir(f'{box}/bundle') else []:
        if old not in keep:
            shutil.rmtree(f'{box}/bundle/{old}')
    os.makedirs(f'{box}/env', exist_ok=True)
    for f in ('package.json', 'package-lock.json'):
        shutil.copy2(f'{ROOT}/{f}', f'{box}/env/{f}')
    os.makedirs(f'{box}/tools', exist_ok=True)
    for f in ('dist_render.py', 'lan_channel.py'):
        shutil.copy2(f'{HERE}/{f}', f'{box}/tools/{f}')
    shutil.copy2(JOBS, f'{box}/{os.path.basename(JOBS)}')   # 1080 / 4K / 开场前各一份任务单，按原名放，别互相覆盖
    fonts = os.path.expanduser('<本地字体目录>')
    os.makedirs(f'{box}/fonts', exist_ok=True)
    for f in os.listdir(fonts):
        if f.startswith('fusion-pixel-') or f.startswith('Ndot'):
            shutil.copy2(f'{fonts}/{f}', f'{box}/fonts/{f}')
    hand = os.path.join(os.path.dirname(MAC_ROOT), '06_总装', '最终渲染_交接')
    if os.path.isdir(hand):
        dst = f'{box}/docs'
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(hand, dst, ignore=shutil.ignore_patterns('_*', '.*'))
        shutil.copy2(f'{hand}/01_交接说明_给台式机Codex.md', f'{box}/README_CODEX.md')   # 英文名的一份：台式机第一步直接下它
    ref = f'{WORKDIR}/stills_mac'
    if os.path.isdir(ref):
        if os.path.exists(f'{box}/ref_stills_mac'):
            shutil.rmtree(f'{box}/ref_stills_mac')
        shutil.copytree(ref, f'{box}/ref_stills_mac')
    tot = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(box) for f in fs)
    say(f'outbox 好了：{box}（{tot / 2**30:.2f} GiB，包 {", ".join(need)}）')


# ───────── doctor（两边）─────────

def mem_bytes():
    try:
        if WIN:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [('l', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong), ('avail', ctypes.c_ulonglong),
                            ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong),
                            ('ae', ctypes.c_ulonglong)]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total
        if sys.platform == 'darwin':
            return int(subprocess.run(['sysctl', '-n', 'hw.memsize'], capture_output=True, text=True).stdout)
        return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
    except Exception:
        return 0


def hw_names():
    """CPU 和显卡的型号（Windows 用 PowerShell 查，Mac 用 sysctl / system_profiler）"""
    try:
        if WIN:
            q = '(Get-CimInstance Win32_Processor).Name; (Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + \' / \' + $_.DriverVersion })'
            r = subprocess.run(['powershell', '-NoProfile', '-Command', q], capture_output=True, timeout=60)
            return [l.strip() for l in r.stdout.decode('utf-8', 'replace').splitlines() if l.strip()]
        if sys.platform == 'darwin':
            cpu = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True).stdout.strip()
            return [cpu]
    except Exception as e:
        return [f'查不到：{e}']
    return []


def font_dirs():
    if WIN:
        return [os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts')]
    if sys.platform == 'darwin':
        return [os.path.expanduser('<本地字体目录>'), '/Library/Fonts']
    return [os.path.expanduser('~/.local/share/fonts'), '/usr/share/fonts']


def cmd_doctor(a):
    r = dict(机器=MACHINE, 系统=platform.platform(), CPU=platform.processor() or platform.machine(), 核数=os.cpu_count(),
             内存GiB=round(mem_bytes() / 2**30, 1), HOME=ROOT, 时间=now())
    rc, out, _ = run([node(), '-v'])
    r['node'] = out.strip() if rc == 0 else '没装 Node'
    try:
        r['remotion'] = json.load(open(f'{ENV}/node_modules/@remotion/cli/package.json', encoding='utf-8'))['version']
    except OSError:
        r['remotion'] = f'没装（先在 {ENV} 下 npm ci）'
    comp = 'compositor-win32-x64-msvc' if WIN else ('compositor-darwin-arm64' if sys.platform == 'darwin' else 'compositor-linux-x64-gnu')
    r['compositor'] = os.path.isdir(f'{ENV}/node_modules/@remotion/{comp}')
    ver = f'{ENV}/node_modules/.remotion/chrome-headless-shell/VERSION'
    r['浏览器'] = (getattr(a, 'browser', None) or os.environ.get('REMOTION_BROWSER')
                or (open(ver).read().strip() if os.path.exists(ver) else '还没下（第一次渲染会自动下；下不动见交接说明）'))
    r['ffprobe'] = shutil.which('ffprobe') or 'Remotion 自带'
    r['ffmpeg'] = shutil.which('ffmpeg') or 'Remotion 自带'
    have = []
    for d in font_dirs():
        if os.path.isdir(d):
            have += [f for f in os.listdir(d) if f.lower().startswith('fusion-pixel')]
    need = ['fusion-pixel-8px-monospaced-zh_hans.ttf', 'fusion-pixel-10px-monospaced-zh_hans.ttf', 'fusion-pixel-12px-monospaced-zh_hans.ttf']
    r['像素字体'] = {f: f in [h.lower() for h in have] for f in need}
    du = shutil.disk_usage(ROOT)
    r['磁盘剩余GiB'] = round(du.free / 2**30, 1)
    r['显卡'] = hw_names()
    if r['remotion'][0].isdigit():   # chrome://gpu 在 headless shell 里常打不开（Mac 上就打不开），打不开就看 bench 里 angle 和默认的快慢
        rc, out, err = run(cli('gpu', '--gl=angle', *browser_args(a)), low=True)
        r['GPU（--gl=angle）'] = [l.strip() for l in out.splitlines() if ':' in l][:24] if rc == 0 else '读不到 chrome://gpu（正常，看 bench）'
    os.makedirs(WORKDIR, exist_ok=True)
    json.dump(r, open(f'{WORKDIR}/doctor.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in r.items():
        print(f'{k}: {v}')
    bad = [k for k, ok in [('Node', r['node'].startswith('v')), ('Remotion', r['remotion'][0].isdigit()), ('compositor', r['compositor']),
                           ('像素字体', all(r['像素字体'].values()))] if not ok]
    print('\n' + ('环境齐了' if not bad else '还缺：' + '、'.join(bad)))


# ───────── verify（两边）─────────

def cmd_verify(a):
    jobs = load_jobs()
    cache = load_cache()
    mine = {j['入口'] for j in jobs['任务'] if a.all or j['机器'] == MACHINE}
    ok = True
    for e in sorted(mine):
        d = f'{BUNDLES}/{e}'
        if not os.path.isdir(d):
            say(f'✗ {e}：没有包 {d}')
            ok = False
            continue
        fp = fingerprint(d, cache)
        want = fp_of(jobs, e)
        same = fp['指纹'] == want
        say(f'{"✓" if same else "✗"} {e}：指纹 {fp["指纹"]}（任务单 {want}），{fp["文件数"]} 个文件')
        ok &= same
        if same and not a.quick:
            comps = compositions(d)
            for j in jobs['任务']:
                if j['入口'] == e and comps.get(j['合成']) != j['帧数']:
                    say(f'  ✗ {j["合成"]} 帧数 {comps.get(j["合成"])}，任务单 {j["帧数"]}')
                    ok = False
    save_cache(cache)
    say('全部对得上' if ok else '有对不上的：别渲，先把包重新拷一遍（或让 Mac 那边重出任务单）')
    sys.exit(0 if ok else 1)


# ───────── stills（两边）─────────

def cmd_stills(a):
    jobs = load_jobs()
    out = a.out or (f'{WORKDIR}/stills_{MACHINE}' if IN_PROJECT else f'{WORKDIR}/stills')
    os.makedirs(out, exist_ok=True)
    gl = {j['合成']: j['gl'] for j in jobs['任务']}
    for s in jobs['对照帧']:
        if a.only and s['入口'] not in a.only.split(',') and s['合成'] not in a.only.split(','):
            continue
        for f in s['帧']:
            p = f'{out}/{s["合成"]}_f{f:05d}.png'
            if os.path.exists(p) and not a.force:
                continue
            t = time.time()
            g = gl.get(s['合成'], 'angle')
            rc, o, err = run(cli('still', f'{BUNDLES}/{s["入口"]}', s['合成'], p, f'--frame={f}', *([f'--gl={g}'] if g else []),
                                 '--log=error', '--timeout=120000', *browser_args(a)), low=True)
            say(('✓' if rc == 0 else '✗'), os.path.basename(p), f'{time.time() - t:.1f}s', '' if rc == 0 else err[-600:])
    say('静帧 →', out)


# ───────── render / bench（两边）─────────

SCALE = 1   # cmd_render 按任务单的 scale 设


def unit_path(job, blk):
    c = job['合成']
    if len(job['块']) == 1:
        return f'{OUT}/{c}.mp4'
    sub = c if SCALE == 1 else f'{c}@{SCALE:g}x'   # 10-26：1080 和 4K 的分块原来同名同目录，4K 会把 1080 的分块当成渲好的拼进去
    return f'{WORKDIR}/parts/{sub}/{c}__{blk[0]:05d}-{blk[1]:05d}.mp4'


def render_cmd(job, blk, out, a, spec, gl=None, conc=None):
    cmd = cli('render', f'{BUNDLES}/{job["入口"]}', job['合成'], out, f'--concurrency={conc or a.conc}', f'--crf={spec["crf"]}',
              '--log=error', '--timeout=120000', '--overwrite')
    if not job.get('声音'):
        cmd.append('--muted')
    if len(job['块']) > 1 or blk != [0, job['帧数'] - 1]:
        cmd.append(f'--frames={blk[0]}-{blk[1]}')
    g = job['gl'] if gl is None else gl
    if g:
        cmd.append(f'--gl={g}')
    if spec.get('scale', 1) != 1:
        cmd.append(f'--scale={spec["scale"]}')
    if getattr(a, 'video_cache_mb', 0):   # 10-26：4K 片尾吃内存，视频帧缓存默认很大、每个进程各算各的，限一下
        cmd.append(f'--offthreadvideo-cache-size-in-bytes={a.video_cache_mb * 1024 * 1024}')
    return cmd + browser_args(a)


def marker(path):
    return path + '.json'


def done(path, n, fp):
    """渲好了没有：文件在、帧数对、标记里记的包指纹和任务单一样"""
    if not os.path.exists(path) or not os.path.exists(marker(path)):
        return False
    try:
        m = json.load(open(marker(path), encoding='utf-8'))
    except ValueError:
        return False
    return m.get('帧数') == n and m.get('包指纹') == fp and m.get('字节') == os.path.getsize(path)


def write_marker(path, n, fp, **kw):
    json.dump(dict(帧数=n, 包指纹=fp, 字节=os.path.getsize(path), sha256=sha256(path), 机器=MACHINE, 时间=now(), **kw),
              open(marker(path), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def notify(text):
    """设了 NAHIDA_LAN / NAHIDA_TOKEN（局域网通道）就顺手把进度留言给 Mac；连不上不影响渲染"""
    s, t = os.environ.get('NAHIDA_LAN'), os.environ.get('NAHIDA_TOKEN')
    if not (s and t):
        return
    try:
        import urllib.request
        body = json.dumps({'from': f'{MACHINE} 渲染进度', 'text': text}, ensure_ascii=False).encode()
        urllib.request.urlopen(urllib.request.Request(s.rstrip('/') + '/msg', data=body, method='POST',
                                                      headers={'X-Token': t, 'Content-Type': 'application/json'}), timeout=10)
    except Exception:
        pass


def log(rec):
    os.makedirs(WORKDIR, exist_ok=True)
    with _lock:
        open(f'{WORKDIR}/render_log.jsonl', 'a', encoding='utf-8').write(json.dumps({**rec, '时间': now()}, ensure_ascii=False) + '\n')


def concat(job, fp):
    """切块的段齐了：按顺序无损拼成一条（-c copy），核帧数；对不上就重新编码拼一次"""
    c, n = job['合成'], job['帧数']
    parts = [unit_path(job, b) for b in job['块']]
    out = f'{OUT}/{c}.mp4'
    lst = f'{WORKDIR}/parts/{c}/list.txt'
    with open(lst, 'w', encoding='utf-8') as f:
        for p in parts:
            f.write("file '" + os.path.abspath(p).replace('\\', '/').replace("'", r"'\''") + "'\n")
    rc, _, err = run([*ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out])
    got = frames_of(out) if rc == 0 else 0
    dur = float(probe(out).get('format', {}).get('duration', 0)) if got else 0
    if got != n or abs(dur - n / 60) > 0.1:
        say(f'  {c}：直接拼出 {got} 帧 / {dur:.2f} 秒（应为 {n} 帧），改成重新编码拼')
        rc, _, err = run([*ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c:v', 'libx264', '-crf', '16',
                          '-preset', 'medium', '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', out], low=True)
        got = frames_of(out) if rc == 0 else 0
    ok = got == n
    if ok:
        write_marker(out, n, fp, 块=len(parts))
    say(f'{"✓" if ok else "✗"} {c} 拼好 {got}/{n} 帧' + ('' if ok else f'：{err[-400:]}'))
    log(dict(stage='concat', comp=c, frames=n, got=got, ok=ok))
    return ok


def cmd_render(a):
    global OUT, SCALE
    if a.out:   # 试渲 / 4K 小样单独放，别覆盖总装用的 full1080/pkg
        OUT = os.path.abspath(a.out)
    jobs = load_jobs()
    spec = jobs['规格']
    SCALE = spec.get('scale', 1)
    who = a.take or a.machine or MACHINE   # --take win：在 Mac 上接手分给台式机的段（10-26 夜用户改成全部 Mac 渲）
    mine = [j for j in jobs['任务'] if j['机器'] == who and (not a.only or j['合成'] in a.only.split(','))]
    if not mine:
        sys.exit(f'任务单里没有分给 {who} 的段')
    fps = {e: fp_of(jobs, e, a.machine or MACHINE) for e in jobs['入口']}   # 指纹按真正在渲的这台（字体版本跟机器走）
    if not a.no_verify:
        cache = load_cache()
        for e in sorted({j['入口'] for j in mine}):
            fp = fingerprint(f'{BUNDLES}/{e}', cache)['指纹']
            if fp != fps[e]:
                sys.exit(f'包 {e} 的指纹 {fp} 和任务单 {fps[e]} 不一样：代码版本对不上，先停下问 Mac 那边')
        save_cache(cache)
    os.makedirs(OUT, exist_ok=True)
    open(PIDFILE, 'w').write(str(os.getpid()))
    units = [(j, b) for j in mine for b in j['块']]
    units.sort(key=lambda u: -(u[1][1] - u[1][0]))   # 大块先渲，几个进程最后一起收尾
    total = sum(b[1] - b[0] + 1 for _, b in units)
    say(f'{who}：{len(mine)} 段、{len(units)} 块、共 {total} 帧；{a.workers} 个进程 × {a.conc} 个标签页')
    t0 = time.time()
    finished = [0]
    failed = []

    def one(u):
        if STOP.is_set():
            return
        j, b = u
        n = b[1] - b[0] + 1
        p = unit_path(j, b)
        fp = fps[j['入口']]
        if done(p, n, fp) or (len(j['块']) > 1 and done(f'{OUT}/{j["合成"]}.mp4', j['帧数'], fp)):
            with _lock:
                finished[0] += n
            return
        os.makedirs(os.path.dirname(p), exist_ok=True)
        t = time.time()
        rc, _, err = run(render_cmd(j, b, p, a, spec), low=True)
        got = frames_of(p) if rc == 0 else 0
        dt = time.time() - t
        ok = got == n
        if ok:
            write_marker(p, n, fp, 渲染秒=round(dt, 1))
        else:
            failed.append(f'{j["合成"]} {b[0]}-{b[1]}')
        with _lock:
            finished[0] += n
            el = time.time() - t0
        say(f'{"✓" if ok else "✗"} {j["合成"]} {b[0]}-{b[1]}：{got}/{n} 帧，{dt:.0f}s（{n / dt:.1f} 帧/秒）'
            f'  总进度 {finished[0]}/{total}（{finished[0] / total:.0%}，已用 {el / 60:.1f} 分）' + ('' if ok else f'\n  {err[-600:]}'))
        log(dict(stage='render', comp=j['合成'], block=b, frames=n, got=got, secs=round(dt, 1), fps=round(n / dt, 2), ok=ok,
                 err='' if ok else err[-600:]))
        if not ok or finished[0] == total or len(failed) == 0 and n >= 1000:
            notify(f'{"✓" if ok else "✗ 失败"} {j["合成"]} {b[0]}-{b[1]}（{n / dt:.1f} 帧/秒），总进度 {finished[0] / total:.0%}，已用 {el / 60:.0f} 分'
                   + ('' if ok else f'：{err[-300:]}'))

    ex = ThreadPoolExecutor(a.workers)
    try:
        futs = [ex.submit(one, u) for u in units]
        while not all(f.done() for f in futs):   # 带超时地等：Windows 上不带超时的等待按 Ctrl+C 没反应
            wait(futs, timeout=1.0)
        for f in futs:
            f.result()
    except KeyboardInterrupt:
        say('收到 Ctrl+C，停掉正在渲的进程……（已经渲好的块都留着，重跑 render 接着渲）')
        STOP.set()
        ex.shutdown(wait=False, cancel_futures=True)
        kill_children()
        raise
    ex.shutdown()
    for j in mine:
        if len(j['块']) > 1 and not done(f'{OUT}/{j["合成"]}.mp4', j['帧数'], fps[j['入口']]):
            if all(done(unit_path(j, b), b[1] - b[0] + 1, fps[j['入口']]) for b in j['块']):
                concat(j, fps[j['入口']])
    bad = [j['合成'] for j in mine if not done(f'{OUT}/{j["合成"]}.mp4', j['帧数'], fps[j['入口']])]
    el = (time.time() - t0) / 60
    report = dict(机器=who, 完成=len(mine) - len(bad), 共=len(mine), 没好=bad, 用时分钟=round(el, 1), 时间=now(),
                  成片={j['合成']: json.load(open(marker(f'{OUT}/{j["合成"]}.mp4'), encoding='utf-8'))
                      for j in mine if j['合成'] not in bad})
    json.dump(report, open(f'{WORKDIR}/report_{who}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try:
        os.remove(PIDFILE)
    except OSError:
        pass
    say(f'完成 {len(mine) - len(bad)}/{len(mine)} 段，用时 {el:.1f} 分钟' + (f'；没好：{"、".join(bad)}（重跑 render 会只补这些）' if bad else ''))
    notify(f'render 结束：完成 {len(mine) - len(bad)}/{len(mine)} 段，用时 {el:.1f} 分钟' + (f'；没好：{"、".join(bad)}' if bad else '，可以交件了'))
    sys.exit(1 if bad else 0)


def cmd_bench(a):
    """台式机测速：每段渲 240 帧，看哪种渲染器快、几个进程合适。结果 bench.json"""
    jobs = load_jobs()
    spec = jobs['规格']
    by = {j['合成']: j for j in jobs['任务']}
    picks = [('C5-Credits', 3000), ('E1-Ending', 1000), ('V5-item-xukong', 0), ('A4-Chorus-A', 600)]
    out = f'{WORKDIR}/bench'
    os.makedirs(out, exist_ok=True)
    res = []

    def go(c, s, gl, conc, tag):
        j = by[c]
        b = [s, min(s + 239, j['帧数'] - 1)]
        p = f'{out}/{c}_{tag}.mp4'
        t = time.time()
        rc, _, err = run(render_cmd(j, b, p, a, spec, gl=gl, conc=conc), low=True)
        dt = time.time() - t
        r = dict(合成=c, gl=gl or '默认', 标签页=conc, 帧=b[1] - b[0] + 1, 秒=round(dt, 1), 帧每秒=round((b[1] - b[0] + 1) / dt, 2),
                 ok=rc == 0, err='' if rc == 0 else err[-300:], 组=tag)
        say(r)
        return r
    for c, s in picks:
        if c in by:
            res.append(go(c, s, 'angle', a.conc, f'angle_c{a.conc}'))
            res.append(go(c, s, '', a.conc, f'default_c{a.conc}'))
    if 'C5-Credits' in by:   # 两个、三个进程同时渲片尾不同的帧段，看总吞吐
        for w in (2, 3):
            t = time.time()
            with ThreadPoolExecutor(w) as ex:
                rs = list(ex.map(lambda k: go('C5-Credits', 3000 + 2000 * k, 'angle', a.conc, f'par{w}_{k}'), range(w)))
            dt = time.time() - t
            res.append(dict(合成='C5-Credits', 组=f'{w} 个进程并行', 总帧每秒=round(sum(r['帧'] for r in rs) / dt, 2), 秒=round(dt, 1)))
            say(res[-1])
    json.dump(dict(机器=MACHINE, 时间=now(), 结果=res), open(f'{WORKDIR}/bench.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    say('测速 →', f'{WORKDIR}/bench.json')


def sampler(stop, out):
    """每 2 秒记一次 CPU、显卡占用和内存（Windows：GetSystemTimes + nvidia-smi + GlobalMemoryStatusEx）"""
    def cpu_times():
        if WIN:
            import ctypes
            i, k, u = (ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong())
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
            return i.value, k.value + u.value
        return None
    prev = cpu_times()
    nv = shutil.which('nvidia-smi')
    while not stop.is_set():
        stop.wait(2)
        rec = {}
        cur = cpu_times()
        if cur and prev and cur[1] > prev[1]:
            rec['cpu'] = round(100 * (1 - (cur[0] - prev[0]) / (cur[1] - prev[1])), 1)
        prev = cur
        if nv:
            r = subprocess.run([nv, '--query-gpu=utilization.gpu,memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True)
            try:
                g, m = r.stdout.strip().splitlines()[0].split(',')
                rec['gpu'], rec['显存MiB'] = float(g), float(m)
            except (ValueError, IndexError):
                pass
        out.append(rec)


def cmd_tune(a):
    """调优：几个进程 × 每个几个标签页，各种组合都渲同样多的片尾帧（每个进程各渲一段不同的），看总吞吐和 CPU / 显卡占用。结果 tune.json"""
    jobs = load_jobs()
    spec = jobs['规格']
    j = next(x for x in jobs['任务'] if x['合成'] == a.comp)
    out = f'{WORKDIR}/tune'
    os.makedirs(out, exist_ok=True)
    res = []
    for g in a.grid.split(','):
        w, c, *rest = re.split('[x:]', g)
        w, c = int(w), int(c)
        preset = rest[0] if rest else ''
        stop, samples = threading.Event(), []
        th = threading.Thread(target=sampler, args=(stop, samples), daemon=True)
        th.start()
        t = time.time()

        def go(k):
            s0 = a.start + k * (a.frames + 120)
            b = [s0, min(s0 + a.frames - 1, j['帧数'] - 1)]
            cmd = render_cmd(j, b, f'{out}/{g.replace(":", "_")}_{k}.mp4', a, spec, conc=c)
            if preset:
                cmd.append(f'--x264-preset={preset}')
            rc, _, err = run(cmd, low=True)
            return b[1] - b[0] + 1 if rc == 0 else 0
        with ThreadPoolExecutor(w) as ex:
            got = list(ex.map(go, range(w)))
        dt = time.time() - t
        stop.set(); th.join()
        avg = lambda k: round(sum(x[k] for x in samples if k in x) / max(1, sum(k in x for x in samples)), 1)
        r = dict(组合=g, 进程=w, 标签页=c, 编码预设=preset or '默认', 帧=sum(got), 秒=round(dt, 1), 总帧每秒=round(sum(got) / dt, 2),
                 CPU均值=avg('cpu'), GPU均值=avg('gpu'), 显存峰值MiB=max((x.get('显存MiB', 0) for x in samples), default=0),
                 失败=got.count(0))
        res.append(r)
        say(r)
    best = max((r for r in res if not r['失败']), key=lambda r: r['总帧每秒'], default=None)
    json.dump(dict(机器=MACHINE, 合成=a.comp, 时间=now(), 结果=res, 最快=best), open(f'{WORKDIR}/tune.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    say('最快：', best)
    say('结果 →', f'{WORKDIR}/tune.json')


# ───────── stop（两边）─────────

def tree(pid):
    """pid 下面所有子孙进程（按父子关系找，不按命令行里的字找：那样会把发命令的 shell 自己也算进去）"""
    r = subprocess.run(['ps', '-A', '-o', 'pid=,ppid='], capture_output=True, text=True).stdout.split()
    kids = {}
    for p, pp in zip(r[::2], r[1::2]):
        kids.setdefault(int(pp), []).append(int(p))
    out, todo = [], [pid]
    while todo:
        x = todo.pop()
        out.append(x)
        todo += kids.get(x, [])
    return out


def kill_tree(pid):
    if WIN:
        subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True)
        return
    for p in reversed(tree(pid)):
        try:
            os.kill(p, signal.SIGTERM)
        except OSError:
            pass


def kill_children():
    with _lock:
        ps = list(_children)
    for p in ps:
        kill_tree(p.pid)


def cmd_stop(a):
    if not os.path.exists(PIDFILE):
        sys.exit('没有正在跑的 render（没有 render.pid）')
    pid = int(open(PIDFILE).read())
    kill_tree(pid)
    os.remove(PIDFILE)
    say(f'已停（进程 {pid} 和它下面的 Remotion / Chrome）。已经渲好的块都留着，重跑 render 会接着渲没好的')


# ───────── collect / compare（Mac）─────────

def cmd_collect(a):
    global OUT
    if a.dst:
        OUT = os.path.abspath(a.dst)
    jobs = load_jobs()
    src = a.src
    fps = {e: fp_of(jobs, e, 'win') for e in jobs['入口']}
    want = [j for j in jobs['任务'] if j['机器'] == 'win']
    bak = f'{OUT}/_备份_{time.strftime("%m%d_%H%M")}'
    took, bad = [], []
    for j in want:
        c = j['合成']
        p = f'{src}/{c}.mp4'
        if not os.path.exists(p) or not os.path.exists(marker(p)):
            bad.append(f'{c}：没交回')
            continue
        m = json.load(open(marker(p), encoding='utf-8'))
        if m.get('包指纹') != fps[j['入口']]:
            bad.append(f'{c}：包指纹 {m.get("包指纹")} ≠ 任务单 {fps[j["入口"]]}（不是这一版代码渲的）')
            continue
        got = frames_of(p)
        if got != j['帧数'] or os.path.getsize(p) != m['字节'] or (not a.fast and sha256(p) != m['sha256']):
            bad.append(f'{c}：帧数 {got}/{j["帧数"]} 或校验和不对（传坏了？）')
            continue
        v = next(s for s in probe(p).get('streams', []) if s['codec_type'] == 'video')
        if (v['width'], v['height'], v['r_frame_rate']) != (jobs['规格']['宽'] * jobs['规格'].get('scale', 1), jobs['规格']['高'] * jobs['规格'].get('scale', 1), '60/1'):
            bad.append(f'{c}：规格 {v["width"]}x{v["height"]}@{v["r_frame_rate"]} 不对')
            continue
        dst = f'{OUT}/{c}.mp4'
        if a.rename:   # 比如开场前 P-Preshow-8 → seg8：--rename 'P-Preshow-(\d+)=seg\1'
            pat, to = a.rename.split('=', 1)
            dst = f'{OUT}/{re.sub("^" + pat + "$", to, c)}.mp4'
        if os.path.exists(dst) and (os.path.samefile(p, dst) or (os.path.getsize(dst) == os.path.getsize(p) and sha256(dst) == m['sha256'])):
            continue   # 10-26：已经收过的同一份别再动（以前会重新链接并刷新修改时间，总装就认不出已经转好的中间文件，白转一遍）
        if os.path.exists(dst):
            os.makedirs(bak, exist_ok=True)
            shutil.move(dst, f'{bak}/{os.path.basename(dst)}')
        try:
            os.link(p, dst)   # 10-26：硬链接，不复制（Mac 硬盘紧）
        except OSError:
            shutil.copy2(p, dst)
        if not a.rename:
            shutil.copy2(marker(p), marker(dst))
        os.utime(dst)   # 时间改成现在：render_full_1080.py 按「比包新」判断要不要重渲（硬链接时收件夹那份也跟着变，无妨）
        took.append(c)
    say(f'收进 {len(took)}/{len(want)} 段 → {OUT}' + (f'（旧的在 {bak}）' if os.path.isdir(bak) else ''))
    for b in bad:
        say('  ✗', b)
    sys.exit(1 if bad else 0)


def cmd_compare(a):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    A, B = a.mac, a.other
    names = sorted(f for f in os.listdir(A) if f.endswith('.png') and os.path.exists(f'{B}/{f}'))
    rows, tiles = [], []
    for f in names:
        x = np.asarray(Image.open(f'{A}/{f}').convert('RGB')).astype(np.float32)
        y = np.asarray(Image.open(f'{B}/{f}').convert('RGB')).astype(np.float32)
        if x.shape != y.shape:
            rows.append((f, '尺寸不同', '', ''))
            continue
        d = np.abs(x - y).max(2)
        mse = ((x - y) ** 2).mean()
        psnr = 99.0 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
        big = (d > 24).mean() * 100
        rows.append((f, f'{psnr:.1f}', f'{d.max():.0f}', f'{big:.3f}%'))
        # 差异最集中的 480×270 一块，两边并排放大两倍
        ys, xs = np.unravel_index(np.argmax(np.add.reduceat(np.add.reduceat(d, range(0, d.shape[0], 54), 0), range(0, d.shape[1], 96), 1)),
                                  (len(range(0, d.shape[0], 54)), len(range(0, d.shape[1], 96))))
        cy, cx = min(max(ys * 54 - 108, 0), d.shape[0] - 270), min(max(xs * 96 - 192, 0), d.shape[1] - 480)
        ca = Image.fromarray(x[cy:cy + 270, cx:cx + 480].astype(np.uint8)).resize((960, 540), Image.NEAREST)
        cb = Image.fromarray(y[cy:cy + 270, cx:cx + 480].astype(np.uint8)).resize((960, 540), Image.NEAREST)
        t = Image.new('RGB', (1920, 590), (20, 20, 20))
        t.paste(ca, (0, 50)); t.paste(cb, (960, 50))
        dr = ImageDraw.Draw(t)
        try:
            fnt = ImageFont.truetype(f'{MAC_ROOT}/public/fonts/FangYuan-VF.ttf', 28)
        except OSError:
            fnt = None
        dr.text((12, 10), f'{f}   左 Mac / 右 台式机   PSNR {psnr:.1f} dB   差异>24 的像素 {big:.3f}%   位置 ({cx},{cy})', fill=(240, 240, 220), font=fnt)
        tiles.append(t)
    out = a.out or f'{WORKDIR}/compare'
    os.makedirs(out, exist_ok=True)
    for i in range(0, len(tiles), 4):
        g = tiles[i:i + 4]
        sheet = Image.new('RGB', (1920, 590 * len(g)), (20, 20, 20))
        for k, t in enumerate(g):
            sheet.paste(t, (0, 590 * k))
        sheet.save(f'{out}/对照_{i // 4 + 1}.jpg', quality=90)
    with open(f'{out}/对照.md', 'w', encoding='utf-8') as fh:
        fh.write('| 静帧 | PSNR（dB） | 最大差 | 差异>24 的像素 |\n|---|---|---|---|\n')
        for r in rows:
            fh.write('| ' + ' | '.join(r) + ' |\n')
    for r in rows:
        print(*r)
    say('对照 →', out)


def main():
    ap = argparse.ArgumentParser(description='正片终渲：Mac + 台式机分着渲')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan'); p.add_argument('--win', default='all', help='分给台式机的合成（逗号分隔），all = 全部'); p.add_argument('--mac', default='')
    p.add_argument('--chunk', type=int, default=2400, help='长段按多少帧切一块'); p.add_argument('--scale', type=float, default=1)
    p.add_argument('--add', action='append', help='片序以外要渲的：入口/合成[/声音]')
    p.add_argument('--ref', default='', help='只出对照帧、谁都不渲的合成（逗号分隔）')
    p.add_argument('--only-add', action='store_true', help='只要 --add 列的，片序里的包装段和嘉宾口播都不要（开场前单独一份任务单）')
    p.add_argument('--hold', default='', help='还没定稿的入口（逗号分隔）：包照样带上，段先不渲')
    p.add_argument('--win-chrome-mode', choices=['headless-shell', 'chrome-for-testing'], help='台式机用哪种浏览器（写进任务单）')
    p.add_argument('--allow-stale', action='store_true', help='包比源码旧也照样出任务单（确定那些改动不影响画面时）')
    p.add_argument('--win-font', default='', help='台式机的包换成这个方圆体（修复版，06_总装/最终渲染_交接/字体修复_STAT/FangYuan-VF-STAT-fixed.ttf）')
    p = sub.add_parser('bundle'); p.add_argument('entries', nargs='+', help='要重新打包的入口，比如 transit screen')
    p = sub.add_parser('pack'); p.add_argument('--outbox')
    for n in ('doctor', 'stills', 'render', 'bench', 'tune'):
        q = sub.add_parser(n)
        q.add_argument('--browser', help='Chrome Headless Shell 的路径（自动下载下不动时用）')
        q.add_argument('--chrome-mode', choices=['headless-shell', 'chrome-for-testing'], help='也可以用环境变量 NAHIDA_CHROME_MODE')
        if n == 'tune':
            q.add_argument('--grid', default='1x4,1x8,2x4,2x6,3x4,3x6,4x4,2x6:veryfast,3x4:veryfast')
            q.add_argument('--comp', default='C5-Credits'); q.add_argument('--frames', type=int, default=300); q.add_argument('--start', type=int, default=2000)
        if n in ('render', 'bench', 'tune'):
            q.add_argument('--workers', type=int, default=2); q.add_argument('--conc', type=int, default=4)
            q.add_argument('--video-cache-mb', type=int, default=0, help='每个进程的视频帧缓存上限（MB），内存紧时给 1024–2048')
        if n == 'render':
            q.add_argument('--only'); q.add_argument('--machine', choices=['mac', 'win']); q.add_argument('--no-verify', action='store_true')
            q.add_argument('--take', choices=['mac', 'win'], help='接手任务单里分给另一台的段，指纹和浏览器仍按本机（比如 Mac 上 --take win）')
            q.add_argument('--out', help='成片放哪（试渲 / 4K 小样用；默认 Mac = full1080/pkg，台式机 = results/pkg）')
        if n == 'stills':
            q.add_argument('--out'); q.add_argument('--force', action='store_true'); q.add_argument('--only', help='只出这些入口 / 合成的')
    p = sub.add_parser('verify'); p.add_argument('--all', action='store_true'); p.add_argument('--quick', action='store_true')
    sub.add_parser('stop')
    p = sub.add_parser('collect'); p.add_argument('src', help='台式机交回的 pkg 文件夹'); p.add_argument('--fast', action='store_true')
    p.add_argument('--dst', help='收进哪里（默认 full1080/pkg；4K 给 out/v3x/full4k/pkg）')
    p.add_argument('--rename', help="收进去时改名：'正则=替换'，比如 'P-Preshow-(\\d+)=seg\\1'（开场前分段要叫 seg8.mp4）")
    p = sub.add_parser('compare'); p.add_argument('mac'); p.add_argument('other'); p.add_argument('--out')
    for sp in sub.choices.values():
        sp.add_argument('--jobs', help='任务单路径（默认 Mac = out/v3x/dist/jobs.json，台式机 = HOME/jobs.json）；1080 和 4K 各用一份时给')
    a = ap.parse_args()
    if a.jobs:
        global JOBS
        JOBS = os.path.abspath(a.jobs)
    globals()[f'cmd_{a.cmd}'](a)


if __name__ == '__main__':
    main()
