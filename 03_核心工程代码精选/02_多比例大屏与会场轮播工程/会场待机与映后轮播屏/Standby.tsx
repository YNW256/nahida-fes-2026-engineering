// 会场轮播里的两块待机画面（满屏，底部条收起）。用户 10-23："现在可以构思并可以再接入更多待机画面啦，比如动态的主视觉图、动态的大屏图"。
// ① 动态主视觉 KVScreen：用户的「主视觉图宣发 16-9（浅色）」拆回图层（../../待机画面/make_kv.py）：重新生成的半调底 → 人物（原画分层摇摆序列）→ 八只蝴蝶（原画分层，各自扇翅、绕原位画 8 字）
//    → 手写标题「旅叶知微」（毛笔一样从左往右写出来）、「2026 纳西妲生日会」胶囊、妲站标、插画署名。镜头慢慢推近，人物比底图推得快一点（视差）。
// ② 动态大屏 DPScreen：用户做的全国商场大屏动效（4K60 有字版，24 秒循环）转成 1080p60，原样整段播一遍。
import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Loop, Sequence, staticFile} from 'remotion';
import {FY, clamp01, lerp, ramp, spring, E_SOFT} from './Carousel';
import {Halftone, covFromImage} from './Halftone';
import KV from '../public/kv/kv.json';

const kv = (n: string) => staticFile('kv/' + n);
const TAU = Math.PI * 2;
type BF = {n: number; x: number; y: number; w: number; h: number; pivot: number[]; axis: number; motion: {flap_period: number; flap_min: number; loop_period: number; fly_px: number[]; tilt_deg: number; phase: number}};

