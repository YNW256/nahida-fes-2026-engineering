#!/usr/bin/env python3
"""扫一遍素材库，生成网站要读的目录（data/library.js）和预览图（cache/）。

网站本身不认识任何具体的文件夹或文件：这里把"有什么文件"记下来，
页面按《整理规则》里的约定（每件一个文件夹，源文件 / 素材 / 归档）自己排。
所以以后照常往库里放东西，重跑一次这个脚本就行，不用改网页。

只读素材库；只往本文件夹（网站自己的文件夹）里写。
只用到 Python 自带的模块；装了 Pillow 预览图更小更快，没装就用 macOS 自带的 sips。
"""
import io, sys, os, re, json, time, struct, hashlib, shutil, subprocess, argparse
from concurrent.futures import ProcessPoolExecutor

try:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    HAVE_PIL = True
except Exception:
    HAVE_PIL = False

try:
    import numpy as np
    import cv2
    HAVE_CV = HAVE_PIL
except Exception:
    HAVE_CV = False

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)

RASTER = {'png', 'jpg', 'jpeg', 'webp', 'gif', 'bmp', 'tif', 'tiff', 'avif', 'heic'}
BROWSER_OK = {'png', 'jpg', 'jpeg', 'webp', 'gif', 'avif', 'svg'}
SOURCE = {'af', 'afphoto', 'afdesign', 'afpub', 'psd', 'psb', 'ai', 'aep', 'fig', 'sketch', 'blend',
          'clip', 'sai', 'sai2', 'kra', 'xcf', 'spine', 'skel', 'atlas', 'ffx', 'jsxbin', 'afpalette', 'indd'}
FONT = {'ttf', 'otf', 'ttc', 'woff', 'woff2'}
VIDEO = {'mp4', 'mov', 'webm', 'm4v'}
DOC = {'pdf', 'md', 'txt', 'docx', 'xlsx', 'pptx', 'csv'}
CODE = {'js', 'ts', 'tsx', 'jsx', 'css', 'html', 'json', 'py', 'sh', 'yml', 'yaml', 'toml', 'gitignore', 'license'}
QL_TYPES = {'af', 'afphoto', 'afdesign', 'afpub', 'psd', 'psb', 'ai', 'pdf', 'mp4', 'mov', 'm4v', 'heic', 'tif', 'tiff'}
SKIP_DIRS = {'node_modules', '__pycache__', '.git', '.venv'}

THUMB = 640          # 缩略图长边
THUMB_SHORT = 360    # 特别长的图：短边至少这么宽
THUMB_LONG_CAP = 2600
PREVIEW = 2400       # 大图另出一张看图用的中等尺寸
PREVIEW_SHORT = 1200
HEAVY_BYTES = 1_600_000
HEAVY_PIXELS = 2800


def kind_of(ext):
    if ext == 'svg': return 'vector'
    if ext in RASTER: return 'image'
    if ext in SOURCE: return 'source'
    if ext in FONT: return 'font'
    if ext in VIDEO: return 'video'
    if ext in DOC: return 'doc'
    if ext in CODE: return 'code'
    return 'other'


def scan(root, site_abs):
    out = []
    for cur, dirs, files in os.walk(root):
        # 跳过隐藏文件夹、依赖目录，以及这个网站自己（包括它的任何副本）
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in SKIP_DIRS
                         and os.path.abspath(os.path.join(cur, d)) != site_abs
                         and not (os.path.exists(os.path.join(cur, d, 'tools', 'build.py'))
                                  and os.path.exists(os.path.join(cur, d, 'data', 'library.js'))))
        for f in sorted(files):
            if f.startswith('.') or f.endswith('~lock~') or f in ('Thumbs.db', 'desktop.ini'):
                continue
            full = os.path.join(cur, f)
            try:
                st = os.stat(full)
            except OSError:
                continue
            rel = os.path.relpath(full, root).replace(os.sep, '/')
            ext = f.rsplit('.', 1)[1].lower() if '.' in f else f.lower()
            out.append(dict(p=rel, s=st.st_size, m=int(st.st_mtime), k=kind_of(ext), x=ext, _full=full,
                            _key=hashlib.sha1(f'{rel}|{st.st_size}|{st.st_mtime_ns}'.encode()).hexdigest()[:16]))
    return out


