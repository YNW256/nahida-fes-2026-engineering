# 人物拆层：从前往后一层层"剥"素材库的人物抠图（大屏229384984.png）。
# - 每个部件的范围用 Codex 拆出来的那张（对齐后）的 alpha，再和原画颜色比一遍：只在颜色对得上的地方算这个部件（Codex 画大了的边不算）。
# - 看得见的像素一律取原画（预乘 alpha 反混合，半透明边也拆得开）；被前面部件挡住的地方用 Codex 补的像素。
# - 外圈白色柔光按"离哪个部件最近"分给各部件，跟着部件动。
# - 静止时所有层叠回去 = 原画（脚本最后自检）。
# python3 decompose.py   → 分层/1x_*.png … 和 _缓存/拆层记录.json
import json
import numpy as np, cv2
from PIL import Image
from common import *
import align

OUT = os.path.join(PACK, '分层')
CR = (1000, 100, 6120, 4250)                       # 工作区（人物外框 1014–6094 × 120–4230 再放一点边）
CW, CH = CR[2] - CR[0], CR[3] - CR[1]

def paste(arr, box):
    """box 坐标（画布）的数组贴进工作区，返回工作区大小的 float32（0–1）"""
    out = np.zeros((CH, CW) + arr.shape[2:], np.float32)
    x0, y0, x1, y1 = box
    sx0, sy0, sx1, sy1 = max(x0, CR[0]), max(y0, CR[1]), min(x1, CR[2]), min(y1, CR[3])
    out[sy0 - CR[1]:sy1 - CR[1], sx0 - CR[0]:sx1 - CR[0]] = arr[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] / 255.
    return out

def codex(name):
    a, box = align.get(name); return paste(a, box)

def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def lab(rgb): return cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)

def glow_fix(R):
    """素材抠图外圈的白色柔光在画布第 309 行被齐齐截断（上面没有光、下面有）：只对柔光（离实心 8 px 外）在截断线下 160 行内渐变过渡"""
    a = R[..., 3]; row = 309 - CR[1]
    solid = (a > .9).astype(np.uint8)
    far = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5) > 8
    above = a[row - 1]
    for k in range(160):
        y = row + k; t = smooth(k, 0, 160)
        sel = far[y]
        a[y, sel] = above[sel] + (a[y, sel] - above[sel]) * t
    R[..., 3] = a
    return R