export const KVScreen: React.FC<{t: number; T: number}> = ({t, T}) => {
  // 镜头：16 秒里从 1.0 推到 1.035（以人物胸口为中心）；人物层多推 0.6%（视差）
  const push = E_SOFT(clamp01(t / 16)), z = 1 + 0.035 * push, zf = z + 0.006 * push;
  const O = {x: 1150, y: 470};
  const F = KV.fig as {box: number[]; scale: number};
  const fx = (F.box[0] * 0.6 + 327) * 0.5, fy = (F.box[1] * 0.6 + 106) * 0.5, fs = 0.3 / F.scale;
  const frame = Math.floor((((T * 60) % 240) + 240) % 240);
  // 彩蛋①「10.27」轮流在四处网点淡没的边缘浮现又消失（用户："10.27彩蛋可以出现在多个位置（消失并出现再消失再出现）"）：每处 2.6 秒，中间空 0.4 秒
  const EGGS = [{a: 3.0, x: 570, y: 262}, {a: 6.0, x: 1690, y: 688}, {a: 9.0, x: 1490, y: 870}, {a: 12.0, x: 1760, y: 100}];
  const eggAt = (tt: number) => { for (const e of EGGS) { const u = (tt - e.a) / 2.6; if (u > 0 && u < 1) return {e, env: Math.pow(Math.sin(Math.PI * u), 2)}; } return null; };
  const egg0 = eggAt(t);
  const LT = (KV as unknown as {lattice: {pitch: number; theta: number; ou: number; ov: number}}).lattice;
  // 用户 10-23："角色可以有一点点轻微的晃动，标题有一点点很轻微的漂浮"——整个人绕脚底轻轻摆（4 秒，和马尾同周期）；标题、胶囊、标识各自慢慢上下浮（错开相位）
  const sway = `translateY(${Math.sin((TAU * T) / 4) * 4}px) rotate(${Math.sin((TAU * T) / 4 + 0.7) * 0.45}deg)`;
  const float = (per: number, ph: number, amp: number) => `translateY(${Math.sin((TAU * t) / per + ph) * amp}px) rotate(${Math.sin((TAU * t) / (per * 1.4) + ph) * 0.3}deg)`;
  const bfK = 0.28;          // 8 字飞的幅度（10-23 用户：蝴蝶运动幅度和速度再降低——0.5 → 0.28，周期 4 → 8 秒）
  // 标题：0.5 秒起从左往右写出来（一道软边遮罩扫过，1.4 秒），之后 7.5 秒、13 秒各有一道光扫过
  const tw = clamp01((t - 0.5) / 1.4), wipe = lerp(-12, 112, E_SOFT(tw));
  const sw = [7.5, 13.0].map((a) => (t - a) / 1.1).find((u) => u > 0 && u < 1) ?? -1;
  const pill = spring(t, 1.5, 1.6, 0.75);
  return (
    <AbsoluteFill style={{background: '#fff', overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${O.x}px ${O.y}px`, transform: `scale(${z})`}}>
        {/* 半调网点逐帧画（Halftone.tsx）：覆盖率和取色都来自宣发图本身；入场从她身后往外长出来，之后一道道波纹从她身边往外荡、整片网点沿网格方向慢慢流动 */}
        <Halftone pitch={LT.pitch} theta={LT.theta} ou={LT.ou} ov={LT.ov} covSrc="kv/dots_cov.png" imgSrc="kv/dots_bg.jpg" preload={['kv/egg_1027_c.png']} cov={() => 1} drift={[Math.max(0, t - 1.2) * 9, -Math.max(0, t - 1.2) * 5]}
          mod={(x, y) => { const d = Math.hypot(x - 1150, y - 470); return clamp01(((t + 0.25) * 1400 - d + 120) / 340) * (1 + 0.17 * ramp(t, 1.1, 1.2) * Math.sin(TAU * (t / 3.4) - d / 150)); }}          // 网点在原位从她身后往外长出来（转场的四叶印同时往外缩走；不单独缩放背景，用户："前景不变背景缩放的感觉非常非常糟糕"）
          post={(c, x, y) => {          // 彩蛋①：原本几乎看不见的小点长大拼出「10.27」——只改点的大小，颜色是原画背景本身
            if (!egg0 || Math.abs(x - egg0.e.x) > 170 || Math.abs(y - egg0.e.y) > 60) return c;
            const m = covFromImage(staticFile('kv/egg_1027_c.png'), 1920, 1080)(x - egg0.e.x + 960, y - egg0.e.y + 540); return c + egg0.env * m * Math.max(0, 0.86 - c);
          }}
          seal={(i, j, c, x, y) => {          // 彩蛋②：十来颗点其实是四叶印，平时慢转；波纹经过时转得快一下
            const h = Math.abs(Math.sin(i * 12.9898 + j * 78.233) * 43758.5453) % 1; if (h > 0.0045 || c < 0.3 || c > 0.9) return null;
            const d = Math.hypot(x - 1150, y - 470), w = Math.max(0, Math.sin(TAU * (t / 3.4) - d / 150));
            return h * 1000 + t * 0.6 + Math.pow(w, 6) * 1.6;
          }} />          {/* 入场交给「钻进网点」转场（Welcome.tsx ZoomDots），转场最后一帧和这里逐点重合 */}
      </div>
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${O.x}px ${O.y}px`, transform: `scale(${zf})`}}>
        <div style={{position: 'absolute', inset: 0, transformOrigin: '1170px 1000px', transform: sway}}>
          <Img src={kv(`fig/${String(frame).padStart(4, '0')}.webp`)} style={{position: 'absolute', left: fx, top: fy, width: 1422 * fs, maxWidth: 'none'}} />
        </div>
        {(KV.bf as BF[]).map((b) => {
          const m = b.motion, ph = m.phase;
          const fmin = 1 - (1 - m.flap_min) * 0.58, f = fmin + (1 - fmin) * (0.5 + 0.5 * Math.cos(TAU * (T / (m.flap_period * 2) + ph)));          // 扇翅周期 ×2、幅度 ×0.58（用户：频率和幅度都再小一点）
          const u = TAU * (T / (m.loop_period * 2) + ph), k = 0.6 * 0.5 * bfK;
          const dx = m.fly_px[0] * k * Math.sin(u), dy = m.fly_px[1] * k * Math.sin(2 * u), tilt = m.tilt_deg * 0.6 * Math.cos(u);
          const enter = b.n === 1 ? 1 : spring(t, 0.3 + (b.n % 4) * 0.12, 1.4, 0.7);
          return (
            <Img key={b.n} src={kv(`bf${b.n}.png`)} style={{position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h, maxWidth: 'none', transformOrigin: `${b.pivot[0]}px ${b.pivot[1]}px`, opacity: b.n === 1 ? 1 : clamp01(enter * 1.4),
              transform: `translate(${dx + (1 - enter) * (b.x > 960 ? 160 : -160)}px, ${dy + (1 - enter) * 60}px) rotate(${b.axis + tilt}deg) scaleX(${f}) rotate(${-b.axis}deg)`}} />
          );
        })}
      </div>
      {/* 标题、胶囊、标识不跟镜头推（版式层） */}
      <div style={{position: 'absolute', left: KV.title.x, top: KV.title.y, width: KV.title.w, height: KV.title.h, transform: float(5.2, 0, 6),
        WebkitMaskImage: `linear-gradient(100deg, #000 ${wipe - 10}%, transparent ${wipe + 10}%)`}}>
        <Img src={kv('title.png')} style={{width: '100%', height: '100%'}} />
        {sw >= 0 ? <div style={{position: 'absolute', inset: 0, WebkitMaskImage: `url(${kv('title.png')})`, WebkitMaskSize: '100% 100%', background: `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-30, 130, sw) - 12}%, rgba(236,255,190,.85) ${lerp(-30, 130, sw)}%, rgba(255,255,255,0) ${lerp(-30, 130, sw) + 12}%)`}} /> : null}
      </div>
      <div style={{position: 'absolute', left: 296, top: 761, width: 456, height: 49, borderRadius: 999, overflow: 'hidden', opacity: ramp(t, 1.5, 0.3), transform: `translateX(${(1 - pill) * -40}px) ${float(5.2, -0.9, 4)}`,
        background: 'linear-gradient(90deg, rgba(196,226,150,.5), rgba(255,255,255,.72) 55%, rgba(255,255,255,.78))', backdropFilter: 'blur(3px)', boxShadow: 'inset 0 2px 0 rgba(255,255,255,.9), inset 0 -1.5px 0 rgba(150,190,80,.35)'}}>
        <div style={{position: 'absolute', left: 58, top: 0, bottom: 0, display: 'flex', alignItems: 'center', ...FY, fontVariationSettings: "'wght' 400, 'BEVL' 100", fontSize: 25, letterSpacing: '.3em', color: '#5d9a12', whiteSpace: 'nowrap'}}>2026 纳西妲生日会</div>
      </div>
      <Img src={kv('logo.png')} style={{position: 'absolute', left: KV.logo.x, top: KV.logo.y, width: KV.logo.w, height: KV.logo.h, opacity: ramp(t, 0.2, 0.4), transform: float(6, 1.7, 2.5)}} />
      <div style={{position: 'absolute', left: 33, top: 1008, ...FY, fontVariationSettings: "'wght' 400, 'BEVL' 100", fontSize: 17, letterSpacing: '.18em', color: '#c9dea2', whiteSpace: 'nowrap'}}>插画 @主视觉画师</div>
    </AbsoluteFill>
  );
};