# ---------- 位图 ----------

def _fit(w, h, long_side, short_min, cap):
    """普通图按长边缩；特别长的图保证短边够宽，免得缩成一条线。"""
    sc = min(1.0, long_side / max(w, h))
    if min(w, h) * sc < short_min:
        sc = min(1.0, short_min / min(w, h))
    if max(w, h) * sc > cap:
        sc = cap / max(w, h)
    return max(1, round(w * sc)), max(1, round(h * sc))


def _alpha_info(im):
    """有没有真的用到透明；是不是"浅色画在透明上"（那样要垫深色底才看得见）；画面占了多少。"""
    if im.mode != 'RGBA':
        return False, False, 1.0, False
    small = im.copy()
    small.thumbnail((96, 96))
    px = list(small.getdata())
    n = len(px)
    asum = sum(p[3] for p in px)
    if asum > n * 255 * 0.985:
        return False, False, 1.0, False
    if asum == 0:
        return True, False, 0.0, False
    lum = sum((0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]) * p[3] for p in px) / asum / 255
    solid = [p for p in px if p[3] > 60]
    mono = bool(solid) and all(max(p[c] for p in solid) - min(p[c] for p in solid) < 28 for c in range(3))
    return True, lum > 0.86, asum / (n * 255), mono


GENERIC_CMYK = '/System/Library/ColorSync/Profiles/Generic CMYK Profile.icc'


def _cmyk_to_rgb(im):
    """CMYK 的图按它自带的色彩配置（没有就用系统的通用 CMYK）转成 sRGB；直接换算颜色会发艳。"""
    try:
        from PIL import ImageCms
        icc = im.info.get('icc_profile')
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc)) if icc else ImageCms.getOpenProfile(GENERIC_CMYK)
        return ImageCms.profileToProfile(im, src, ImageCms.createProfile('sRGB'), outputMode='RGB')
    except Exception:
        return im.convert('RGB')


def raster_job(job):
    src, tdst, pdst, size = job
    try:
        im = Image.open(src)
        w, h = im.size
        frames = getattr(im, 'n_frames', 1)
        if im.mode == 'CMYK':
            im = _cmyk_to_rgb(im)
        if im.mode in ('P', 'LA', 'PA') or (im.mode == 'RGB' and 'transparency' in im.info):
            im = im.convert('RGBA')
        elif im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGBA' if 'A' in im.mode else 'RGB')
        im.load()
        alpha, light, cover, mono = _alpha_info(im)
        if im.mode == 'RGBA' and not alpha:
            im = im.convert('RGB')
        res = dict(w=w, h=h)
        if alpha: res['a'] = 1; res['c'] = round(cover, 2)
        if light: res['d'] = 1
        if alpha and mono: res['mono'] = 1
        if frames > 1: res['anim'] = 1
        tw, th = _fit(w, h, THUMB, THUMB_SHORT, THUMB_LONG_CAP)
        t = im.resize((tw, th), Image.LANCZOS, reducing_gap=2.0)
        t.save(tdst, 'WEBP', quality=82, method=4)
        res['t'] = os.path.basename(tdst)
        heavy = size > HEAVY_BYTES or max(w, h) > HEAVY_PIXELS
        if heavy and frames == 1:
            pw, ph = _fit(w, h, PREVIEW, PREVIEW_SHORT, 16000)
            if pw < w:
                im.resize((pw, ph), Image.LANCZOS, reducing_gap=2.0).save(pdst, 'WEBP', quality=88, method=4)
                res['v'] = os.path.basename(pdst)
        return src, res
    except Exception as e:
        return src, dict(err=f'{type(e).__name__}: {e}'[:160])


