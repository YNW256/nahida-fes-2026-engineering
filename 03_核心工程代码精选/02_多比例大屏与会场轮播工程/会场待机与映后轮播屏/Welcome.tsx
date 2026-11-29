// 欢迎页（整条轮播的第一屏，满屏、底部条收起）：用户 10-23："在最最前面加入欢迎来到线下庆典一类的欢迎页"。
// 第三版（用户："还可以有完成度更高的排版吗，即使用这种最简约的，其实也最好是文字接近居中的感觉？"）：整屏是一枚巨大的入境邮戳——
//   外圈粗环 + 细环，两环之间环形字（本城英文名、欢迎、NAHIDA FES 2026）慢慢转；正中横穿圆心一条深绿燕尾飘带（= 邮戳的日期带），
//   带上奶白反白字「纳西妲生日会·线下庆典」；带上方环内：2026 · 「欢迎来到」，带下方环内：站名「上海站 | 10.24」+ 英文小字——上下两块对称，文字的重心在屏幕正中。
//   背景网点只在圆外、越往四角越密；妲站标（76 高）在左上直接压在网点上（用户："不要这样给妲站logo让位啦"）。主标题字距 +0.075 字号（用户："中间的字间距还可以增加一点点"）。
// 动作：纸飞机沿圆环飞一整圈，把外环画出来，再顺着切线飞出画面；飘带从中间往两边展开、字按顺序弹出；之后环字慢转、飘带上光扫过、整体轻轻浮（10-23 去掉了「盖章」轻压和涟漪：画面里并没有章）。
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {G, G0, G1, CREAM, FY, img, clamp01, lerp, ramp, spring, Rip, ripT, Spark, Sticker, E_SOFT} from './Carousel';
import {Halftone, useImages, cache, covFromImage, addSeal} from './Halftone';
import {useLayoutEffect, useRef} from 'react';
import KVJ from '../public/kv/kv.json';
import {CITIES} from './Credits';

const TAU = Math.PI * 2;
const STATION: Record<string, [string, string]> = {
  generic: ['旅叶知微', ''],          // 通用版：不写站名和日期，只写活动名
  beijing: ['北京站', '10.24'], shanghai24: ['上海站', '10.24'], shanghai2527: ['上海站', '10.25·10.27'],
  hangzhou24: ['杭州站', '10.24'], guangzhou24: ['广州站', '10.24'], guangzhou25: ['广州站', '10.25'],
};
// 几何（px）：圆心 (960, 540)，外环 R 450（粗 16），内环 R 405（细 4），环字在 R 428；飘带 y 445–635、x 200–1720（两端燕尾再各伸 70）
const CX = 960, CY = 540, RO = 450, RI = 405, RT = 428, BAND = {x0: 200, x1: 1720, y0: 447, y1: 633}, TS = 124;