// 动态大屏：从 startFrame（合成里的绝对帧）起播，24 秒循环
export const DPScreen: React.FC<{startFrame: number}> = ({startFrame}) => (
  <AbsoluteFill style={{background: '#4f7d12'}}>
    <Sequence from={startFrame} layout="none">
      <Loop durationInFrames={24 * 60} layout="none">
        <OffthreadVideo src={staticFile('video/dp_1080p60.mp4')} muted style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
      </Loop>
    </Sequence>
  </AbsoluteFill>
);

// ③ 抬头沉浸 TTScreen（用户 10-23："需要哦，加油加油，需要努力优化画面，提高表现力～"——问的是长沙大屏那两套调优过的立绘动效，旅行箱已经在用，抬头补一块）
// 原画（02插画/线下活动大屏原图/大屏2.psd）拆成景深：背景 → 抬头（长沙大屏调优版摇摆，8 秒循环）→ 光柱 → 光斑 / 微尘 → 前景虚化叶（三块）→ 标题组（长沙大屏总构图那组：逐字手写「纳西妲生日快乐」+ 金色花体 + 日期丝带）
// 开场像拨开树叶找到她：前景叶从画面里往两边散开、镜头往后拉、焦点由虚到实、光斑亮一下；之后待机：她摇摆、微尘闪着往上飘、光斑漂、前景叶晃（9.5 秒来一阵风）、镜头慢慢推近（三层视差）
import TT from '../public/tt/tt.json';
import TTT from '../public/tt/title.json';
import TTF from '../public/tt/fig/位置.json';
const tt = (n: string) => staticFile('tt/' + n);
type Pt = {x: number; y: number; r: number; a: number; c: string};
const hash = (k: number) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
export const TT_TITLE = {x: 1300, y: 52, w: 600};          // 标题组位置（右上，背景亮叶子上；标题组自带奶白粗边 + 深绿细边，压得住）

