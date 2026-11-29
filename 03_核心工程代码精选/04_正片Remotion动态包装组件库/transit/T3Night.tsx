// 换站 T3 · 北京 → 上海（绿皮卧铺夜车）。规矩和交接见 04_视觉/视觉语言/v3/延伸/transit/记录.md
//
// 来信 3 最后一帧 → 一节绿皮车厢（SVG 会话的 25G 客车，夜景参数：车身压暗、窗里亮暖灯）贴着镜头往右开过 → 车厢挡满画面时换成卧铺车窗 →
// 车窗外是夜：月亮和星星在无穷远不动；远山、村子、田、电线杆按离得远近一层比一层快地往左掠过（往前 = 往右）；
// 电线挂在杆子之间是下垂的悬链线，杆子一根根过去，窗里看到的电线就一起一伏。
// 绿皮的节奏：每过一个钢轨接头"哐当"两下（前后两个转向架），窗外的景和桌上那杯茶跟着颠一下；茶面晃几下就停（阻尼振荡）。
// 夜景照共用规范的夜景规则（10-24）：天是 deep 往 gd 渐变一点点，远景剪影 ink，月亮星星 cream，
// 暖灯 #f2d16b 只做小点缀并带一点光晕（村子的窗、桌上软卧那盏小台灯）。车厢里关了顶灯，只亮这盏台灯。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {V} from '../../travel/kit';
import {LetterEnd, TransitProps} from './common';
import {COACH_LEN, CoachSide} from './vehicles';

export const T3_FRAMES = 210;
const VC = 150, T_IN = 2;                                   // 车厢往右开，每帧 150 px（放大后 1 米 = 350 px，约 93 km/h）；T_IN 帧右端进画面
const coachX = (f: number) => -COACH_LEN + VC * (f - T_IN);
const T_SWAP = T_IN + Math.round((1920 + COACH_LEN) / 2 / VC);   // 车厢挡满画面的正中
const T_GONE = T_IN + Math.ceil((COACH_LEN + 1920 + 80) / VC);

/** 夜景的颜色（共用规范 §二 夜景） */
const N = {skyTop: V.deep, skyLow: V.gd, ink: V.ink, warm: '#f2d16b', moon: V.cream};

// 车窗（屏幕坐标）
const WX0 = 150, WX1 = 1770, WY0 = 110, WY1 = 856, WR = 64, BAR = 336;
// 窗外各层的速度（px/帧）：越近越快
const V_HILL = .9, V_HOUSE = 3.2, V_POLE = 46, POLE_GAP = 980;
const MOON = {x: 1150, y: 478, r: 62};
const STARS: [number, number, number, number][] = [[330, 210, 15, 71], [612, 300, 11, 59], [868, 190, 13, 83], [1140, 250, 10, 67], [1660, 420, 12, 77], [470, 470, 9, 61], [1010, 430, 10, 89], [1420, 300, 9, 73]];
const LAMP = {x: 1560, y: 884};                             // 桌上小台灯的底座中点

/** 钢轨接头：每 54 帧过一个，前后转向架隔 9 帧各"哐当"一下 */
const JOINTS = Array.from({length: 6}, (_, k) => 18 + k * 54).flatMap((t) => [t, t + 9]);
const jolt = (f: number) => JOINTS.reduce((s, t) => s + (f >= t ? 2.4 * Math.exp(-(f - t) / 4) : 0), 0);
/** 茶面：每一下颠都激起一次阻尼振荡（周期 20 帧，衰减时间 26 帧），角度（度） */
const slosh = (f: number) => JOINTS.reduce((s, t) => s + (f >= t ? 3.2 * Math.exp(-(f - t) / 26) * Math.sin(2 * Math.PI * (f - t) / 20) : 0), 0);

const hillY = (x: number) => 640 - (42 * Math.sin(x / 310) + 26 * Math.sin(x / 137 + 1.3) + 14 * Math.sin(x / 71 + .4));