def sips_job(job):
    """没装 Pillow 时的退路（只有 macOS 有 sips）。"""
    src, tdst, pdst, size = job
    try:
        q = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', '-g', 'hasAlpha', src],
                           capture_output=True, text=True, timeout=60).stdout
        w = int(re.search(r'pixelWidth: (\d+)', q).group(1)); h = int(re.search(r'pixelHeight: (\d+)', q).group(1))
        alpha = 'hasAlpha: yes' in q
        res = dict(w=w, h=h)
        if alpha: res['a'] = 1
        ext = 'png' if alpha else 'jpg'
        tdst = tdst.rsplit('.', 1)[0] + '.' + ext
        tw, th = _fit(w, h, THUMB, THUMB_SHORT, THUMB_LONG_CAP)
        subprocess.run(['sips', '-z', str(th), str(tw), '-s', 'format', 'png' if alpha else 'jpeg', src, '--out', tdst],
                       capture_output=True, timeout=180, check=True)
        res['t'] = os.path.basename(tdst)
        if size > HEAVY_BYTES or max(w, h) > HEAVY_PIXELS:
            pw, ph = _fit(w, h, PREVIEW, PREVIEW_SHORT, 16000)
            if pw < w:
                pdst = pdst.rsplit('.', 1)[0] + '.' + ext
                subprocess.run(['sips', '-z', str(ph), str(pw), '-s', 'format', 'png' if alpha else 'jpeg', src, '--out', pdst],
                               capture_output=True, timeout=180, check=True)
                res['v'] = os.path.basename(pdst)
        return src, res
    except Exception as e:
        return src, dict(err=f'{type(e).__name__}: {e}'[:160])


# ---------- 展示图：照刀线把成品从印刷稿里取出来 ----------

SHOW_MAX = 2200
DIE_WORDS = ('刀线', '刀线示意', '裁切示意', '裁切线', '印刷边界示意', '边界示意')


def die_partner(f, by_rel):
    """按命名找这张印刷稿对应的刀线图：把文件名里的"印刷"换成"刀线""刀线示意"等，同一个文件夹里有就算。"""
    d, name = os.path.split(f['p'])
    stem, ext = os.path.splitext(name)
    if '印刷' not in stem or any(w in stem for w in ('示意', '刀线', '白墨')):
        return None
    for w in DIE_WORDS:
        for e in dict.fromkeys((ext, '.png', '.PNG')):
            cand = (d + '/' if d else '') + stem.replace('印刷', w) + e
            if cand != f['p'] and cand in by_rel:
                return by_rel[cand]
    # 几款共用一张刀线：杯垫（I3 剪影，印刷）.png 配 杯垫（刀线）.png
    base = stem.split('（')[0]
    if base != stem and 'CMYK' not in stem:
        for e in ('.png', '.PNG'):
            cand = (d + '/' if d else '') + base + '（刀线）' + e
            if cand in by_rel:
                return by_rel[cand]
    return None


SHOW_VER = 4          # 改了取成品图的做法就加一，下次更新时全部重做


