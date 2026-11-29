#!/usr/bin/env python3
"""比两个 H.264 文件的编码头（SPS、PPS 的原始字节），一样才能用 concat 直接拷贝拼接。

  python3 scripts/assemble/h264_headers_equal.py a.mp4 b.mp4   # 一样退出 0，不一样打印差在哪、退出 1

10-26 抖音合作版：原来用 trace_headers 比，-v error 下它什么都不打印，两边都是空的，比了等于没比。
SEI 里有 x264 的参数串（线程数等），不影响拼接，所以只比 SPS（类型 7）和 PPS（类型 8）。
"""
import subprocess, sys

# 10-27 凌晨：x264 会把源片的颜色标签（原色、传输特性）照抄进编码头——Remotion 的包装段是「未指定」，节目有 bt709 也有 sRGB，
#   字节就对不上；这几项只影响播放器怎么解释颜色、不影响解码，拼接时整片统一改写成 bt709（总装最后那步拼接加同一个过滤器）。
#   norm=True：先把这几项统一成 bt709 再比（其余字段——包括全范围标记——必须一字不差）
NORM = 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1'

def headers(path, norm=False):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-map', '0:v:0', '-c', 'copy', '-bsf:v', 'h264_mp4toannexb' + (',' + NORM if norm else ''),
                          '-frames:v', '1', '-f', 'h264', '-'], capture_output=True, check=True).stdout
    nals, i = {}, 0
    starts = []
    while True:
        j = raw.find(b'\x00\x00\x01', i)
        if j < 0:
            break
        starts.append(j + 3)
        i = j + 3
    for k, s in enumerate(starts):
        e = starts[k + 1] - 3 if k + 1 < len(starts) else len(raw)
        nal = raw[s:e].rstrip(b'\x00')
        t = nal[0] & 0x1f if nal else None
        if t in (7, 8):
            nals.setdefault(t, nal)
    return nals

if __name__ == '__main__':   # build_rough.py 也 import headers()：拼接前逐个核对中间文件
    a, b = headers(sys.argv[1]), headers(sys.argv[2])
    ok = True
    for t, name in ((7, 'SPS'), (8, 'PPS')):
        if t not in a or t not in b:
            print(f'{name} 没取到'); ok = False
        elif a[t] != b[t]:
            print(f'{name} 不一样：{a[t].hex()} / {b[t].hex()}'); ok = False
        else:
            print(f'{name} 一样（{len(a[t])} 字节）')
    sys.exit(0 if ok else 1)