const Star: React.FC<{x: number; y: number; s: number; per: number; f: number}> = ({x, y, s, per, f}) => {
  const k = .5 + .5 * Math.sin((2 * Math.PI * f) / per + x * .013), z = s * (.72 + .28 * k);
  return <path d={`M${x},${y - z} Q${x},${y} ${x + z},${y} Q${x},${y} ${x},${y + z} Q${x},${y} ${x - z},${y} Q${x},${y} ${x},${y - z} Z`} fill={N.moon} opacity={.62 + .38 * k} />;
};

/** 暖灯：一个小亮块 + 一圈很淡的光晕 */
const Glow: React.FC<{x: number; y: number; r: number; o?: number}> = ({x, y, r, o = 1}) => <circle cx={x} cy={y} r={r} fill="url(#t3-warm)" opacity={o} />;

/** 一根电线杆的挂线点（相对杆子中线的 x、y） */
const HOOKS: [number, number][] = [[-92, 206], [-34, 206], [34, 206], [92, 206], [-62, 258], [62, 258]];
const SAG = 92;

const Outside: React.FC<{f: number}> = ({f}) => {
  const dy = jolt(f);
  // 远山：一条连续的山脊线（ink 压一点透明，比近处的剪影远）
  const hx0 = f * V_HILL;
  const ridge = Array.from({length: 66}, (_, i) => WX0 - 40 + i * 28).map((x) => `${x},${hillY(x + hx0).toFixed(1)}`).join(' L');
  // 村子：每 1300 px 一簇房子和树，窗里亮着暖灯
  const houses: React.ReactNode[] = [];
  for (let k = Math.floor((f * V_HOUSE) / 1300) - 1; k <= Math.floor((f * V_HOUSE + 2000) / 1300); k++) {
    const bx = k * 1300 + 420 - f * V_HOUSE;
    houses.push(
      <g key={k} transform={`translate(${bx},0)`}>
        <Glow x={29} y={681} r={34} />
        <Glow x={150} y={692} r={26} o={.8} />
        <path d="M0,712 L0,664 L46,628 L92,664 L92,712 Z" fill={N.ink} />
        <rect x={20} y={672} width={18} height={18} rx={3} fill={N.warm} />
        <path d="M120,712 L120,676 L150,654 L180,676 L180,712 Z" fill={N.ink} />
        <rect x={143} y={686} width={14} height={13} rx={3} fill={N.warm} />
        <circle cx={250} cy={668} r={30} fill={N.ink} /><rect x={246} y={680} width={8} height={32} fill={N.ink} />
        <circle cx={-70} cy={680} r={22} fill={N.ink} /><rect x={-73} y={690} width={6} height={22} fill={N.ink} />
      </g>,
    );
  }
  // 田：三排庄稼茬，越靠下（越近）跑得越快
  const rows = [[742, 7, 64, 10], [790, 11, 80, 14], [842, 17, 104, 18]].map(([y, v, gap, h], r) => {
    const off = ((f * v) % gap + gap) % gap;
    return Array.from({length: Math.ceil(2000 / gap) + 2}, (_, i) => WX0 - gap + i * gap - off).map((x, i) => (
      <line key={`${r}-${i}`} x1={x} y1={y} x2={x + 6} y2={y - h} stroke={V.deep} strokeWidth={4 + r} strokeLinecap="round" opacity={.7} />
    ));
  });
  // 电线杆和电线
  const px0 = ((f * V_POLE) % POLE_GAP + POLE_GAP) % POLE_GAP;
  const poles = Array.from({length: 4}, (_, i) => WX0 - 400 + i * POLE_GAP - px0 + 700);
  const pw = 20, blurW = pw + Math.min(V_POLE * .5, 40);
  const wires = poles.slice(0, -1).flatMap((xa, i) => HOOKS.map(([hx, hy], j) => {
    const a = xa + hx, b = poles[i + 1] + hx;
    const d = Array.from({length: 25}, (_, k) => { const u = k / 24; return `${(a + (b - a) * u).toFixed(1)},${(hy + SAG * 4 * u * (1 - u) * (hy < 230 ? 1 : .9)).toFixed(1)}`; }).join(' L');
    return <path key={`${i}-${j}`} d={'M' + d} fill="none" stroke={N.ink} strokeWidth={3.5} />;
  }));
  return (
    <g transform={`translate(0,${dy.toFixed(2)})`}>
      <path d={`M${WX0 - 40},${WY1 + 20} L${ridge} L${WX0 - 40 + 65 * 28},${WY1 + 20} Z`} fill={N.ink} opacity={.72} />
      <rect x={WX0 - 40} y={712} width={WX1 - WX0 + 80} height={WY1 - 712 + 40} fill={N.ink} />
      {houses}
      {rows}
      {wires}
      {poles.map((x, i) => (
        <g key={i} opacity={pw / blurW + .3}>
          <rect x={x - blurW / 2} y={168} width={blurW} height={WY1 - 120} fill={N.ink} />
          <rect x={x - 118 - blurW / 2 + pw / 2} y={198} width={236 + blurW - pw} height={13} rx={4} fill={N.ink} />
          <rect x={x - 82 - blurW / 2 + pw / 2} y={250} width={164 + blurW - pw} height={12} rx={4} fill={N.ink} />
          {HOOKS.map(([hx, hy], j) => <circle key={j} cx={x + hx} cy={hy - 4} r={6} fill={V.gd} />)}
        </g>
      ))}
    </g>
  );
};