def showcase_job(job):
    src, die, dst = job
    try:
        P = Image.open(src).convert('RGBA')
        D = Image.open(die).convert('RGBA')
        if P.size != D.size and abs(P.width / P.height - D.width / D.height) > 0.005:
            return src, None
        sc = min(1.0, SHOW_MAX / max(P.size), D.width / P.width)   # 刀线图按比例缩过（比如只有一半大）就在它的大小上做
        size = (max(1, round(P.width * sc)), max(1, round(P.height * sc)))
        p = np.asarray(P.resize(size, Image.LANCZOS, reducing_gap=2.0))
        d = np.asarray(D.resize(size, Image.LANCZOS, reducing_gap=2.0))
        if (d[..., 3] > 24).mean() < 0.2:          # 透明底上只有线
            line = d[..., 3] > 24
        else:                                       # 线画在印刷稿上：两张一减就是线
            line = np.abs(p.astype(np.int16) - d.astype(np.int16)).max(axis=2) > 36
            line &= d[..., 3] > 24                  # 示意图在刀线外面是透明的：那一圈不算线
        k = np.ones((3, 3), np.uint8)
        line = cv2.dilate(line.astype(np.uint8), k, iterations=2)
        h, w = line.shape
        pad = np.zeros((h + 2, w + 2), np.uint8)
        pad[1:-1, 1:-1] = line
        cv2.floodFill(pad, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 2)     # 从画布外面灌进去，灌不到的就是成品
        solid = (pad[1:-1, 1:-1] != 2).astype(np.uint8)
        if not 0.02 < solid.mean() < 0.985:
            return src, None                        # 线没闭合，或者根本没有线
        solid = cv2.erode(solid, k, iterations=3)   # 收到线的中间，把出血去掉
        n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
        keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 0.0015 * h * w]
        if not keep:
            return src, None
        m = cv2.GaussianBlur(np.isin(lab, keep).astype(np.float32), (0, 0), 0.9)
        out = p.copy()
        out[..., 3] = (out[..., 3] * m).astype(np.uint8)
        ys, xs = np.where(out[..., 3] > 6)
        if not len(xs):
            return src, None
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        Image.fromarray(out[y0:y1, x0:x1]).save(dst, 'WEBP', quality=90, method=4)
        return src, dict(sh=os.path.basename(dst), shw=int(x1 - x0), shh=int(y1 - y0), shn=len(keep))
    except Exception:
        return src, None


# ---------- 矢量、字体、文字 ----------

_HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
_NAMED = {'white': (255, 255, 255), 'black': (0, 0, 0)}


def svg_info(path, size):
    try:
        with open(path, 'rb') as f:
            head = f.read(400_000).decode('utf-8', 'ignore')
    except OSError:
        return {}
    res = {}
    tag = re.search(r'<svg\b[^>]*>', head, re.S)
    if tag:
        t = tag.group(0)
        vb = re.search(r'viewBox\s*=\s*["\']\s*([-\d.eE]+)[\s,]+([-\d.eE]+)[\s,]+([-\d.eE]+)[\s,]+([-\d.eE]+)', t)
        if vb:
            res['w'], res['h'] = round(float(vb.group(3))), round(float(vb.group(4)))
        else:
            mw = re.search(r'\bwidth\s*=\s*["\']([\d.]+)', t); mh = re.search(r'\bheight\s*=\s*["\']([\d.]+)', t)
            if mw and mh:
                res['w'], res['h'] = round(float(mw.group(1))), round(float(mh.group(1)))
    # 画面是不是只有浅色（白色、奶白的图形放在白底上看不见）
    cols = []
    for m in _HEX.finditer(head):
        v = m.group(1)
        if len(v) == 3: v = ''.join(c * 2 for c in v)
        cols.append((int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)))
    for m in re.finditer(r'rgb\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)', head):
        cols.append(tuple(int(m.group(i)) for i in (1, 2, 3)))
    for name, rgb in _NAMED.items():
        cols += [rgb] * len(re.findall(r'(?:fill|stroke)\s*[:=]\s*["\']?' + name + r'\b', head))
    if cols and '<image' not in head:
        lum = sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in cols) / len(cols) / 255
        if lum > 0.86: res['d'] = 1
    if len(set(cols)) <= 1 and '<image' not in head and size < 400_000:
        res['mono'] = 1                     # 只有一种颜色：页面上可以随手换色、导出
    res['a'] = 1
    return res


