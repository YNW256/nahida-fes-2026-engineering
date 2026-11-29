# -*- coding: utf-8 -*-
"""把画稿放进厂家给的 PSD 模版里，另存成新的 PSD（不改原文件）。

做法：原样保留模版的文件头、资源（分辨率、内嵌的色彩描述文件）、所有图层和它们的像素，只在指定图层的上面
加一个新的像素图层，再重算合成图。不依赖 Photoshop 或第三方库，只用 Pillow 和 numpy。
只支持这类模版：8 位、CMYK 或 RGB、普通像素图层。

    from psd_template import read_psd, add_layer
    doc = read_psd('模版.psd')                     # 看图层：doc['layers'][i]['name'] / ['rect'] / ['chan'][通道号] = 数组
    add_layer('模版.psd', '成品.psd', pixels, alpha, rect, name='设计稿', above=0)
"""
import struct
import numpy as np

MODES = {1: 'Gray', 3: 'RGB', 4: 'CMYK'}

def _unpack_rows(buf, w, h):
    """PackBits：先是每行的字节数，再是各行"""
    counts = struct.unpack('>%dH' % h, buf[:2 * h]); p = 2 * h; out = np.zeros((h, w), np.uint8)
    for y, n in enumerate(counts):
        row = bytearray(); q = p; end = p + n
        while q < end:
            c = buf[q]; q += 1
            if c < 128: row += buf[q:q + c + 1]; q += c + 1
            elif c > 128: row += bytes([buf[q]]) * (257 - c); q += 1
        out[y] = np.frombuffer(bytes(row[:w]).ljust(w, b'\0'), np.uint8); p = end
    return out, p

def _channel(buf, w, h):
    comp = struct.unpack('>H', buf[:2])[0]
    if w == 0 or h == 0: return np.zeros((h, w), np.uint8)
    if comp == 0: return np.frombuffer(buf[2:2 + w * h], np.uint8).reshape(h, w).copy()
    if comp == 1: return _unpack_rows(buf[2:], w, h)[0]
    raise ValueError('这个模版的图层用了 ZIP 压缩（%d），这里没有实现' % comp)