/** 卧铺车厢里：顶灯关了，车厢壁是 deep；窗框、横档、拢起来的窗帘、小桌板、一杯茶、一盏亮着的小台灯 */
const Cabin: React.FC<{f: number}> = ({f}) => {
  const th = slosh(f);
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
      <defs>
        <mask id="t3-hole">
          <rect width={1920} height={1080} fill="#fff" />
          <rect x={WX0} y={WY0} width={WX1 - WX0} height={WY1 - WY0} rx={WR} fill="#000" />
        </mask>
        <radialGradient id="t3-lamp"><stop offset="0" stopColor={N.warm} stopOpacity={.42} /><stop offset=".55" stopColor={N.warm} stopOpacity={.12} /><stop offset="1" stopColor={N.warm} stopOpacity={0} /></radialGradient>
      </defs>
      <rect width={1920} height={1080} fill={V.deep} mask="url(#t3-hole)" />
      <rect x={WX0} y={WY0} width={WX1 - WX0} height={WY1 - WY0} rx={WR} fill="none" stroke={V.gd} strokeWidth={34} />
      <rect x={WX0 - 17} y={WY0 - 17} width={WX1 - WX0 + 34} height={WY1 - WY0 + 34} rx={WR + 17} fill="none" stroke={N.ink} strokeWidth={5} />
      <rect x={WX0} y={BAR} width={WX1 - WX0} height={24} fill={V.gd} stroke={N.ink} strokeWidth={4} />
      {/* 窗帘：左边拢起来，中间用带子扎一下 */}
      <path d={`M96,70 L330,70 Q300,420 252,560 Q300,700 300,890 L96,890 Z`} fill={V.gd} stroke={N.ink} strokeWidth={5} strokeLinejoin="round" />
      {[150, 200, 250].map((x, i) => <path key={x} d={`M${x},86 Q${x + 30 - i * 6},380 ${x + 50 - i * 18},560 Q${x + 40 - i * 10},720 ${x + 20 - i * 6},880`} fill="none" stroke={V.deep} strokeWidth={4} />)}
      <rect x={180} y={540} width={110} height={36} rx={14} fill={V.g} />
      <rect x={60} y={60} width={1800} height={14} rx={7} fill={V.gd} />
      {/* 台灯照亮的那一片（窗框下沿、桌面、墙） */}
      <circle cx={LAMP.x} cy={LAMP.y - 96} r={330} fill="url(#t3-lamp)" />
      {/* 小桌板 */}
      <rect x={WX0 - 60} y={884} width={WX1 - WX0 + 120} height={30} rx={10} fill={V.gd} stroke={N.ink} strokeWidth={5} />
      <rect x={WX0 - 30} y={914} width={WX1 - WX0 + 60} height={14} fill={N.ink} />
      {/* 一杯茶：茶面跟着颠簸晃 */}
      <g transform="translate(1330,0)">
        <defs><clipPath id="t3-glass"><path d="M-40,790 L40,790 L33,884 L-33,884 Z" /></clipPath></defs>
        <g clipPath="url(#t3-glass)">
          <rect x={-60} y={826} width={120} height={80} fill={V.shadow} opacity={.85} transform={`rotate(${th} 0 826)`} />
          <rect x={-60} y={822} width={120} height={8} fill={N.warm} opacity={.8} transform={`rotate(${th} 0 826)`} />
        </g>
        <path d="M-40,790 L40,790 L33,884 L-33,884 Z" fill="none" stroke={V.mid} strokeWidth={5} strokeLinejoin="round" />
        <path d="M40,808 Q66,812 62,836 Q58,856 36,856" fill="none" stroke={V.mid} strokeWidth={5} strokeLinecap="round" />
      </g>
      {/* 软卧小台灯：底座、灯杆、灯罩（灯罩里透出暖光），灯罩下沿一道亮边 */}
      <g transform={`translate(${LAMP.x},${LAMP.y})`}>
        <rect x={-34} y={-12} width={68} height={12} rx={6} fill={N.ink} />
        <rect x={-5} y={-104} width={10} height={94} rx={5} fill={N.ink} />
        <path d="M-52,-104 L52,-104 L34,-176 L-34,-176 Z" fill={N.warm} stroke={N.ink} strokeWidth={5} strokeLinejoin="round" />
        <rect x={-52} y={-108} width={104} height={8} rx={4} fill={V.cream} opacity={.85} />
      </g>
    </svg>
  );
};