export const WelcomeScreen: React.FC<{t: number; T: number; city: string}> = ({t, T, city}) => {
  const C = CITIES[city], [st, sd] = STATION[city];
  const tPress = 2.55, rp: Rip = {t: tPress, x: CX, y: CY, v: 1400, amp: 0};          // 涟漪关掉（没有盖章这个动作）
  const float = (per: number, ph: number, amp: number) => `translateY(${Math.sin((TAU * t) / per + ph) * amp}px)`;
  // 纸飞机沿外环画一圈：从 200°（左下）顺时针，0.15 → 1.35 秒；然后顺着切线飞出去
  const A0 = (200 * Math.PI) / 180, draw = E_SOFT(clamp01((t - 0.15) / 1.2)), ang = A0 + draw * TAU;
  const out = clamp01((t - 1.35) / 0.7), tan = ang + Math.PI / 2;
  const px = CX + RO * Math.cos(ang) + Math.cos(tan) * out * 900, py = CY + RO * Math.sin(ang) + Math.sin(tan) * out * 900 - out * out * 300;
  const pang = (tan * 180) / Math.PI - out * 25;
  // 盖章：整枚邮戳 2.3 秒轻轻压下（先放大 3% 再回到 1，带一点回弹）
  const pu = t - tPress, press = 1;          // 不再有「盖章」轻压（用户："现在没有章来着，似乎用这个盖章动效不合适"）；pu 留着给光扫用
  const bandE = E_SOFT(clamp01((t - 1.0) / 0.55)), bandClip = (1 - bandE) * CX, tailE = E_SOFT(clamp01((t - 1.55) / 0.45));
  const shine = [4.2, 6.4].map((a) => (t - a) / 1.0).find((u) => u > 0 && u < 1) ?? -1;
  const ringTxt = C.generic ? 'WELCOME TO THE OFFLINE CELEBRATION ✦ NAHIDA FES 2026 ✦ THE 4TH NAHIDA BIRTHDAY FESTIVAL ✦ ' : `${C.en} · ${C.cn} ✦ NAHIDA FES 2026 ✦ THE 4TH NAHIDA BIRTHDAY FESTIVAL ✦ `;          // 环字不再重复下面的英文小字
  const tail = (dir: 1 | -1) => {          // 燕尾：飘带两端后面各折一截深色尾巴
    const x = dir > 0 ? BAND.x1 : BAND.x0, w = 110, y0 = BAND.y0 + 26, y1 = BAND.y1 + 26, n = 46;
    const xo = x + dir * w;
    return `M${x - dir * 40},${y0} L${xo},${y0} L${xo - dir * n},${(y0 + y1) / 2} L${xo},${y1} L${x - dir * 40},${y1} Z`;
  };
  return (
    <AbsoluteFill style={{background: '#f7fce8', ...FY, overflow: 'hidden'}}>
      <Halftone pitch={22} theta={0.5236} drift={[t * 10, -t * 6]} fill="#d3e8a2"
        cov={(x, y) => { const d = Math.hypot(x - CX, y - CY); return clamp01((d - RO - 50) / 520) * 1.15; }}
        mod={(x, y) => { const d = Math.hypot(x - CX, y - CY); return clamp01((t * 1500 - d + 300) / 400) * (1 + 0.22 * Math.sin(TAU * (t / 3) - d / 170) ); }} />
      <Img src={img('dz_g.png')} style={{position: 'absolute', left: 84, top: 60, height: 76, opacity: ramp(t, 0.1, 0.4)}} />
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${CX}px ${CY}px`, transform: `scale(${press}) ${float(6, 0, 4)}`}}>
        {/* 外环、内环、环字、刻度 */}
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <defs><path id="wRing" d={`M${CX - RT},${CY} a${RT},${RT} 0 1 1 ${2 * RT},0 a${RT},${RT} 0 1 1 ${-2 * RT},0`} /></defs>
          <circle cx={CX} cy={CY} r={RO} fill="none" stroke="#a9cf4e" strokeWidth={16} pathLength={1} strokeDasharray={`${draw} 1`} transform={`rotate(${(A0 * 180) / Math.PI} ${CX} ${CY})`} />
          <circle cx={CX} cy={CY} r={RI} fill="none" stroke="#a9cf4e" strokeWidth={4} pathLength={1} strokeDasharray={`${E_SOFT(clamp01((t - 0.45) / 1.0))} 1`} transform={`rotate(${(A0 * 180) / Math.PI + 180} ${CX} ${CY})`} />
          <g transform={`rotate(${-90 + t * 4} ${CX} ${CY})`} opacity={ramp(t, 0.9, 0.5)}>
            <text style={{...FY, fontSize: 22, fill: '#7fae1a', letterSpacing: 3}} dy={8}>
              <textPath href="#wRing" textLength={TAU * RT - 10} lengthAdjust="spacing">{ringTxt + ringTxt}</textPath>
            </text>
          </g>
          {Array.from({length: 72}).map((_, i) => {          // 外环外侧一圈短刻度（齿孔感），跟着外环一起画出来
            const a = A0 + (i / 72) * TAU, on = i / 72 < draw;
            return on ? <line key={i} x1={CX + (RO + 18) * Math.cos(a)} y1={CY + (RO + 18) * Math.sin(a)} x2={CX + (RO + 30) * Math.cos(a)} y2={CY + (RO + 30) * Math.sin(a)} stroke="#c3df85" strokeWidth={4} strokeLinecap="round" /> : null;
          })}
        </svg>
        {/* 带上方：2026 · 欢迎来到 */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 222, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, opacity: ramp(t, 0.6, 0.4), transform: `translateY(${(1 - ramp(t, 0.6, 0.6)) * -12}px) ${ripT(t, rp, CX, 240)}`}}>
          <span style={{width: 40, height: 3, background: '#b9d47a', borderRadius: 2}} /><span style={{fontSize: 30, letterSpacing: '.3em', paddingLeft: '.3em', color: '#7fae1a'}}>2026</span><span style={{width: 40, height: 3, background: '#b9d47a', borderRadius: 2}} />
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 292, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22, opacity: ramp(t, 0.75, 0.4), transform: `translateY(${(1 - ramp(t, 0.75, 0.6)) * -14}px) ${ripT(t, rp, CX, 340)}`}}>
          <img src={img('leaf.svg')} style={{width: 32, height: 32}} />
          <span style={{fontSize: 86, color: G0, letterSpacing: '.14em', paddingLeft: '.14em', lineHeight: 1, whiteSpace: 'nowrap'}}>欢迎来到</span>
          <img src={img('leaf.svg')} style={{width: 32, height: 32}} />
        </div>
        {/* 燕尾飘带 + 主标题 */}
        {/* 燕尾：飘带展开到头之后才从两端滑出来 */}
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', transform: ripT(t, rp, CX, CY)}}>
          {[-1, 1].map((d) => <path key={d} d={tail(d as 1 | -1)} fill={G0} transform={`translate(${-d * (1 - tailE) * 150} 0)`} opacity={ramp(t, 1.55, 0.06)} />)}
        </svg>
        {/* 飘带从中间往两边揭开（裁切，不压扁） */}
        <div style={{position: 'absolute', inset: 0, clipPath: `inset(-60px ${bandClip}px -60px ${bandClip}px)`, transform: ripT(t, rp, CX, CY), opacity: ramp(t, 1.0, 0.1)}}>
          <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
            <defs><linearGradient id="wBand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#86b80e" /><stop offset="1" stopColor={G1} /></linearGradient></defs>
            <rect x={BAND.x0} y={BAND.y0} width={BAND.x1 - BAND.x0} height={BAND.y1 - BAND.y0} rx={22} fill="url(#wBand)" style={{filter: 'drop-shadow(0 12px 18px rgba(60,100,8,.3))'}} />
            <rect x={BAND.x0 + 12} y={BAND.y0 + 12} width={BAND.x1 - BAND.x0 - 24} height={BAND.y1 - BAND.y0 - 24} rx={14} fill="none" stroke="rgba(247,252,232,.6)" strokeWidth={2.4} strokeDasharray="10 8" />
          </svg>
          {shine >= 0 ? <div style={{position: 'absolute', left: BAND.x0, top: BAND.y0, width: BAND.x1 - BAND.x0, height: BAND.y1 - BAND.y0, borderRadius: 22, mixBlendMode: 'screen',
            background: `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-20, 120, shine) - 8}%, rgba(255,255,230,.45) ${lerp(-20, 120, shine)}%, rgba(255,255,255,0) ${lerp(-20, 120, shine) + 8}%)`}} /> : null}
        </div>
        <Sticker text="纳西妲生日会·线下庆典" size={TS} t={t} a={1.45} step={0.045} variant="cream" gap={0.06} style={{position: 'absolute', left: 0, width: 1920, top: CY - TS * 0.62, justifyContent: 'center', transform: ripT(t, rp, CX, CY)}} />
        {/* 带下方：站名 + 英文小字 */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 690, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 24, color: G0, whiteSpace: 'nowrap', opacity: ramp(t, 2.0, 0.4), transform: `translateY(${(1 - ramp(t, 2.0, 0.6)) * 14}px) ${ripT(t, rp, CX, 730)}`}}>
          <span style={{fontSize: 66, lineHeight: 1, letterSpacing: '.06em'}}>{st}</span>
          {sd ? <><span style={{width: 3, height: 52, background: '#b9d47a', borderRadius: 2}} /><span style={{fontSize: 58, lineHeight: 1, color: G1}}>{sd}</span></> : null}
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 796, textAlign: 'center', fontSize: 22, letterSpacing: '.34em', paddingLeft: '.34em', color: '#8fb34a', whiteSpace: 'nowrap', opacity: ramp(t, 2.2, 0.5), transform: ripT(t, rp, CX, 800)}}>WELCOME, TRAVELER</div>
      </div>
      {/* 纸飞机（画外环的笔尖） */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}>
        {t > 0.1 && out < 1 ? <g transform={`translate(${px} ${py}) rotate(${pang}) scale(16)`}><path d="M2.6,0 L-2.6,-1.6 L-1.2,.1 L-1.6,1.6 Z" fill={G1} /><path d="M2.6,0 L-1.2,.1" stroke={CREAM} strokeWidth={0.16} /></g> : null}
        {[[CX - RO - 70, CY - 300, 16, 0], [CX + RO + 80, CY + 290, 12, 1.5], [CX + RO + 40, CY - 330, 9, 2.6]].map(([x, y, r, ph], i) => {
          const k = 0.5 + 0.5 * Math.sin(T * 2.2 + ph * 2);
          return <Spark key={i} x={x} y={y} r={r * (0.6 + 0.5 * k) * ramp(t, tPress - 0.2 + i * 0.1, 0.3)} col={i === 1 ? '#ffe57a' : G} rot={T * 25} o={0.7 + 0.3 * k} />;
        })}
      </svg>
      {[{f: 'bf2.png', ph: 0, x0: 1690, y0: 150, w: 70}, {f: 'bf3.png', ph: 2.3, x0: 180, y0: 860, w: 58}].map((b, i) => {
        const flap = 0.62 + 0.38 * (0.5 + 0.5 * Math.cos(TAU * T / 0.9 + i));          // 蝴蝶扇翅：用户"频率和幅度都可以再小一点"——周期 0.45 → 0.9 秒、最窄 0.35 → 0.62
        return <Img key={i} src={staticFile('kv/' + b.f)} style={{position: 'absolute', left: b.x0 + Math.sin(t * 0.42 + b.ph) * 20, top: b.y0 + Math.sin(t * 0.84 + b.ph) * 12, width: b.w, opacity: ramp(t, 1.4 + i * 0.3, 0.5), transform: `rotate(${Math.sin(t * 0.6 + b.ph) * 6}deg) scaleX(${flap})`}} />;
      })}
    </AbsoluteFill>
  );
};

// 网点转场：一片网点从左往右长满（盖住上一屏），换画面，再从左往右缩没（露出下一屏）。和主视觉的网点同一套 30° 网格
export const DotsWipe: React.FC<{p: number; color?: string}> = ({p, color = G}) => {
  const grow = p < 0.5, q = grow ? p / 0.5 : (p - 0.5) / 0.5;
  return (
    <Halftone pitch={44} theta={0.5236} fill={color} maxR={0.76}
      cov={(x, y) => { const s = (x / 1920) * 0.55 + (y / 1080) * 0.15; return grow ? clamp01((q * 1.7 - s) / 1.0) : clamp01(1 - (q * 1.7 - s) / 1.0); }} />
  );
};

// 「钻进网点」转场（欢迎页 → 动态主视觉）：用户 10-23："这个网点转场看起来还不够酷hhh，有没有炫技的方法增强一些视觉表现力？"
//   前段（p 0–0.45）：欢迎页往邮戳中心猛推、变虚；一圈超大网点（间距 200 px）从主视觉的焦点往外炸开铺满全屏，边铺边转（扭到 25°），最前沿那圈是亮绿；
//   后段（p 0.45–1）：镜头往后拉——同一片网格绕焦点缩小到主视觉网点的间距（12.65 px，缩小 15.8 倍）、转回 0°，
//   每个点缩到它在宣发图里的覆盖率、颜色从绿渐变成原画背景（source-in 取色），最后和主视觉自己的网点逐点重合（同物接）；人物和标题从网点缝里露出来。
// 用户 10-23："四叶印转场看起来有点突然，还可以更优雅一些吗，调一调非线性曲线？"——拉长到 2.6 秒，按秒排（τ = p × 2.6）：
//   欢迎页 0–1.3 慢起慢收地推近（缓入缓出），1.0 后才开始虚；四叶印 0.1–1.15 从焦点往外长（缓入缓出三次），边长边把 22° 的扭转慢慢退掉（缓出）；
//   浅黄绿底 0.55–1.0 渐显；1.15–1.4 整片停住、大四叶印 0.75–1.25 轻轻落定（回弹 4%）；1.3 换画面；
//   四叶印 1.35–2.7 从焦点往外缩走（正弦缓入缓出，前沿匀速推开）、大四叶印 1.35–1.85 缩没；主视觉整屏 1.3–2.8 从 1.12 倍长拖尾地拉回（四次缓出）。总长 2.8 秒
export const ZOOM_D = 2.8, ZOOM_SPLIT = 1.3 / 2.8;
const ioCubic = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const oCubic = (x: number) => 1 - Math.pow(1 - x, 3);
const ioSine = (x: number) => (1 - Math.cos(Math.PI * x)) / 2;          // 最高速度只有平均的 1.57 倍（三次是 3 倍），开洞不会一下子冲开
const seg = (tau: number, a: number, b: number) => clamp01((tau - a) / (b - a));
export const zoomPull = (p: number) => 1 + 0.12 * Math.pow(1 - seg(p * ZOOM_D, 1.3, 2.8), 4);          // 四次缓出：先快后慢、长拖尾          // 主视觉整屏拉回
// mode 'over'：画在最上层的绿网点（前段从焦点往外铺满、后段从焦点往外依次缩没，把下面揭开）；
// mode 'under'：画在主视觉人物下面的取色网点（只在后段）——网格连同原画一起绕焦点从 15.8 倍缩回 1 倍、转回 0°，最后和主视觉自己的网点逐点重合
export const ZoomDots: React.FC<{p: number; mode?: 'over' | 'under'}> = ({p, mode = 'over'}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const L = (KVJ as unknown as {lattice: {pitch: number; theta: number; ou: number; ov: number}}).lattice;
  const ready = useImages([staticFile('kv/dots_cov.png'), staticFile('kv/dots_bg.jpg')]);
  useLayoutEffect(() => {
    const cv = ref.current; if (!cv || !ready) return;
    const g = cv.getContext('2d')!, W = 1920, H = 1080; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H);
    if (mode === 'under' && p < ZOOM_SPLIT) return;
    // 用户 10-23："中间的全绿色看起来有点单调"——铺满时不再融成一片：底下垫浅黄绿，深绿点留四角星缝（双色半调），点从中心往外由亮到深
    const tau = p * ZOOM_D, peak = mode === 'over' ? Math.min(seg(tau, 0.55, 1.0), 1 - seg(tau, 1.35, 1.8)) : 0;
    const A = {x: 1150, y: 470}, s = L.pitch, K0 = 200 / s;
    // 用户 10-23："这个地方的转场其实可以全用四叶印呀"——每个网格点画成规范的四叶印（宽瓣矢量）；铺满时四叶印对齐网格、宽度刚好一格，排成整齐的一片
    // 前段：从焦点往外一圈圈长出来、边长边转（长满时转正）；后段：网格不缩放（整屏一起往后拉在 Carousel 里做），四叶印从焦点往外依次缩走
    const gp = seg(tau, 0.1, 1.15), g_ = ioCubic(gp), eo = ioSine(seg(tau, 1.35, 2.7));
    const k = K0, phi = ((22 * (1 - oCubic(gp))) * Math.PI) / 180, R = g_ * 1950, rf = -380 + eo * 1800;
    const c0 = Math.cos(L.theta), s0 = Math.sin(L.theta), cp = Math.cos(phi), sp = Math.sin(phi);
    const toUV = (x: number, y: number) => { const dx = (x - A.x) / k, dy = (y - A.y) / k, rx = dx * cp + dy * sp + A.x, ry = -dx * sp + dy * cp + A.y; return [(rx * c0 + ry * s0) / s, (-rx * s0 + ry * c0) / s]; };
    const cs = [[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => toUV(x, y));
    const i0 = Math.floor(Math.min(...cs.map((q) => q[0]))) - 2, i1 = Math.ceil(Math.max(...cs.map((q) => q[0]))) + 2, j0 = Math.floor(Math.min(...cs.map((q) => q[1]))) - 2, j1 = Math.ceil(Math.max(...cs.map((q) => q[1]))) + 2;
    const sc = s * k, base = L.theta + phi;
    const main = new Path2D(), rim = new Path2D();
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
      const u = (i + L.ou) * s, v = (j + L.ov) * s, lx = u * c0 - v * s0, ly = u * s0 + v * c0;
      const dx = (lx - A.x) * k, dy = (ly - A.y) * k, x = A.x + dx * cp - dy * sp, y = A.y + dx * sp + dy * cp;
      if (x < -sc || x > W + sc || y < -sc || y > H + sc) continue;
      const d = Math.hypot(x - A.x, y - A.y);
      let c: number, isRim = false;
      if (tau < 1.35) { c = clamp01((R - d) / 320); isRim = c > 0 && c < 0.85; }
      else { c = clamp01((d - rf) / 380); isRim = c > 0 && c < 0.6; }          // 退场前沿 rf 从焦点匀匀推出去（随 eo 从 0 开始，不再一上来就开大洞）
      if (c < 0.02) continue;
      const w = sc * 0.97 * Math.sqrt(c), spin = (1 - c) * (((i + j) & 1) ? 1.2 : -1.2);          // 小的时候在转，长满时转正对齐网格
      addSeal(isRim ? rim : main, x, y, w, base + spin);
    }
    if (mode === 'over') {
      const bgA = seg(tau, 0.55, 1.0);
      if (bgA > 0) {          // 浅黄绿底：前段渐显；后段跟着四叶印从焦点往外开洞（洞边羽化），洞里就是主视觉——不再整片半透明盖在上面
        const rh = Math.max(0, rf + 60);
        const bg = g.createRadialGradient(A.x, A.y, Math.max(0, rh - 60), A.x, A.y, rh + 140);
        bg.addColorStop(0, 'rgba(228,245,168,0)'); bg.addColorStop(0.3, 'rgba(228,245,168,1)'); bg.addColorStop(1, 'rgba(190,222,96,1)');
        g.globalAlpha = bgA; g.fillStyle = rh > 0 ? bg : (() => { const b0 = g.createRadialGradient(A.x, A.y, 0, A.x, A.y, 1400); b0.addColorStop(0, '#e4f5a8'); b0.addColorStop(1, '#b9dc5a'); return b0; })(); g.fillRect(0, 0, W, H); g.globalAlpha = 1;
      }
      const gr = g.createRadialGradient(A.x, A.y, 0, A.x, A.y, 1300); gr.addColorStop(0, '#8cc41a'); gr.addColorStop(0.5, G1); gr.addColorStop(1, G0);
      g.fillStyle = gr; g.fill(main, 'evenodd'); g.fillStyle = '#c4e36a'; g.fill(rim, 'evenodd');
      // 中心四叶印定格：铺满那一刻奶白四叶印旋转弹出，镜头往后拉时跟着缩成一个点
      const sIn = seg(tau, 0.75, 1.25), sOut = seg(tau, 1.35, 1.85), ss = oCubic(sIn) * (1 + 0.04 * Math.sin(Math.PI * sIn)) * (1 - ioCubic(sOut));
      if (ss > 0.01) {
        const rot = (1 - oCubic(sIn)) * -1.2 + ioCubic(sOut) * 0.9, leaf = new Path2D();
        addSeal(leaf, A.x, A.y, 330 * ss, rot);          // 规范的四叶印矢量（宽瓣），镂空处透出下面的网点
        g.save(); g.shadowColor = 'rgba(40,70,5,.35)'; g.shadowBlur = 24; g.shadowOffsetY = 8; g.fillStyle = CREAM; g.fill(leaf, 'evenodd'); g.restore();
      }
      return;
    }
    // under：点里透出原画背景，原画按同一个变换（绕 A 转 φ、放大 k）画上去——网点和画一起缩回来
    g.fillStyle = '#000'; g.fill(main); g.globalCompositeOperation = 'source-in';
    g.setTransform(k * cp, k * sp, -k * sp, k * cp, A.x - k * (cp * A.x - sp * A.y), A.y - k * (sp * A.x + cp * A.y));
    g.drawImage(cache[staticFile('kv/dots_bg.jpg')], 0, 0, W, H);
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over';
  });
  return <canvas ref={ref} width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, pointerEvents: 'none'}} />;
};
const lerpN = (a: number, b: number, k: number) => a + (b - a) * k;
// 前段里欢迎页本身：往邮戳中心推、变虚
export const zoomInStyle = (p: number): React.CSSProperties => { const tau = p * ZOOM_D, a = ioCubic(seg(tau, 0, 1.3)), b = seg(tau, 0.8, 1.3); return {transformOrigin: '960px 540px', transform: `scale(${1 + 0.35 * a})`, filter: `blur(${b * b * 6}px)`}; };