def main():
    ch = load(CHAR); R = paste(ch, (0, 0, W, H)); R = glow_fix(R)
    Ra = R[..., 3].copy(); Rc = R[..., :3] * Ra[..., None]; Ra0 = Ra.copy()
    O_lab = lab(cv2.GaussianBlur(R[..., :3], (0, 0), 2))
    K = np.ones((CH, CW), np.float32)                # 透过前面各层还能看到多少（1 = 完全露着）
    # ---- 各部件的 Codex 图 ------------------------------------------------------------------------------
    cx = {n: codex(n) for n in ['E1_眉毛', 'H6_叶子发饰', 'H4_金色头饰', 'H1_马尾', 'H2_前发', 'B1_左胳膊', 'B2_右胳膊', 'H5_头顶头饰', 'PL_左披帛', 'PR_右披帛']}
    for n in cx: cx[n][..., 3] = np.clip((cx[n][..., 3] - .04) / .9, 0, 1)   # Codex 的 alpha 在 0.97–1 之间抖成网格：先拉满，免得剩下一层网纹
    # 前发按 Codex 的发缕分区图分五缕（分区图和 H2 输出同一画幅，用 H2 的对齐变换）
    lab_img = np.asarray(Image.open(os.path.join(CX_OUT, 'H2b_发缕分区-1.png')).convert('RGB')).astype(int)
    pal = np.array([[255, 0, 0], [255, 255, 0], [0, 0, 255], [0, 255, 0], [0, 255, 255], [128, 128, 128]])
    lbl = ((lab_img[:, :, None, :] - pal[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8)
    j = jobs()['H2_前发']; A = np.array(json.load(open(os.path.join(CACHE, '对齐记录.json')))['H2_前发']['A'])
    k = j['size'][0] / (j['box'][2] - j['box'][0]); Mc = (np.diag([1 / k, 1 / k, 1]) @ np.vstack([A, [0, 0, 1]]))[:2]
    bw, bh = j['box'][2] - j['box'][0], j['box'][3] - j['box'][1]
    lw = cv2.warpAffine(lbl, Mc, (bw, bh), flags=cv2.INTER_NEAREST, borderValue=5)
    L2 = np.full((CH, CW), 5, np.uint8); x0, y0, x1, y1 = j['box']
    L2[y0 - CR[1]:y1 - CR[1], x0 - CR[0]:x1 - CR[0]] = lw
    hair = cx['H2_前发'][..., 3] > .05
    # 分区图没盖到的前发像素：取最近的一缕
    known = (L2 < 5) & hair
    _, idx = cv2.distanceTransformWithLabels((~known).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(known); lut = np.zeros(idx.max() + 1, np.uint8); lut[idx[ys, xs]] = L2[ys, xs]
    L2 = np.where(hair, lut[idx], 5)
    print('发缕分区和前发的重合：', round(float(((L2 < 5) & known).sum() / max(1, hair.sum())), 3))
    STRANDS = ['头发_头顶', '刘海', '鬓发_左', '胸前长发_左', '鬓发_右']
    for s_i, s_n in enumerate(STRANDS):
        m = cv2.GaussianBlur((L2 == s_i).astype(np.float32), (0, 0), 2.5)
        cx[s_n] = np.concatenate([cx['H2_前发'][..., :3], (cx['H2_前发'][..., 3] * m)[..., None]], -1)
    # 身体底层：Codex 去掉头发 / 胳膊 / 披帛后的两张底图（RGB 灰底）→ 非灰的地方 = 身体
    def base_img(name, grey):
        a, box = align.get(name); rgb = a[..., :3].astype(np.float32)
        body = (np.abs(rgb - grey).max(-1) > 14).astype(np.uint8)
        body = cv2.morphologyEx(body, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        rgba = np.concatenate([rgb, cv2.GaussianBlur(body.astype(np.float32), (0, 0), 1.5)[..., None] * 255], -1)
        inbox = paste(np.full(a.shape[:2] + (1,), 255, np.uint8), box)[..., 0]
        return paste(rgba.astype(np.uint8), box), inbox
    h3, h3in = base_img('H3_头部底图', 129); b3, b3in = base_img('B3_身体底图', 124)
    yy = np.arange(CH)[:, None] + CR[1]
    wh = smooth(-yy.astype(np.float32), -2450, -2200) * h3in      # 2200 行以上用头部底图，2450 以下用身体底图
    wh = np.where(b3in > 0, wh, h3in); wb = (1 - wh) * b3in
    base_cx = (h3 * wh[..., None] + b3 * wb[..., None]) / np.maximum(wh + wb, 1e-6)[..., None]
    inboxes = np.maximum(h3in, b3in)
    # 头部底图里 Codex 自己加了一对白眉毛（原画的眉毛是画在刘海上面的细线，已单独成层）：这块换成 E2 去掉眉毛的版本
    e2, e2box = align.get('E2_底图去眉毛'); e2 = paste(e2, e2box)
    ex = np.zeros((CH, CW), np.float32); x0, y0, x1, y1 = e2box
    ex[y0 - CR[1]:y1 - CR[1], x0 - CR[0]:x1 - CR[0]] = 1
    ex = cv2.GaussianBlur(cv2.erode(ex, np.ones((81, 81), np.uint8)), (0, 0), 15)
    base_cx[..., :3] = base_cx[..., :3] * (1 - ex[..., None]) + e2[..., :3] * ex[..., None]
    cx['身体'] = base_cx
    # ---- 层序（前 → 后） --------------------------------------------------------------------------------
    ORDER = ['E1_眉毛', 'H6_叶子发饰', 'H4_金色头饰', 'H1_马尾', '刘海', '鬓发_左', '胸前长发_左', '鬓发_右', '头发_头顶',
             'B1_左胳膊', 'B2_右胳膊', '身体', 'H5_头顶头饰', 'PL_左披帛', 'PR_右披帛']
    NAME = {'E1_眉毛': '眉毛', 'H6_叶子发饰': '头饰_叶子', 'H4_金色头饰': '头饰_金叶', 'H1_马尾': '马尾', 'B1_左胳膊': '胳膊_左', 'B2_右胳膊': '胳膊_右',
            'H5_头顶头饰': '头饰_头顶双叶', 'PL_左披帛': '披帛_左', 'PR_右披帛': '披帛_右'}
    # 每层实际认领的范围：后面的部件（披帛、头顶双叶）后面再没有东西，往外多认领 25 px，把自己外缘的描线和柔光都带走；
    # 身体在两张底图外面只收"不在任何部件范围（后面部件也按放宽后的范围算）里"的实心像素
    BACK = ['H5_头顶头饰', 'PL_左披帛', 'PR_右披帛']
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (51, 51))
    eff = {n: (cv2.GaussianBlur(cv2.dilate(cx[n][..., 3], ker), (0, 0), 2) if n in BACK else cx[n][..., 3]) for n in ORDER if n != '身体'}
    others = np.max(list(eff.values()), axis=0)
    eff['身体'] = np.maximum(cx['身体'][..., 3], (inboxes < .5) * smooth(Ra0, .5, .7) * (1 - smooth(others, .3, .6)))
    # 外圈柔光的归属：实心像素归最靠前的部件，柔光像素归最近的实心像素所属部件
    S = 4
    small = lambda x: cv2.resize(x, (CW // S, CH // S), interpolation=cv2.INTER_AREA)
    owner = np.full((CH // S, CW // S), 255, np.uint8)
    solid_s = small(Ra) > .6
    for i, n in enumerate(ORDER):
        m = small(eff[n])
        owner[(owner == 255) & solid_s & (m > .5)] = i
    owner[(owner == 255) & solid_s] = ORDER.index('身体')
    lab_ok = owner < 255
    _, idx = cv2.distanceTransformWithLabels((~lab_ok).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(lab_ok); lut = np.zeros(idx.max() + 1, np.uint8); lut[idx[ys, xs]] = owner[ys, xs]
    near = lut[idx]
    rec = {}
    pieces = {}; cmask = {}
    for i, n in enumerate(ORDER):
        X = cx[n]; mc = X[..., 3]; me = eff[n]                              # mc = Codex 画的范围（补画用），me = 实际认领的范围
        glow = cv2.resize(cv2.GaussianBlur((near == i).astype(np.float32), (0, 0), 2), (CW, CH), interpolation=cv2.INTER_LINEAR) * (1 - smooth(Ra, .5, .7))
        if n == '身体':
            mc = me; agree = np.ones_like(mc)
        else:
            d = np.linalg.norm(lab(cv2.GaussianBlur(X[..., :3], (0, 0), 2)) - O_lab, axis=-1)
            # 只在部件边缘 40 px 内查（Codex 把手指、发梢画大了一圈的那种）；部件里面 Codex 重画得颜色不一样也照样认领
            inside = cv2.distanceTransform((mc > .5).astype(np.uint8), cv2.DIST_L2, 5)
            band = 1 - smooth(inside, 20, 40)
            agree = 1 - band * smooth(d, 18, 34) if i < ORDER.index('身体') else np.ones_like(mc)
        m_peel = np.clip(np.maximum(me * agree, glow), 0, 1)
        # 原画在这里还露着多少（K）：露着的部分一律用原画；几乎被前面完全盖住（K < 3%）的地方才垫 Codex 补的像素
        kap = smooth(K, .001, .03); va = kap * m_peel * Ra; hcx = (1 - kap) * mc
        Pc = kap[..., None] * m_peel[..., None] * Rc + ((1 - va) * hcx)[..., None] * X[..., :3]
        Pa = va + (1 - va) * hcx
        # 反混合：剩下的 = (原 - 这层)/(1 - 这层 alpha)
        va = m_peel * Ra
        den = 1 - va; ok = den > 1e-3
        Rc = np.where(ok[..., None], Rc * (1 - m_peel)[..., None] / np.maximum(den, 1e-3)[..., None], 0)   # 被这层完全拿走的像素：剩下 0
        Ra = np.where(ok, Ra * (1 - m_peel) / np.maximum(den, 1e-3), 0)
        K = K * (1 - va)
        nm = NAME.get(n, n)
        hid = (hcx * (mc > .05)).sum()
        rec[nm] = dict(order=i, codex_px=int(hid), visible_px=int((kap * m_peel * Ra).sum()) if False else None)
        pieces[nm] = (Pc, Pa); cmask[nm] = (1 - kap * m_peel * Ra0) * hcx  # 这层里 Codex 像素的权重
        print('剥完', nm, '：Codex 补的像素（按 alpha 计）%d' % hid)
    # 剥完还剩下的零碎（各部件都没认领的像素，主要是零星柔光）：垫到离它最近的那个部件下面，跟着那个部件动（不留不动的残层）
    print('没人认领的剩余 alpha 总量 %.0f px → 并进最近的部件' % (Ra * K).sum())
    nearF = cv2.resize(near, (CW, CH), interpolation=cv2.INTER_NEAREST)
    for i, n in enumerate(ORDER):
        nm = NAME.get(n, n); Pc, Pa = pieces[nm]; w = (nearF == i).astype(np.float32)
        pieces[nm] = (Pc + ((1 - Pa) * w)[..., None] * Rc, Pa + (1 - Pa) * w * Ra)
    # 披帛被胳膊、手、裙子挡住的那几段：Codex 补的形状保留，颜色改用周围看得见的披帛原画颜色往里补（Codex 在这里画进了手和手镯的残影）
    for nm in ('披帛_左', '披帛_右'):
        Pc, Pa = pieces[nm]; hid = cmask[nm] > .5
        ys, xs = np.nonzero(Pa > .02); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        st = np.clip(Pc[y0:y1, x0:x1] / np.maximum(Pa[y0:y1, x0:x1], 1e-3)[..., None], 0, 1)
        hm = (hid[y0:y1, x0:x1] | (Pa[y0:y1, x0:x1] < .5)).astype(np.uint8)          # 要补的 = 被挡的 + 外面透明的（让边缘颜色往外延）
        q = 2; sm = cv2.resize((st * 255).astype(np.uint8), ((x1 - x0) // q, (y1 - y0) // q), interpolation=cv2.INTER_AREA)
        hs = cv2.resize(hm, ((x1 - x0) // q, (y1 - y0) // q), interpolation=cv2.INTER_NEAREST)
        fill = cv2.inpaint(sm, hs, 12, cv2.INPAINT_TELEA)
        fill = cv2.GaussianBlur(fill, (0, 0), 3)
        fill = cv2.resize(fill, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.
        w = np.clip((cmask[nm][y0:y1, x0:x1] - .5) / .45, 0, 1)[..., None]          # 只在完全被挡的地方换色，看得见的边不碰
        st2 = st * (1 - w) + fill * w
        Pc = Pc.copy(); Pc[y0:y1, x0:x1] = st2 * Pa[y0:y1, x0:x1][..., None]; pieces[nm] = (Pc, Pa)
        print(nm, '被挡处改用周围原画颜色补：%d px' % hid.sum())
    # ---- 存图 + 自检 -------------------------------------------------------------------------------------
    os.makedirs(OUT, exist_ok=True)
    comp_c = np.zeros((CH, CW, 3), np.float32); comp_a = np.zeros((CH, CW), np.float32)
    meta = {}
    for i, n in enumerate(reversed(ORDER)):
        nm = NAME.get(n, n); Pc, Pa = pieces[nm]
        comp_c = Pc + comp_c * (1 - Pa[..., None]); comp_a = Pa + comp_a * (1 - Pa)
        st = np.clip(Pc / np.maximum(Pa, 1e-4)[..., None], 0, 1)
        full = np.zeros((H, W, 4), np.uint8)
        full[CR[1]:CR[3], CR[0]:CR[2], :3] = (st * 255 + .5).astype(np.uint8)
        full[CR[1]:CR[3], CR[0]:CR[2], 3] = (np.clip(Pa, 0, 1) * 255 + .5).astype(np.uint8)
        ys, xs = np.nonzero(full[..., 3] > 2)
        z = 40 - ORDER.index(n)                                                # 层号：40 以内，数越大越靠前
        fn = '%02d_%s.png' % (10 + z, nm)
        Image.fromarray(full).save(os.path.join(OUT, fn), compress_level=6)
        meta[nm] = dict(file=fn, z=10 + z, bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], codex_px=rec[nm]['codex_px'])
        print('存', fn, meta[nm]['bbox'])
    R0 = paste(ch, (0, 0, W, H)); R0 = glow_fix(R0)
    oc = R0[..., :3] * R0[..., 3:]
    dc = np.abs(comp_c - oc) * 255; da = np.abs(comp_a - R0[..., 3]) * 255
    print('静止叠回 vs 原画（预乘颜色）：平均 %.3f，99.9%% 分位 %.2f，最大 %.1f；alpha 平均 %.3f 最大 %.1f' % (dc.mean(), np.percentile(dc, 99.9), dc.max(), da.mean(), da.max()))
    json.dump(meta, open(os.path.join(CACHE, '拆层记录.json'), 'w'), ensure_ascii=False, indent=1)
    # 补画蒙版：每层里哪些像素是 Codex 补的（白 = Codex），整张画布的一半分辨率
    md = os.path.join(PACK, 'Codex', '补画蒙版'); os.makedirs(md, exist_ok=True)
    for nm, cm in cmask.items():
        if cm.max() < .05: continue
        full = np.zeros((H, W), np.uint8); full[CR[1]:CR[3], CR[0]:CR[2]] = (np.clip(cm, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(full).resize((W // 2, H // 2), Image.BILINEAR).save(os.path.join(md, '%s.png' % nm))

if __name__ == '__main__':
    main()