export const TTScreen: React.FC<{t: number; T: number}> = ({t, T}) => {
  const K_ = (TT as {k: number}).k, HD = (TT as {head: number}).head, V = (TT as {view: number[]}).view;
  // 开场 0–2.4 秒：镜头从推近 + 前景叶合拢 拉到原位；焦点 0.2–1.8 秒由虚到实
  const op = clamp01(t / 2.4), oe = 1 - Math.pow(1 - op, 3), focus = E_SOFT(clamp01((t - 0.2) / 1.6));
  const idle = E_SOFT(clamp01((t - 2.4) / 15.6));
  // 用户 10-23："抬头版本的动态效果可以再增加至少一倍，让画面看起来更灵动"——推近、视差、晃动、风、微尘、光斑都放到两倍以上，另加飘叶和蝴蝶
  const zb = lerp(1.1, 1, oe) + 0.045 * idle, zf = lerp(1.15, 1, oe) + 0.095 * idle, zg = lerp(1.5, 1, oe) + 0.17 * idle;
  const cam = (k: number) => `translate(${Math.sin((TAU * T) / 9) * 14 * k}px, ${Math.sin((TAU * T) / 7 + 1) * 8 * k}px)`;          // 镜头轻晃，前景动得多、背景动得少
  const O = {x: 860, y: 430};          // 镜头中心：她的脸
  const box = (TTF as {box: number[]; scale: number}).box, fs = K_ / (TTF as {scale: number}).scale;
  const frame = Math.floor((((T * 60) % 480) + 480) % 480);
  // 阵风：5 秒、11.5 秒各一阵，2.5 秒衰减
  const gustAt = (a: number) => { const u = t - a; return u > 0 ? Math.exp(-u * 1.2) * Math.sin(u * 5.6) * 7 : 0; };
  const gust = gustAt(5.0) + gustAt(11.5);
  const leafSway = (ph: number, per: number) => Math.sin((TAU * T) / per + ph) * 2.6 + Math.sin((TAU * T) / (per * 0.43) + ph * 2) * 0.8 + gust;
  const FG = (TT as {fg: Record<string, {x: number; y: number; w: number; h: number}>}).fg;
  const fgOff: Record<string, [number, number, number]> = {fg_left: [260, -60, 3.7], fg_right: [-300, 40, 4.3], fg_top: [200, 120, 5.1]};          // 开场时前景叶往画面里合拢多少；摇摆周期
  const bloom = Math.exp(-Math.pow((t - 1.9) / 0.45, 2));
  const tp = TTT as {w: number; parts: {role: string; svg: string; ax: number; ay: number; i: number}[]};
  const su = TT_TITLE.w / tp.w;
  const sweep = [8.2, 14.0].map((a) => (t - a) / 1.2).find((u) => u > 0 && u < 1) ?? -1;
  return (
    <AbsoluteFill style={{background: '#203a08', overflow: 'hidden'}}>
      {/* 背景 */}
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${O.x}px ${O.y}px`, transform: `${cam(0.35)} scale(${zb})`, filter: `blur(${(1 - focus) * 5}px)`}}>
        <Img src={tt('bg.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
      </div>
      {/* 光柱：从右上斜下来（原画光从右上来），三道慢慢明暗 */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, mixBlendMode: 'screen', opacity: 0.55}}>
        <defs>
          <linearGradient id="ttRay" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fbffd8" stopOpacity=".55" /><stop offset="1" stopColor="#fbffd8" stopOpacity="0" /></linearGradient>
          <filter id="ttRayBlur"><feGaussianBlur stdDeviation="18" /></filter>
        </defs>
        {[0, 1, 2].map((i) => {
          const a = 0.3 + 0.55 * Math.pow(0.5 + 0.5 * Math.sin((TAU * T) / (4.2 + i * 1.3) + i * 2), 1.5), x = 1500 - i * 230 + Math.sin(T * 0.35 + i) * 80;
          return <path key={i} d={`M${x} -40 L${x + 90 + i * 30} -40 L${x - 520} 1120 L${x - 700 - i * 40} 1120 Z`} fill="url(#ttRay)" opacity={a * (0.6 + 0.6 * bloom)} filter="url(#ttRayBlur)" />;
        })}
      </svg>
      {/* 抬头 */}
      <div style={{position: 'absolute', inset: 0, transformOrigin: `${O.x}px ${O.y}px`, transform: `${cam(0.6)} scale(${zf})`, filter: `blur(${(1 - focus) * 2.5}px)`}}>
        <Img src={tt(`fig/${String(frame).padStart(4, '0')}.webp`)} style={{position: 'absolute', left: (box[0] - V[0]) * K_, top: (box[1] - V[1]) * K_, width: 1832 * fs, maxWidth: 'none'}} />
      </div>
      {/* 光斑（原画图层 12，颜色减淡 → 用 screen 叠）：慢慢漂、呼吸，焦点到位时亮一下 */}
      <div style={{position: 'absolute', inset: 0, mixBlendMode: 'screen'}}>
        {((TT as {bokeh: Pt[]}).bokeh).map((b, i) => {
          const dx = Math.sin(T * 0.4 + i * 1.7) * 60, dy = Math.cos(T * 0.33 + i) * 40 - idle * 50, br = (0.6 + 0.4 * Math.sin(T * 1.4 + i * 2.1)) * (1 + 1.8 * bloom);
          return <div key={i} style={{position: 'absolute', left: b.x - b.r + dx, top: b.y - b.r + dy, width: b.r * 2, height: b.r * 2, borderRadius: 999, background: `radial-gradient(circle, ${b.c} 0%, ${b.c} 38%, rgba(0,0,0,0) 70%)`, opacity: Math.min(1, b.a * 1.8 * br)}} />;
        })}
      </div>
      {/* 微尘（原画图层 6）：逐点闪、慢慢往上飘，前后两层速度不同 */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, mixBlendMode: 'screen'}}>
        <defs><filter id="ttDust" x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation="1.2" /></filter></defs>
        <g filter="url(#ttDust)">
          {((TT as {dust: Pt[]}).dust).map((d, i) => {
            const near = hash(i) > 0.6, rise = (near ? 52 : 26) * T, y = ((d.y - rise) % 1120 + 1120) % 1120 - 20, x = d.x + Math.sin(T * 0.9 + i) * (near ? 24 : 12) + gust * (near ? 9 : 4);
            const tw = 0.3 + 0.7 * Math.pow(0.5 + 0.5 * Math.sin(TAU * (T / (1.1 + hash(i + 7) * 1.3)) + i * 2.3), 2);
            return <circle key={i} cx={x} cy={y} r={Math.max(1.2, d.r) * (near ? 1.5 : 1)} fill="#f4ffcf" opacity={tw * (near ? 0.95 : 0.7)} />;
          })}
        </g>
      </svg>
      {/* 飘叶：几片虚化的叶子从右上往左下飘，边飘边翻（scaleX 余弦）；远的小、慢、虚，近的大、快、更虚 */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <defs>
          <linearGradient id="ttLeafG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#c8ee6a" /><stop offset="1" stopColor="#5e9a12" /></linearGradient>
          {[0, 1, 2].map((k) => <filter key={k} id={`ttLB${k}`} x="-1" y="-1" width="3" height="3"><feGaussianBlur stdDeviation={[1.2, 3, 7][k]} /></filter>)}
        </defs>
        {Array.from({length: 7}).map((_, i) => {
          const dep = i % 3, per = [11, 8.5, 6.5][dep], ph = hash(i + 3), u = ((T / per + ph) % 1 + 1) % 1;
          const x = lerp(1900 + hash(i) * 300, -200 + hash(i + 9) * 500, u) + Math.sin(u * TAU * 2 + i) * 70 + gust * (8 + dep * 6);
          const y = lerp(-120, 1180, u) + Math.sin(u * TAU * 1.5 + i * 2) * 40;
          const sz = [16, 26, 44][dep], rot = u * 540 * (i % 2 ? 1 : -1) + i * 40, flip = Math.cos(u * TAU * 3 + i);
          return <g key={i} transform={`translate(${x} ${y}) rotate(${rot}) scale(${flip * sz / 20} ${sz / 20})`} opacity={[0.55, 0.75, 0.85][dep] * ramp(t, 0.8 + i * 0.15, 0.6)} filter={`url(#ttLB${dep})`}>
            <path d="M0,-20 C11,-12 12,8 0,20 C-12,8 -11,-12 0,-20 Z" fill="url(#ttLeafG)" /><path d="M0,-18 L0,18" stroke="#3f6e08" strokeWidth={1.2} opacity={0.5} />
          </g>;
        })}
      </svg>
      {/* 两只蝴蝶（主视觉原画分层里的）：从画外飞进来，在她周围绕一段弧再飞出画面 */}
      {[{f: 'bf3.png', a: 2.0, d: 14, from: [-150, 760], via: [620, 260], to: [2050, 120], w: 70}, {f: 'bf5.png', a: 3.5, d: 14, from: [2050, 860], via: [1240, 560], to: [-150, 220], w: 58}].map((b, i) => {
        const u = (t - b.a) / b.d;
        if (u <= 0 || u >= 1) return null;
        const e = E_SOFT(u), q = (k: number) => [(1 - k) * (1 - k) * b.from[0] + 2 * (1 - k) * k * b.via[0] + k * k * b.to[0], (1 - k) * (1 - k) * b.from[1] + 2 * (1 - k) * k * b.via[1] + k * k * b.to[1]];
        const [x, y] = q(e), [x2, y2] = q(Math.min(1, e + 0.01)), ang = (Math.atan2(y2 - y, x2 - x) * 180) / Math.PI;
        const flap = 0.62 + 0.38 * (0.5 + 0.5 * Math.cos(TAU * T / 0.84 + i));
        return <Img key={i} src={staticFile('kv/' + b.f)} style={{position: 'absolute', left: x - b.w / 2, top: y - b.w / 2 + Math.sin(T * 3 + i) * 3, width: b.w, transform: `rotate(${ang * 0.25 + (x2 < x ? 180 : 0) * 0}deg) scaleX(${flap})`, filter: 'drop-shadow(0 0 8px rgba(240,255,200,.7))'}} />;
      })}
      {/* 前景虚化叶：开场合拢在画面里、往两边散开；之后各自晃 */}
      {Object.entries(FG).map(([n, g], i) => {
        const [ox, oy, per] = fgOff[n], k = 1 - oe;
        return (
          <div key={n} style={{position: 'absolute', inset: 0, transformOrigin: `${O.x}px ${O.y}px`, transform: `${cam(1.4)} scale(${zg})`}}>
            <Img src={tt(n + '.png')} style={{position: 'absolute', left: g.x, top: g.y, width: g.w, height: g.h, maxWidth: 'none', transformOrigin: n === 'fg_right' ? '100% 50%' : '0% 100%',
              transform: `translate(${ox * k}px, ${oy * k}px) rotate(${leafSway(i * 1.9, per)}deg)`, filter: `blur(${2 + (1 - focus) * 6}px)`}} />
          </div>
        );
      })}
      {/* 边缘压暗，人物和标题更聚光 */}
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(120% 95% at 45% 42%, rgba(0,0,0,0) 55%, rgba(14,34,0,.42) 100%)'}} />
      {/* 标题组：逐字弹出（2.2 秒起，按书写顺序）、金色花体渐显、日期丝带展开、星星闪；8.2 秒和 14 秒各一道光扫过 */}
      <svg width={TT_TITLE.w} height={TT_TITLE.w * 0.62} viewBox={`0 0 ${tp.w} ${tp.w * 0.62}`} style={{position: 'absolute', left: TT_TITLE.x, top: TT_TITLE.y, overflow: 'visible'}}>
        {tp.parts.map((p, j) => {
          let tf = '', o = 1;
          if (p.role === 'title_char') { const s_ = spring(t, 2.15 + p.i * 0.09, 2.0, 0.55); o = clamp01(s_ * 3); tf = `translate(${p.ax} ${p.ay}) scale(${0.3 + 0.7 * s_}) rotate(${(1 - s_) * (p.i % 2 ? 10 : -10)}) translate(${-p.ax} ${-p.ay})`; }
          else if (p.role === 'title_script') { const s_ = ramp(t, 2.9, 0.6); o = s_; tf = `translate(0 ${(1 - s_) * 4})`; }
          else if (p.role === 'title_ribbon') { const s_ = spring(t, 3.0, 1.6, 0.7); o = clamp01(s_ * 2); tf = `translate(${p.ax} ${p.ay}) scale(${0.2 + 0.8 * s_} 1) translate(${-p.ax} ${-p.ay})`; }
          else if (p.role === 'sparkle') { const k = 0.6 + 0.4 * Math.sin(T * 2.4 + p.i * 2); o = ramp(t, 3.2 + p.i * 0.1, 0.3); tf = `translate(${p.ax} ${p.ay}) scale(${k}) rotate(${T * 20}) translate(${-p.ax} ${-p.ay})`; }
          return <g key={j} transform={tf} opacity={o} dangerouslySetInnerHTML={{__html: p.svg}} />;
        })}
        {/* 光扫过：只在标题字（含奶白描边、花体、丝带）的形状里扫（用户 10-23："这个高光的硬变看着不太舒服"——原来扫在一个矩形框里，光带碰到框边被截出一圈硬边） */}
        {sweep >= 0 ? (() => {
          const H_ = tp.w * 0.62, bx = lerp(-40, tp.w + 40, E_SOFT(sweep));
          return (
            <>
              <defs>
                <mask id="ttSwM" maskUnits="userSpaceOnUse" x={-20} y={-20} width={tp.w + 40} height={H_ + 40} style={{maskType: 'alpha'}}
                  dangerouslySetInnerHTML={{__html: tp.parts.filter((q) => q.role !== 'sparkle').map((q) => q.svg).join('')}} />
                <linearGradient id="ttSwG" gradientUnits="userSpaceOnUse" x1={bx - 14} y1={0} x2={bx + 10} y2={9}>
                  <stop offset="0" stopColor="#fffbe0" stopOpacity={0} /><stop offset="0.5" stopColor="#fffbe0" stopOpacity={0.6} /><stop offset="1" stopColor="#fffbe0" stopOpacity={0} />
                </linearGradient>
              </defs>
              <rect x={-20} y={-20} width={tp.w + 40} height={H_ + 40} fill="url(#ttSwG)" mask="url(#ttSwM)" opacity={Math.sin(Math.PI * sweep)} />
            </>
          );
        })() : null}
      </svg>
      <div style={{position: 'absolute', left: 36, top: 1030, ...FY, fontVariationSettings: "'wght' 500, 'BEVL' 100", fontSize: 18, letterSpacing: '.16em', color: 'rgba(240,250,215,.75)', whiteSpace: 'nowrap', textShadow: '0 1px 3px rgba(0,0,0,.4)'}}>插画 @主视觉画师</div>
    </AbsoluteFill>
  );
};
