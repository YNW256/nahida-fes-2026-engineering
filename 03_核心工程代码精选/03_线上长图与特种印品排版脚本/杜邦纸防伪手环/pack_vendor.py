"""入场手环缩短版（240 / 235 × 25 mm）给手环厂商的 JPG 包。

    python3 pack_vendor.py 250x19 只打 250 × 19（2026-10-16 晚用户的新需求："新的需求是250x19"；先跑 make_wristband.py --h=19）
    python3 pack_vendor.py        240 × 25、235 × 25 两个长度各出一个文件夹，再按 CMYK / RGB 各压一个 zip，都在 交付给厂商/ 里（先跑 make_wristband.py --len=240 / --len=235）
一个长度 CMYK 加 RGB 压在一起约 36 MiB，超过手机上发文件的 30 MiB，所以按色彩模式分成两个包（各约 18 MiB），两个包最外面是同一个文件夹，解压到一处就合成完整的一份。

2026-10-16 用户转来厂商（手环阿明）的话："就是png打不开""我时间要JPGE的"；用户用 macOS 自带工具压的包，厂商解压后文件名是乱码。
用户："那你打包一下吧。注意兼容性哦"。
兼容性的做法：
- 图片只给 JPEG：基线（不渐进）、4:4:4、质量 95、600 dpi、嵌 ICC。每张有 RGB（sRGB）和 CMYK（Japan Color 2001 Coated，和之前给厂商的件一致）两份，内容相同。
- zip 里的文件名按 GBK 写、不打 UTF-8 标记：中文 Windows 的资源管理器、WinRAR、360 压缩、好压默认都按 GBK 读。
  另带 Info-ZIP Unicode Path 扩展字段（0x7075，存 UTF-8 名），7-Zip、WinRAR、Bandizip 会优先用它。文件不到 4 GB、不用 zip64。
  macOS 自带的压缩写的是 UTF-8 名但不打标记，中文 Windows 按 GBK 去读，所以乱码。
- 文件说明.txt 是带 BOM 的 UTF-8（和之前那份一样，Windows 记事本能认）。
"""
import os, struct, sys, zipfile, zlib
from PIL import Image, ImageCms, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '生咖PLUS套餐_交付'))
import make_package as P                                    # 只用它的 cmyk() 和 ICC_BYTES：sRGB → Japan Color 2001 Coated
OUT = os.path.join(HERE, '交付给厂商')
KINDS = [('A', '深绿'), ('B', '主绿'), ('C', '浅绿')]; POSES = ['指向', '思考', '竖指', '抱胸', '挥手', '闭眼挥手']
BLEED, DPI, LINE = 2.0, 600, .34                     # 刀线线宽和整理文件夹里的一样
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()

README = '''「旅叶知微」2026第四届纳西妲生日会 · 入场手环印刷文件（{L} × {H} mm，2026-10-16）

成品 {L} × {H} mm，单面。四边各 2 mm 出血，含出血整张 {LB} × {HB} mm，600 dpi。
A 深绿、B 主绿、C 浅绿三款，每款六个图案（编号 1 到 6，小人的姿势不同，其余相同），共 18 张。左端 27 mm 是粘贴端。

  CMYK      18 张 JPG，CMYK（Japan Color 2001 Coated）　　在「…_CMYK.zip」里
  RGB       同样的 18 张 JPG，RGB（sRGB）　　　　　　　　　在「…_RGB.zip」里
  刀线示意   三款各一张，红线是裁切位置，红线以外是出血；18 张的裁切位置相同（两个包里都有）

CMYK 和 RGB 的内容相同，按贵方习惯任选一种。
'''

def jpg(im, path, cmyk):
    if cmyk: P.cmyk(im).save(path, 'JPEG', quality=95, subsampling=0, progressive=False, dpi=(DPI, DPI), icc_profile=P.ICC_BYTES)
    else: im.save(path, 'JPEG', quality=95, subsampling=0, progressive=False, dpi=(DPI, DPI), icc_profile=SRGB)