export const T3Night: React.FC<TransitProps> = ({under, pal = 'green'}) => {
  const f = useCurrentFrame();
  const x = coachX(f);
  return (
    <AbsoluteFill style={{background: V.deep, overflow: 'hidden'}}>
      {f < T_SWAP ? <LetterEnd n={3} under={under} /> : (
        <>
          {/* 窗外：夜空无穷远不动 */}
          <AbsoluteFill style={{clipPath: `inset(${WY0}px ${1920 - WX1}px ${1080 - WY1}px ${WX0}px round ${WR}px)`}}>
            <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
              <defs>
                <linearGradient id="t3-sky" x1="0" y1={WY0} x2="0" y2={720} gradientUnits="userSpaceOnUse"><stop offset="0" stopColor={N.skyTop} /><stop offset="1" stopColor={N.skyLow} /></linearGradient>
                <radialGradient id="t3-halo"><stop offset=".45" stopColor={N.moon} stopOpacity={.2} /><stop offset="1" stopColor={N.moon} stopOpacity={0} /></radialGradient>
                <radialGradient id="t3-warm"><stop offset="0" stopColor={N.warm} stopOpacity={.5} /><stop offset="1" stopColor={N.warm} stopOpacity={0} /></radialGradient>
                <mask id="t3-moon"><circle cx={MOON.x} cy={MOON.y} r={MOON.r} fill="#fff" /><circle cx={MOON.x - 38} cy={MOON.y - 20} r={MOON.r - 6} fill="#000" /></mask>
              </defs>
              <rect width={1920} height={1080} fill="url(#t3-sky)" />
              <circle cx={MOON.x} cy={MOON.y} r={MOON.r * 2.3} fill="url(#t3-halo)" />
              <rect width={1920} height={1080} fill={N.moon} mask="url(#t3-moon)" />
              {STARS.map(([sx, sy, z, per]) => <Star key={sx} x={sx} y={sy} s={z} per={per} f={f} />)}
              <Outside f={f} />
            </svg>
          </AbsoluteFill>
          <Cabin f={f} />
        </>
      )}
      {f < T_GONE && <CoachSide x={x} pal={pal} id="t3-coach" blur={VC * .3} night={1} />}
    </AbsoluteFill>
  );
};