def font_info(path):
    """读字体自己的名字（name 表）和是不是可变字体，只用 struct。"""
    res = {}
    try:
        with open(path, 'rb') as f:
            head = f.read(12)
            if head[:4] == b'ttcf':
                f.seek(12); off = struct.unpack('>I', f.read(4))[0]; f.seek(off); head = f.read(12)
            n = struct.unpack('>H', head[4:6])[0]
            tables = {}
            for _ in range(n):
                tag, _c, off, ln = struct.unpack('>4sIII', f.read(16))
                tables[tag] = (off, ln)
            if b'fvar' in tables:
                res['var'] = 1
                off, ln = tables[b'fvar']; f.seek(off); fv = f.read(ln)
                aoff, _r, acount, asize = struct.unpack('>HHHH', fv[4:12])
                for i in range(acount):
                    tag, mn, _df, mx = struct.unpack('>4siii', fv[aoff + i * asize: aoff + i * asize + 16])
                    if tag == b'wght':
                        res['wght'] = [round(mn / 65536), round(mx / 65536)]
            if b'name' in tables:
                off, ln = tables[b'name']; f.seek(off); data = f.read(ln)
                _fmt, count, sto = struct.unpack('>HHH', data[:6])
                best = {}
                for i in range(count):
                    pid, eid, lid, nid, ln2, o2 = struct.unpack('>HHHHHH', data[6 + i * 12: 18 + i * 12])
                    if nid not in (1, 2, 4, 16, 17): continue
                    raw = data[sto + o2: sto + o2 + ln2]
                    try:
                        s = raw.decode('utf-16-be') if pid in (0, 3) else raw.decode('mac-roman')
                    except Exception:
                        continue
                    rank = 3 if (pid == 3 and lid == 0x804) else 2 if (pid == 3 and lid in (0x404, 0xC04, 0x1004)) else 1 if pid == 3 else 0
                    if nid not in best or rank > best[nid][0]:
                        best[nid] = (rank, s.strip())
                fam = (best.get(16) or best.get(1) or (0, ''))[1]
                sub = (best.get(17) or best.get(2) or (0, ''))[1]
                full = (best.get(4) or (0, ''))[1]
                if fam: res['fam'] = fam
                if sub: res['sub'] = sub
                if full: res['full'] = full
    except Exception:
        pass
    return res


def png_size(path):
    try:
        with open(path, 'rb') as f:
            head = f.read(24)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = struct.unpack('>II', head[16:24])
            return dict(w=w, h=h)
    except OSError:
        pass
    return {}


def read_text(path, limit=40_000):
    try:
        with open(path, 'rb') as f:
            return f.read(limit).decode('utf-8', 'ignore')
    except OSError:
        return ''


# ---------- 走系统快速查看的那些（.af、.psd、.pdf、视频） ----------

def ql_tool(cache):
    if sys.platform != 'darwin':
        return None
    exe = os.path.join(cache, 'bin', 'qlthumb')
    src = os.path.join(HERE, 'qlthumb.swift')
    if os.path.exists(exe) and os.path.getmtime(exe) >= os.path.getmtime(src):
        return exe
    if not shutil.which('swiftc'):
        return None
    os.makedirs(os.path.dirname(exe), exist_ok=True)
    print('  准备系统预览工具（只在第一次）…', flush=True)
    r = subprocess.run(['swiftc', '-O', src, '-o', exe], capture_output=True, text=True)
    return exe if r.returncode == 0 and os.path.exists(exe) else None


def ql_batch(exe, pairs, size=1400):
    done = set()
    for i in range(0, len(pairs), 10):
        chunk = pairs[i:i + 10]
        try:
            r = subprocess.run([exe, str(size)], input=''.join(f'{a}\t{b}\n' for a, b in chunk),
                               capture_output=True, text=True, timeout=60 + 20 * len(chunk))
            for line in r.stdout.splitlines():
                if line.startswith('ok\t'):
                    done.add(line[3:])
        except subprocess.TimeoutExpired:
            pass
        print(f'    {min(i + 10, len(pairs))}/{len(pairs)}', flush=True)
    return done