def cutline(im, L, H):
    """红色裁切线叠在印刷稿上（线的中心压在裁切位置），4 倍采样画再缩回来"""
    k = DPI / 25.4; n = 4; q = k * n; m = Image.new('L', (im.width * n, im.height * n), 0)
    ImageDraw.Draw(m).rectangle([round((BLEED - LINE / 2) * q), round((BLEED - LINE / 2) * q), round((BLEED + L + LINE / 2) * q) - 1, round((BLEED + H + LINE / 2) * q) - 1], outline=255, width=round(LINE * q))
    red = Image.new('RGB', im.size, (255, 0, 0)); out = im.copy(); out.paste(red, mask=m.resize(im.size, Image.LANCZOS)); return out

class GBKInfo(zipfile.ZipInfo):
    """文件名按 GBK 写进 zip、不带 UTF-8 标记"""
    def _encodeFilenameFlags(self): return self.filename.encode('gbk'), self.flag_bits & ~0x800

def pack(folder, zpath, skip):
    base = os.path.dirname(folder); names = []
    for d, ds, fs in os.walk(folder):
        ds[:] = sorted(x for x in ds if x != skip); names += [os.path.join(d, f) for f in sorted(fs) if not f.startswith('.')]
    with zipfile.ZipFile(zpath, 'w', allowZip64=False) as zf:
        for p in names:
            arc = os.path.relpath(p, base).replace(os.sep, '/'); g = arc.encode('gbk'); u = arc.encode('utf-8')
            zi = GBKInfo.from_file(p, arc); zi.compress_type = zipfile.ZIP_STORED if p.endswith('.jpg') else zipfile.ZIP_DEFLATED
            zi.extra = struct.pack('<HHBI', 0x7075, 5 + len(u), 1, zlib.crc32(g)) + u          # Info-ZIP Unicode Path：版本 1、GBK 名的 CRC、UTF-8 名
            with open(p, 'rb') as fh: zf.writestr(zi, fh.read())
    with zipfile.ZipFile(zpath, metadata_encoding='gbk') as zf:                                 # 按 GBK 读回来，名字和内容都要对
        assert zf.testzip() is None and [i.filename for i in zf.infolist()] == [os.path.relpath(p, base).replace(os.sep, '/') for p in names]
        assert not any(i.flag_bits & 0x800 for i in zf.infolist())
    return len(names), os.path.getsize(zpath)

if __name__ == '__main__':
    sizes = [tuple(int(v) for v in a.split('x')) for a in sys.argv[1:]] or [(240, 25), (235, 25)]
    for L, H in sizes:
        tag = '%d×%dmm' % (L, H); top = os.path.join(OUT, '入场手环_' + tag); src = os.path.join(HERE, '印刷稿_%d×%d' % (L, H))
        for sub in ('CMYK', 'RGB', '刀线示意'): os.makedirs(os.path.join(top, sub), exist_ok=True)
        for letter, colour in KINDS:
            for i, pose in enumerate(POSES):
                im = Image.open(os.path.join(src, '手环_%s款%s_%d%s（%s）（印刷）.png' % (letter, colour, i + 1, pose, tag))).convert('RGB')
                assert im.size == (round((L + 2 * BLEED) * DPI / 25.4), round((H + 2 * BLEED) * DPI / 25.4)), im.size
                stem = '入场手环_%s款%s_%d%s（%s' % (letter, colour, i + 1, pose, tag)
                jpg(im, os.path.join(top, 'CMYK', stem + '，CMYK）.jpg'), True); jpg(im, os.path.join(top, 'RGB', stem + '，RGB）.jpg'), False)
                if i == 0: jpg(cutline(im, L, H), os.path.join(top, '刀线示意', '入场手环_%s款%s（%s，刀线示意）.jpg' % (letter, colour, tag)), False)
        open(os.path.join(top, '文件说明.txt'), 'w', encoding='utf-8-sig', newline='\r\n').write(README.format(L=L, H=H, LB=L + 4, HB=H + 4))
        for mode, skip in (('CMYK', 'RGB'), ('RGB', 'CMYK')):
            n, size = pack(top, os.path.join(OUT, '入场手环_%s_%s.zip' % (tag, mode)), skip); assert size < 30 * 1048576
            print('%s %s：%d 个文件，zip %.1f MiB' % (tag, mode, n, size / 1048576))