def read_psd(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'8BPS' and struct.unpack('>H', b[4:6])[0] == 1, '不是普通的 PSD（可能是 PSB）'
    nch, H, W, depth, mode = struct.unpack('>HIIHH', b[12:26]); assert depth == 8, '只支持 8 位'
    p = 26
    n = struct.unpack('>I', b[p:p + 4])[0]; cmode = b[p:p + 4 + n]; p += 4 + n
    n = struct.unpack('>I', b[p:p + 4])[0]; res = b[p + 4:p + 4 + n]; p += 4 + n
    n = struct.unpack('>I', b[p:p + 4])[0]; lm = b[p + 4:p + 4 + n]; p += 4 + n
    comp = struct.unpack('>H', b[p:p + 2])[0]; img = b[p + 2:]
    if comp == 0: merged = np.frombuffer(img[:nch * W * H], np.uint8).reshape(nch, H, W).copy()
    else:
        merged = np.zeros((nch, H, W), np.uint8); counts = struct.unpack('>%dH' % (nch * H), img[:2 * nch * H]); q = 2 * nch * H
        for i, c in enumerate(counts):
            row = bytearray(); e = q + c
            while q < e:
                k = img[q]; q += 1
                if k < 128: row += img[q:q + k + 1]; q += k + 1
                elif k > 128: row += bytes([img[q]]) * (257 - k); q += 1
            merged[i // H, i % H] = np.frombuffer(bytes(row[:W]).ljust(W, b'\0'), np.uint8)
    # layers
    li = struct.unpack('>I', lm[:4])[0]; info = lm[4:4 + li]; rest = lm[4 + li:]
    cnt = struct.unpack('>h', info[:2])[0]; q = 2; layers = []
    for _ in range(abs(cnt)):
        r0 = q; top, left, bot, right = struct.unpack('>iiii', info[q:q + 16]); k = struct.unpack('>H', info[q + 16:q + 18])[0]; q += 18
        chans = [struct.unpack('>hI', info[q + 6 * i:q + 6 * i + 6]) for i in range(k)]; q += 6 * k
        head = info[q:q + 12]; q += 12; ex = struct.unpack('>I', info[q:q + 4])[0]; extra = info[q + 4:q + 4 + ex]; q += 4 + ex
        ml = struct.unpack('>I', extra[:4])[0]; e = 4 + ml; bl = struct.unpack('>I', extra[e:e + 4])[0]; blend = extra[e:e + 4 + bl]; e += 4 + bl
        nl = extra[e]; name = extra[e + 1:e + 1 + nl].decode('latin1'); e += 1 + nl; e += (4 - (1 + nl) % 4) % 4; tags = extra[e:]; t = 0
        while t < len(tags) - 12:
            if tags[t + 4:t + 8] == b'luni':
                c = struct.unpack('>I', tags[t + 12:t + 16])[0]; name = tags[t + 16:t + 16 + 2 * c].decode('utf-16-be')
            l = struct.unpack('>I', tags[t + 8:t + 12])[0]; t += 12 + l + (l % 2)
        layers.append(dict(rect=(top, left, bot, right), chans=chans, head=head, record=info[r0:q], blend=blend, name=name, opacity=head[8], visible=not (head[10] & 2)))
    for L in layers:
        top, left, bot, right = L['rect']; L['chan'] = {}; L['raw'] = []
        for cid, ln in L['chans']:
            buf = info[q:q + ln]; L['raw'].append(buf); q += ln
            if cid >= -1: L['chan'][cid] = _channel(buf, right - left, bot - top)
    return dict(header=b[:26], cmode=cmode, res=res, rest=rest, count=cnt, layers=layers, merged=merged, W=W, H=H, nch=nch, mode=MODES.get(mode, mode))

def _resources_without_thumbnail(res):
    """去掉模版里旧的缩略图资源（不然访达里还显示空模版）"""
    out = bytearray(); i = 0
    while i < len(res) - 11 and res[i:i + 4] == b'8BIM':
        rid = struct.unpack('>H', res[i + 4:i + 6])[0]; nl = res[i + 6]; j = i + 7 + nl; j += j % 2
        sz = struct.unpack('>I', res[j:j + 4])[0]; end = j + 4 + sz + (sz % 2)
        if rid not in (0x0409, 0x040C): out += res[i:end]
        i = end
    return bytes(out)

def add_layer(template, out_path, pixels, alpha, rect, name='设计稿', above=0):
    """pixels：(颜色通道数, h, w) 的 uint8，值按 PSD 的写法（CMYK 是 255 = 不上墨，即把 Pillow 的 CMYK 取反）；alpha：(h, w)；rect = (top, left, bottom, right)。
    新图层插在第 above 层（从底往上数，0 是最底层）的上面。"""
    d = read_psd(template); W, H = d['W'], d['H']; ncol = pixels.shape[0]; top, left, bot, right = rect; h, w = bot - top, right - left
    assert pixels.shape[1:] == (h, w) and alpha.shape == (h, w)
    ids = [-1] + list(range(ncol)); datas = [b'\0\0' + alpha.tobytes()] + [b'\0\0' + pixels[i].tobytes() for i in range(ncol)]
    uni = name.encode('utf-16-be'); luni = b'8BIMluni' + struct.pack('>I', 4 + len(uni)) + struct.pack('>I', len(uni) // 2) + uni   # 和模版里的写法一样：字数后面直接是字，不带结尾空字符
    pas = b'\x05Layer' + b'\0\0'                                           # 8 字节：1 + 5 + 2 个补位
    extra = struct.pack('>I', 0) + d['layers'][above]['blend'] + pas + luni
    rec = struct.pack('>iiii', top, left, bot, right) + struct.pack('>H', len(ids)) + b''.join(struct.pack('>hI', i, len(x)) for i, x in zip(ids, datas))
    rec += b'8BIMnorm' + bytes([255, 0, 8, 0]) + struct.pack('>I', len(extra)) + extra
    new = dict(record=rec, raw=datas)
    Ls = d['layers'][:above + 1] + [new] + d['layers'][above + 1:]
    n = abs(d['count']) + 1; info = struct.pack('>h', -n if d['count'] < 0 else n) + b''.join(L['record'] for L in Ls) + b''.join(b''.join(L['raw']) for L in Ls)
    info += b'\0' * ((4 - len(info) % 4) % 4)
    lm = struct.pack('>I', len(info)) + info + d['rest']
    # 合成图：从底往上叠，底是不上墨的白
    comp = np.full((ncol, H, W), 255, np.float32); cover = np.zeros((H, W), np.float32)
    def lay(px, a, r, op=255):
        t, l, b_, r_ = r; t0, l0, b0, r0 = max(t, 0), max(l, 0), min(b_, H), min(r_, W)
        if b0 <= t0 or r0 <= l0: return
        aa = a[t0 - t:b0 - t, l0 - l:r0 - l].astype(np.float32) / 255 * (op / 255)
        for i in range(ncol): comp[i, t0:b0, l0:r0] = comp[i, t0:b0, l0:r0] * (1 - aa) + px[i][t0 - t:b0 - t, l0 - l:r0 - l].astype(np.float32) * aa
        cover[t0:b0, l0:r0] = 1 - (1 - cover[t0:b0, l0:r0]) * (1 - aa)
    for k, L in enumerate(d['layers']):
        if L['visible'] and all(i in L['chan'] for i in range(ncol)):
            t, l, b_, r_ = L['rect']; a = L['chan'].get(-1, np.full((b_ - t, r_ - l), 255, np.uint8)); lay([L['chan'][i] for i in range(ncol)], a, L['rect'], L['opacity'])
        if k == above: lay(pixels, alpha, rect)
    planes = [np.clip(comp[i] + .5, 0, 255).astype(np.uint8) for i in range(ncol)]
    extra_ch = d['nch'] - ncol
    if extra_ch >= 1: planes.append(np.clip(cover * 255 + .5, 0, 255).astype(np.uint8))
    for _ in range(extra_ch - 1): planes.append(np.full((H, W), 255, np.uint8))
    res = _resources_without_thumbnail(d['res'])
    with open(out_path, 'wb') as f:
        f.write(d['header']); f.write(d['cmode']); f.write(struct.pack('>I', len(res)) + res); f.write(struct.pack('>I', len(lm)) + lm)
        f.write(b'\0\0'); [f.write(p.tobytes()) for p in planes]
    return out_path