# ---------- 主流程 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.dirname(SITE), help='素材库根目录（默认是网站文件夹的上一层）')
    ap.add_argument('--base', default=None, help='页面里指向素材库根目录的地址（默认按相对位置算）')
    ap.add_argument('--no-ql', action='store_true')
    a = ap.parse_args()

    root = os.path.abspath(a.root)
    cache = os.path.join(SITE, 'cache')
    tdir, pdir = os.path.join(cache, 't'), os.path.join(cache, 'p')
    for d in (tdir, pdir, os.path.join(SITE, 'data')):
        os.makedirs(d, exist_ok=True)
    idx_path = os.path.join(cache, 'index.json')
    try:
        with open(idx_path, encoding='utf-8') as f:
            index = json.load(f)
    except Exception:
        index = {}

    t0 = time.time()
    files = scan(root, os.path.abspath(SITE))
    print(f'素材库：{root}\n共 {len(files)} 个文件', flush=True)

    def cached(f):
        r = index.get(f['_key'])
        if r is None: return None
        for k, d in (('t', tdir), ('v', pdir)):
            if r.get(k) and not os.path.exists(os.path.join(d, r[k])):
                return None
        return r

    raster_jobs, ql_jobs = [], []
    for f in files:
        if cached(f) is not None:
            continue
        x, key, full = f['x'], f['_key'], f['_full']
        if x in RASTER and x not in ('heic', 'tif', 'tiff') or (x == 'psd' and HAVE_PIL):
            raster_jobs.append((full, os.path.join(tdir, key + '.webp'), os.path.join(pdir, key + '.webp'), f['s']))
        elif x in QL_TYPES or (x == 'svg' and f['s'] > 2_000_000):
            ql_jobs.append(f)
        elif x == 'svg':
            index[key] = svg_info(full, f['s'])
        elif x in FONT:
            index[key] = font_info(full)
        else:
            index[key] = {}

    by_full = {f['_full']: f for f in files}
    if raster_jobs and not HAVE_PIL and not shutil.which('sips'):
        print('这台电脑没有 Pillow 也没有 sips，不做预览图，页面会直接读原图（会慢一些）。', flush=True)
        for src, *_ in raster_jobs:
            index[by_full[src]['_key']] = png_size(src)
        raster_jobs = []
    if raster_jobs:
        print(f'做预览图：{len(raster_jobs)} 张位图（{"Pillow" if HAVE_PIL else "sips"}）', flush=True)
        fn = raster_job if HAVE_PIL else sips_job
        with ProcessPoolExecutor(max_workers=max(2, min(6, (os.cpu_count() or 4) - 2))) as ex:
            for n, (src, res) in enumerate(ex.map(fn, raster_jobs, chunksize=2), 1):
                f = by_full[src]
                if 'err' in res:
                    if f['x'] == 'psd':
                        ql_jobs.append(f)       # 没存合并图层的 PSD，交给系统预览试试
                        continue
                    print('   ! 读不了：', f['p'], res['err'], flush=True)
                    res = {}
                index[f['_key']] = res
                if n % 40 == 0: print(f'    {n}/{len(raster_jobs)}', flush=True)

    if ql_jobs:
        exe = None if a.no_ql else ql_tool(cache)
        if exe:
            print(f'做预览图：{len(ql_jobs)} 个源文件 / 文档（系统快速查看）', flush=True)
            tmp = os.path.join(cache, 'ql_tmp'); os.makedirs(tmp, exist_ok=True)
            pairs = [(f['_full'], os.path.join(tmp, f['_key'] + '.png')) for f in ql_jobs]
            ok = ql_batch(exe, pairs)
            for f in ql_jobs:
                png = os.path.join(tmp, f['_key'] + '.png')
                res = {}
                if f['_full'] in ok and os.path.exists(png):
                    if HAVE_PIL:
                        try:
                            im = Image.open(png).convert('RGBA')
                            box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
                            if box and box != (0, 0) + im.size:
                                im.crop(box).save(png)
                        except Exception:
                            pass
                        _, r = raster_job((png, os.path.join(tdir, f['_key'] + '.webp'),
                                           os.path.join(pdir, f['_key'] + '.webp'), 0))
                        if 't' in r:
                            res = dict(t=r['t'], tw=r['w'], th=r['h'])
                            if r.get('a'): res['a'] = 1
                            im = Image.open(png)
                            im.convert('RGBA' if r.get('a') else 'RGB').save(
                                os.path.join(pdir, f['_key'] + '.webp'), 'WEBP', quality=86)
                            res['v'] = f['_key'] + '.webp'
                    else:
                        shutil.move(png, os.path.join(tdir, f['_key'] + '.png'))
                        res = dict(t=f['_key'] + '.png')
                if f['x'] == 'svg':
                    res.update(svg_info(f['_full'], f['s']))
                index[f['_key']] = res
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            for f in ql_jobs:
                index[f['_key']] = svg_info(f['_full'], f['s']) if f['x'] == 'svg' else {}

    # 展示图
    sdir = os.path.join(cache, 's')
    os.makedirs(sdir, exist_ok=True)
    if HAVE_CV:
        by_rel = {f['p']: f for f in files}
        jobs, meta = [], {}
        for f in files:
            r = index.get(f['_key'])
            if f['k'] != 'image' or r is None:
                continue
            die = die_partner(f, by_rel)
            if not die or (r.get('c', 1) < 0.25):          # 透明片、白墨层这类几乎是空的不做
                for kk in ('sh', 'shw', 'shh', 'shn', 'shk'): r.pop(kk, None)
                continue
            if r.get('shk') == die['_key'] and r.get('shv') == SHOW_VER and (not r.get('sh') or os.path.exists(os.path.join(sdir, r['sh']))):
                continue
            jobs.append((f['_full'], die['_full'], os.path.join(sdir, f['_key'] + '.webp')))
            meta[f['_full']] = (f['_key'], die['_key'])
        if jobs:
            print(f'做展示图：{len(jobs)} 件（照刀线取出成品）', flush=True)
            with ProcessPoolExecutor(max_workers=max(2, min(4, (os.cpu_count() or 4) - 2))) as ex:
                for src, res in ex.map(showcase_job, jobs):
                    key, diekey = meta[src]
                    r = index[key]
                    for kk in ('sh', 'shw', 'shh', 'shn'): r.pop(kk, None)
                    r['shk'] = diekey; r['shv'] = SHOW_VER
                    if res: r.update(res)

    # 清掉已经没有对应文件的预览
    live = {f['_key'] for f in files}
    index = {k: v for k, v in index.items() if k in live}
    keep_t = {v['t'] for v in index.values() if v.get('t')}
    keep_p = {v['v'] for v in index.values() if v.get('v')}
    keep_s = {v['sh'] for v in index.values() if v.get('sh')}
    for d, keep in ((tdir, keep_t), (pdir, keep_p), (sdir, keep_s)):
        for name in os.listdir(d):
            if name not in keep:
                try: os.remove(os.path.join(d, name))
                except OSError: pass
    with open(idx_path, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False)

    # 写目录
    out = []
    for f in files:
        r = dict(p=f['p'], s=f['s'], m=f['m'], k=f['k'])
        r.update({k: v for k, v in index.get(f['_key'], {}).items() if k != 'shk'})
        if f['x'] in ('md', 'txt') and f['s'] < 40_000:
            r['text'] = read_text(f['_full'])
        out.append(r)
    base = a.base
    if base is None:
        base = os.path.relpath(root, SITE).replace(os.sep, '/')
    name = re.sub(r'[（(].*?[)）]\s*$', '', os.path.basename(root)).strip() or os.path.basename(root)
    lib = dict(v=1, built=time.strftime('%Y-%m-%d %H:%M'), name=name, folder=os.path.basename(root),
               base=base.rstrip('/') + '/', files=out)
    with open(os.path.join(SITE, 'data', 'library.js'), 'w', encoding='utf-8') as f:
        f.write('window.LIBRARY = ')
        json.dump(lib, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    src = {}
    for f in files:
        if f['x'] == 'svg' and index.get(f['_key'], {}).get('mono'):
            src[f['p']] = read_text(f['_full'], 400_000)
    with open(os.path.join(SITE, 'data', 'svg.js'), 'w', encoding='utf-8') as f:
        f.write('window.SVGSRC = ')
        json.dump(src, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    nt = sum(1 for r in out if r.get('t'))
    print(f'完成：{len(out)} 个文件，{nt} 张预览图，用时 {time.time() - t0:.0f} 秒', flush=True)


if __name__ == '__main__':
    main()
