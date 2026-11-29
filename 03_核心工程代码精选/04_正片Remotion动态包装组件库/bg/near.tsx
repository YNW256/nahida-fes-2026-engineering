// 近景：从对角伸进来的扁平物，每章一套，被画面边裁掉（参考 out/v3x/bg/codex/near_*.png，Codex 出的元素表，只当参考、这里手画）。
// 左上一件、右下一件（光从右上来，近景都在背光里，用 nearA / nearB 两档，叶脉 nearC）；整件绕贴边的那一点慢慢晃。
// 不进画面中间 70% 的框，最多压住卡角一点点（压就明确压上去）。
import React from 'react';
import {Leaf, Padisarah, petal} from '../svg/motifs';
import {HsPeak} from '../svg/HuangshanPeaks';
import {BambooCorner} from '../svg/Bamboo';
import {BundBenchCorner, BundLampCorner, HuiEaveCorner, HutongEaveCorner, HutongLampCorner, MarbleRailCorner, PalaceEaveCorner} from '../svg/nearProps';
import {BgPal, V, mix} from './pal';
import {Rect, TracedId, TracedPiece, isTraced} from './traced';

/** 手画的几件（第一版）+ 描成矢量的 Codex 近景（traced.tsx，现在各章默认用这些） */
export type NearKind = 'willow' | 'eave' | 'huangge' | 'stilt' | 'plane' | 'balustrade' | 'bamboo' | 'bambooLow' | 'pine' | 'cloudBank' | 'rock' | 'frond' | 'flowers' | 'fig' | 'hsPeaks' | 'svgBambooTL' | 'svgBambooBR' | 'svgPalaceTL' | 'svgHutongTL' | 'svgLampTL' | 'svgHuiTL' | 'svgBenchBR' | 'svgMarbleBR' | 'svgHutongLampTL' | TracedId;
type P = {p: BgPal; f: number; keep?: Rect};

const sway = (f: number, period: number, amp: number, ph = 0) => Math.sin((f / 60) * Math.PI * 2 / period + ph) * amp;
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// ───────── 北京 ─────────
/** 柳枝：一根老枝从左上角横着伸进来，垂下八九条柳丝，丝上两边交替长细叶 */
const Willow: React.FC<P> = ({p, f}) => {
  const STR: [number, number, number][] = [[24, 40, 760], [72, 50, 620], [120, 56, 840], [168, 58, 560], [214, 58, 700], [360, 52, 120], [430, 46, 96], [510, 36, 116], [590, 26, 80]];
  return (
    <g>
      <path d="M-60,-10 C120,70 360,64 680,8" fill="none" stroke={p.nearA} strokeWidth={16} strokeLinecap="round" />
      {STR.map(([x, y, L], i) => {
        const s = sway(f, 4.2 + i * .23, 10, i), ex = x + s * 1.2 + (x > 300 ? 8 : 12), ey = y + L;
        const pt = (t: number) => [lerp(lerp(x, x + 10, t), lerp(x + 10, ex, t), t), lerp(lerp(y, y + L * .5, t), lerp(y + L * .5, ey, t), t)];
        return (
          <g key={i}>
            <path d={`M${x},${y} Q${x + 10},${y + L * .5} ${ex},${ey}`} fill="none" stroke={i % 3 ? p.nearB : p.nearA} strokeWidth={4} />
            {Array.from({length: Math.round(L / 34)}, (_, j) => {
              const t = (j + 1) / (L / 34 + 1), [lx, ly] = pt(t), side = j % 2 ? 1 : -1;
              return <Leaf key={j} x={lx} y={ly} len={30 + 14 * (1 - t)} wid={6} rot={90 + side * (34 - 10 * t)} fill={(i + j) % 4 ? p.nearA : p.nearB} />;
            })}
          </g>
        );
      })}
    </g>
  );
};

/** 宫殿檐角：从右下角斜着伸进来的一段屋檐，檐口一排圆瓦当，檐角往上翘，下面露两层斗拱 */
const Eave: React.FC<P> = ({p}) => <g transform="translate(250 70)"><EaveBody p={p} f={0} /></g>;
const EaveBody: React.FC<P> = ({p}) => {
  const tip = [1340, 862];
  const slope = (x: number) => lerp(tip[1] + 28, 760, (x - 1400) / 520);
  const tiles = Array.from({length: 16}, (_, i) => 1420 + i * 34);
  return (
    <g>
      <path d={`M1960,640 L1960,780 L${tip[0] + 60},${tip[1] + 40} Q${tip[0] + 10},${tip[1] + 30} ${tip[0]},${tip[1]} Q${tip[0] + 40},${tip[1] - 14} ${tip[0] + 110},${tip[1] - 16} Z`} fill={p.nearA} />
      {Array.from({length: 9}, (_, i) => { const x = 1480 + i * 56; return <path key={i} d={`M${x},${slope(x) - 70} L${x + 400},${slope(x) - 190}`} stroke={p.nearB} strokeWidth={10} opacity={.7} />; })}
      <path d={`M${tip[0] + 60},${tip[1] + 40} L1960,780 L1960,830 L${tip[0] + 90},${tip[1] + 86} Z`} fill={p.nearB} />
      {tiles.map((x) => <circle key={x} cx={x} cy={slope(x) + 14} r={14} fill={p.nearC} />)}
      {[0, 1].map((r) => <g key={r} fill={p.nearA}>{Array.from({length: 6}, (_, i) => { const x = 1540 + i * 76 + r * 38, y = slope(x) + 70 + r * 48; return <path key={i} d={`M${x - 26},${y} h52 v22 h-12 v20 h-28 v-20 h-12 Z`} />; })}</g>)}
      <path d={`M1500,1100 L1500,${slope(1500) + 150} L1960,${slope(1960) + 150} L1960,1100 Z`} fill={p.nearB} />
    </g>
  );
};

// ───────── 重庆 ─────────
/** 黄葛树：一根枝从左上角伸进来，大片椭圆叶三五一簇 */
const Huangge: React.FC<P> = ({p, f}) => {
  const s = sway(f, 6, 1.2);
  const C: [number, number, number][] = [[200, 50, 10], [380, 36, -20], [560, 26, 0], [70, 230, 100], [30, 430, 105]];
  return (
    <g transform={`rotate(${s} 0 0)`}>
      <path d="M-40,30 C160,60 380,30 640,20 M120,46 C130,150 80,300 30,430" fill="none" stroke={p.nearA} strokeWidth={14} strokeLinecap="round" />
      {C.map(([x, y, r], i) => [0, 1, 2, 3].map((j) => <Leaf key={`${i}${j}`} x={x} y={y} len={(i < 3 ? 130 : 160) - j * 14} wid={(i < 3 ? 38 : 46) - j * 4} rot={r + (j - 1.5) * (i < 3 ? 34 : 42)} fill={(i + j) % 3 ? p.nearA : p.nearB} vein={p.nearC} vw={3} />))}
    </g>
  );
};
/** 吊脚楼的栏杆：右下角两层挑出来的走廊，横梁、栏杆竖条、立柱，上面一道檐 */
const Stilt: React.FC<P> = ({p}) => (
  <g>
    <path d="M1712,640 L1960,616 L1960,656 L1720,680 Z" fill={p.nearA} />
    {[0, 1].map((r) => {
      const y = 700 + r * 200, x0 = 1730 - r * 300;
      return (
        <g key={r}>
          <rect x={x0} y={y} width={560} height={16} fill={p.nearA} />
          <rect x={x0} y={y + 90} width={560} height={14} fill={p.nearA} />
          {Array.from({length: 18}, (_, i) => <rect key={i} x={x0 + 14 + i * 30} y={y + 16} width={9} height={74} fill={p.nearB} />)}
          {[0, 1, 2].map((i) => <rect key={i} x={x0 + 20 + i * 220} y={y - 40} width={26} height={180} fill={p.nearA} />)}
          <rect x={x0} y={y + 104} width={560} height={60} fill={p.nearB} opacity={.8} />
        </g>
      );
    })}
  </g>
);

// ───────── 上海 ─────────
/** 梧桐叶（掌状五裂） */
const planeLeaf = (s: number) => [[-64, .55], [-32, .85], [0, 1], [32, .85], [64, .55]].map(([a, l]) => ({a, l: l * s}));
const PlaneLeaf: React.FC<{x: number; y: number; s: number; rot: number; fill: string; vein: string}> = ({x, y, s, rot, fill, vein}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot})`}>
    {planeLeaf(s).map(({a, l}) => <path key={a} d={petal(l, l * .42)} transform={`rotate(${a})`} fill={fill} />)}
    <circle r={s * .22} fill={fill} />
    {planeLeaf(s).map(({a, l}) => <path key={'v' + a} d={`M0,0 L0,${-l * .8}`} transform={`rotate(${a})`} stroke={vein} strokeWidth={3} />)}
    <path d={`M0,0 L0,${s * .35}`} stroke={fill} strokeWidth={6} />
  </g>
);
const Plane: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 6.5, 1.1)} 0 0)`}>
    <path d="M-40,30 C150,60 330,50 600,10 M110,50 C140,200 120,340 160,470" fill="none" stroke={p.nearA} strokeWidth={13} strokeLinecap="round" />
    {[[130, 110, 150, 160], [320, 70, 110, 185], [500, 50, 96, 200], [70, 300, 150, 170], [190, 470, 110, 150]].map(([x, y, s, r], i) => <PlaneLeaf key={i} x={x} y={y} s={s} rot={r} fill={i % 2 ? p.nearB : p.nearA} vein={p.nearC} />)}
  </g>
);
/** 外滩栏杆：一段石栏（宝瓶柱）和一根老式路灯，从右下角伸进来 */
const Balustrade: React.FC<P> = ({p}) => {
  const vase = (x: number, y: number) => `M${x - 9},${y} C${x - 20},${y + 22} ${x - 4},${y + 40} ${x - 12},${y + 60} H${x + 12} C${x + 4},${y + 40} ${x + 20},${y + 22} ${x + 9},${y} Z`;
  return (
    <g>
      <rect x={1300} y={880} width={700} height={30} rx={6} fill={p.nearA} />
      {Array.from({length: 14}, (_, i) => <path key={i} d={vase(1330 + i * 46, 912)} fill={p.nearB} />)}
      <rect x={1290} y={972} width={710} height={120} fill={p.nearA} />
      <rect x={1720} y={820} width={110} height={280} fill={p.nearA} />
      <rect x={1708} y={808} width={134} height={22} rx={4} fill={p.nearB} />
      <rect x={1766} y={430} width={18} height={380} fill={p.nearA} />
      <path d="M1746,430 h58 l-8,-70 h-42 Z" fill={p.nearB} />
      <path d="M1752,358 h46 l-23,-26 Z" fill={p.nearA} />
      <rect x={1756} y={372} width={38} height={46} rx={4} fill={p.nearC} />
    </g>
  );
};

// ───────── 成都 ─────────
const bambooSpray = (x: number, y: number, rot: number, fill: string, fill2: string, n = 5) => (
  <g transform={`translate(${x} ${y}) rotate(${rot})`}>
    <path d="M0,0 L120,0" stroke={fill} strokeWidth={5} />
    {Array.from({length: n}, (_, i) => <Leaf key={i} x={60 + i * 18} y={0} len={170 - i * 12} wid={17} rot={-40 + i * 22} fill={i % 2 ? fill2 : fill} />)}
  </g>
);
/** 竹：两根竹竿从左上斜下，竹节，几簇细长叶 */
const Bamboo: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 5.5, 1.4)} 0 0)`}>
    {[[-20, 0, 110, 1100, 30], [80, -20, 230, 1100, 22]].map(([x0, y0, x1, y1, w], i) => (
      <g key={i}>
        <line x1={x0} y1={y0} x2={x1} y2={y1} stroke={i ? p.nearB : p.nearA} strokeWidth={w} />
        {Array.from({length: 7}, (_, j) => { const t = (j + 1) / 8, x = lerp(x0, x1, t), y = lerp(y0, y1, t); return <line key={j} x1={x - w * .7} y1={y} x2={x + w * .7} y2={y} stroke={p.nearC} strokeWidth={4} />; })}
      </g>
    ))}
    {bambooSpray(90, 120, -12, p.nearA, p.nearB)}
    {bambooSpray(330, 40, 8, p.nearB, p.nearA, 4)}
    {bambooSpray(150, 520, 120, p.nearB, p.nearA, 4)}
    {bambooSpray(60, 760, 70, p.nearA, p.nearB, 4)}
  </g>
);
const BambooLow: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 5, 1.2, 1)} 1920 1080)`}>
    {bambooSpray(1980, 920, 200, p.nearA, p.nearB, 6)}
    {bambooSpray(1940, 1060, 222, p.nearB, p.nearA, 5)}
    {bambooSpray(1700, 1120, 250, p.nearA, p.nearB, 4)}
  </g>
);

// ───────── 黄山 ─────────
/** 松针垫：上沿一道平滑的拱，下沿一排针尖 */
const pad = (w: number, h: number) => {
  const n = Math.max(12, Math.round(w / 7)), pts: string[] = [];
  for (let i = 0; i <= n; i++) {
    const a = Math.PI * (1 - i / n), r = i % 2 ? .8 : 1, sq = Math.pow(Math.sin(a), .55);
    pts.push(`${(Math.cos(a) * w * r).toFixed(1)},${(-sq * h * r).toFixed(1)}`);
  }
  return `M${-w},0 L${pts.join(' L')} L${w},0 Q0,${h * .35} ${-w},0 Z`;
};
/** 迎客松的枝：一根虬枝从左上角伸出，一层层平的松针垫 */
const Pine: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 7, .8)} 0 0)`}>
    <path d="M-40,80 C120,120 220,60 360,140 C450,190 520,170 640,150 M240,90 C280,180 220,230 160,300" fill="none" stroke={p.nearA} strokeWidth={22} strokeLinecap="round" />
    {[[380, 118, 150, 30], [590, 126, 120, 26], [170, 66, 140, 30], [120, 310, 120, 26], [490, 158, 96, 22], [210, 206, 90, 20]].map(([x, y, w, h], i) => (
      <g key={i} transform={`translate(${x} ${y})`}>
        <path d={pad(w, h)} fill={p.nearB} />
        <path d={pad(w * .78, h * .9)} transform={`translate(${w * .08} ${-h * .5})`} fill={p.nearA} />
        <path d={pad(w * .46, h * .7)} transform={`translate(${-w * .1} ${-h * 1.05})`} fill={p.nearA} />
      </g>
    ))}
  </g>
);
/** 角上的一团云海：三层扇贝边 */
const scallop = (x0: number, x1: number, y: number, r: number) => {
  let d = `M${x0},1120 L${x0},${y}`;
  for (let x = x0; x < x1; x += r * 1.6) d += ` A${r},${r} 0 0 1 ${Math.min(x1, x + r * 1.6)},${y}`;
  return d + ` L${x1},1120 Z`;
};
const CloudBank: React.FC<P> = ({p, f}) => {
  const d = sway(f, 9, 14);
  return (
    <g>
      <path d={scallop(1180 + d, 2000, 900, 70)} fill={p.cloudBack} />
      <path d={scallop(1380 - d, 2000, 960, 56)} fill={p.cloud} />
      <path d={scallop(1560 + d * .6, 2000, 1020, 44)} fill={p.cloudBack} />
    </g>
  );
};
/** 黄山右下角的近峰：全片统一的峰形元件（SVG 会话 HuangshanPeaks，照 Codex H4），一座高峰挤着一根石柱，峰脚被画面底边裁掉；
 *  背光面压暗、峰顶小松，用近景的两档色（在卡右边那条空里，不进卡） */
const HsPeaks: React.FC<P> = ({p}) => {
  const pal = {body: p.nearB, shade: p.nearA, pine: p.nearA};
  return (
    <g>
      <HsPeak kind="pillar" x={1735} y={1110} s={1.5} pal={pal} />
      <HsPeak kind="tall" x={1880} y={1150} s={1.75} pal={pal} flip />
    </g>
  );
};
/** 右下一角花岗岩峰，顶上一棵小松（第一版手画，留档；现在用 HsPeaks） */
const Rock: React.FC<P> = ({p}) => (
  <g transform="translate(140 40)">
    <path d="M1500,1100 C1520,820 1600,640 1700,600 C1770,575 1830,620 1860,700 C1900,800 1930,900 1960,1100 Z" fill={p.nearA} />
    <path d="M1700,600 C1690,720 1720,860 1700,1100 L1780,1100 C1770,900 1760,720 1760,610 Z" fill={p.nearB} />
    <g transform="translate(1730 600)"><path d="M-4,0 C-6,-30 6,-44 2,-64 L8,-64 C12,-44 0,-30 4,0 Z" fill={p.nearA} /><path d={pad(80, 20)} transform="translate(0 -58)" fill={p.nearB} /><path d={pad(56, 16)} transform="translate(6 -76)" fill={p.nearA} /></g>
  </g>
);

// ───────── 须弥 ─────────
/** 雨林的大叶：一片棕榈状长叶（主脉两边一排细长叶片）和两片大椭圆叶，从左上角垂进来 */
const Frond: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 6, 1.3)} 0 0)`}>
    <path d="M-40,-20 Q300,40 240,620" fill="none" stroke={p.nearA} strokeWidth={8} />
    {Array.from({length: 13}, (_, i) => {
      const t = (i + 1) / 14, x = lerp(lerp(-40, 300, t), lerp(300, 240, t), t), y = lerp(lerp(-20, 40, t), lerp(40, 620, t), t);
      return [-1, 1].map((s) => <Leaf key={`${i}${s}`} x={x} y={y} len={150 * (1 - t * .55)} wid={14} rot={60 + s * 62 + t * 30} fill={s > 0 ? p.nearA : p.nearB} />);
    })}
    <Leaf x={-30} y={260} len={300} wid={96} rot={62} fill={p.nearB} vein={p.nearC} vw={4} />
    <Leaf x={60} y={-10} len={300} wid={80} rot={8} fill={p.nearA} vein={p.nearC} vw={4} />
  </g>
);
/** 右下一簇帕蒂沙兰和叶 */
const Flowers: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 5.5, 1, 2)} 1920 1080)`}>
    {[[1760, 1110, 230, 200], [1840, 1100, 250, 170], [1660, 1110, 200, 228], [1930, 1050, 200, 150]].map(([x, y, l, r], i) => <Leaf key={i} x={x} y={y} len={l} wid={52} rot={r} fill={i % 2 ? p.nearA : p.nearB} vein={p.nearC} vw={3} />)}
    <Padisarah x={1740} y={930} r={70} rot={sway(f, 8, 6)} outer={p.nearC} inner={p.cloud} heart={p.nearA} collar={p.nearB} />
    <Padisarah x={1820} y={830} r={54} rot={20} outer={p.nearC} inner={p.cloud} heart={p.nearA} collar={p.nearB} />
    <Padisarah x={1590} y={1020} r={44} rot={-12} outer={p.nearC} inner={p.cloud} heart={p.nearA} />
  </g>
);
/** 重庆右下：一小簇黄葛树叶（栏杆的替换件） */
const Fig: React.FC<P> = ({p, f}) => (
  <g transform={`rotate(${sway(f, 6, 1.2, 1)} 1920 1080)`}>
    {[[1960, 960, 200], [1900, 1100, 230], [1760, 1120, 250]].map(([x, y, r], i) => [0, 1, 2].map((j) => <Leaf key={`${i}${j}`} x={x} y={y} len={170 - j * 16} wid={50} rot={r + (j - 1) * 30} fill={(i + j) % 2 ? p.nearA : p.nearB} vein={p.nearC} vw={3} />))}
  </g>
);

// ───────── svg 会话的慈竹角件（第六轮叶子评审：成都原来那两套竹子是 Codex 描的，叶形粗；svg 照慈竹参考重画了，Bamboo.tsx 的 BambooCorner 本来就是给对角近景用的） ─────────
/** 天色有多「夜」：按天顶的亮度估（BambooCorner 夜里往 deep / ink 走） */
const nightOf = (p: BgPal) => {
  const h = p.skyTop.replace('#', ''), r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
  return Math.max(0, Math.min(1, (200 - (.3 * r + .59 * g + .11 * b)) / 90));
};
/** 竹子角件：约占画面宽 15%；伸得最远的一簇叶在角里约 1.4 × 宽，进了卡的框（keep）就整件往角里退；绕角慢慢晃 */
const svgBamboo = (corner: 'tl' | 'br', seed: number): React.FC<P> => ({p, f, keep}) => {
  const k = .15, reach = 1920 * k * 1.4, K = keep ?? {x: 330, y: 210, w: 1260, h: 660};
  const dx = corner === 'tl' ? Math.min(0, K.x - 16 - reach) : Math.max(0, K.x + K.w + 16 - (1920 - reach));
  const [cx, cy] = corner === 'tl' ? [0, 0] : [1920, 1080];
  return <g transform={`translate(${dx} 0) rotate(${sway(f, 7.5, .5, seed)} ${cx} ${cy})`}><BambooCorner corner={corner} k={k} night={nightOf(p)} seed={seed} /></g>;
};
const SvgBambooTL = svgBamboo('tl', 5), SvgBambooBR = svgBamboo('br', 11);

// ───────── svg 会话的实物角件（第六轮叶子评审：叶子画不精致的换成实物，svg/nearProps.tsx，接口和慈竹角件一样） ─────────
/** 每件在画面里的包围盒（k = .15 时实测，CHK-Corners）：x0, y0, x1, y1 */
const CORNER_BB = {
  palace: [0, 0, 477, 259], hutong: [0, 0, 476, 259], lamp: [0, 179, 340, 987], hui: [0, 0, 490, 352],
  bench: [1571, 674, 1919, 1079], marble: [1548, 691, 1919, 1079], hutongLamp: [0, 144, 407, 498],
} as const;
/** 角件：伸进了卡的框（keep，往外留 16）就沿对角往角里退到刚好出框（左上件往左上、右下件往右下，横 1 竖 0.6）；绕所在的角慢慢晃 */
/** k：件占画面宽的比例（svg 默认 .15）。包围盒按 k / .15 从所在的角往外缩放 */
const svgCorner = (C: React.FC<{corner?: 'tl' | 'tr' | 'bl' | 'br'; night?: number; k?: number}>, bb0: readonly number[], side: 'tl' | 'br', seed: number, k = .15): React.FC<P> => ({p, f, keep}) => {
  const K = keep ?? {x: 330, y: 210, w: 1260, h: 660}, m = k / .15;
  const bb = side === 'tl' ? bb0.map((v) => v * m) : [1920 - (1920 - bb0[0]) * m, 1080 - (1080 - bb0[1]) * m, bb0[2], bb0[3]];
  const t = side === 'tl'
    ? Math.min(Math.max(0, bb[2] - (K.x - 16)), Math.max(0, bb[3] - (K.y - 16)) / .6)
    : Math.min(Math.max(0, K.x + K.w + 16 - bb[0]), Math.max(0, K.y + K.h + 16 - bb[1]) / .6);
  const d = side === 'tl' ? -1 : 1, [cx, cy] = side === 'tl' ? [0, 0] : [1920, 1080];
  return <g transform={`translate(${d * t} ${d * t * .6}) rotate(${sway(f, 9, .3, seed)} ${cx} ${cy})`}><C corner={side} night={nightOf(p)} k={k} /></g>;
};
/** 北京：故宫檐角（戗脊小兽、瓦当、彩画梁）、四合院门楼檐角（清水脊、蝎子尾、门簪）、什刹海汉白玉栏杆（望柱、净瓶、华板） */
//   檐角这类左上件缩到 .12（约 380 × 210）：卡框外面左上角就这么大，大了会被逼出画、只剩一条边
const SvgPalaceTL = svgCorner(PalaceEaveCorner, CORNER_BB.palace, 'tl', 3, .12), SvgHutongTL = svgCorner(HutongEaveCorner, CORNER_BB.hutong, 'tl', 4, .12);
const SvgMarbleBR = svgCorner(MarbleRailCorner, CORNER_BB.marble, 'br', 6);
/** 北京：胡同挑臂宫灯（墙上铁板、挑出的铁臂和卷草撑、六角宫灯和流苏；夜里亮成冷奶白一团）。.13：整盏灯都在卡框外 */
const SvgHutongLampTL = svgCorner(HutongLampCorner, CORNER_BB.hutongLamp, 'tl', 5, .13);
/** 上海：外滩铸铁路灯（灯杆从左下画外斜伸上来，灯头五球在左上，夜里微亮）、江边长椅（铸铁扶手、木条往右出画） */
const SvgLampTL = svgCorner(BundLampCorner, CORNER_BB.lamp, 'tl', 2), SvgBenchBR = svgCorner(BundBenchCorner, CORNER_BB.bench, 'br', 8);
/** 黄山：徽派门罩和马头墙 */
const SvgHuiTL = svgCorner(HuiEaveCorner, CORNER_BB.hui, 'tl', 7, .11);

const PIECES: Record<Exclude<NearKind, TracedId>, React.FC<P>> = {
  willow: Willow, eave: Eave, huangge: Huangge, stilt: Stilt, plane: Plane, balustrade: Balustrade, bamboo: Bamboo, bambooLow: BambooLow,
  pine: Pine, cloudBank: CloudBank, rock: Rock, frond: Frond, flowers: Flowers, fig: Fig, hsPeaks: HsPeaks, svgBambooTL: SvgBambooTL, svgBambooBR: SvgBambooBR,
  svgPalaceTL: SvgPalaceTL, svgHutongTL: SvgHutongTL, svgLampTL: SvgLampTL, svgHuiTL: SvgHuiTL, svgBenchBR: SvgBenchBR, svgMarbleBR: SvgMarbleBR, svgHutongLampTL: SvgHutongLampTL,
};

/** 占右上角的那几件（太阳就挪到上边，别被挡掉：它是白天这一镜的暖色焦点） */
export const TR_PIECES: NearKind[] = ['bj_eave', 'cq_cable', 'sh_shikumen', 'cd_eave', 'su_vine', 'hs_pine2', 'bj_n_haitang', 'cq_n_cable', 'sh_n_magnolia', 'cd_n_eave', 'hs_n_cloud', 'su_n_arch'];

/** 占左上角的那几件（纹样就躲去左下） */
export const TL_PIECES: NearKind[] = ['willow', 'huangge', 'plane', 'bamboo', 'pine', 'frond', 'bj_willow', 'cq_fig', 'sh_plane', 'cd_bamboo', 'hs_pine', 'su_monstera',
  'bj_sophora', 'cq_lantern', 'sh_balcony', 'cd_ginkgo', 'hs_trunk', 'su_mushroom', 'bj_n_willow', 'cq_n_fig', 'sh_n_plane', 'cd_n_bamboo', 'hs_n_pine', 'su_n_monstera', 'svgBambooTL', 'svgPalaceTL', 'svgHutongTL', 'svgLampTL', 'svgHuiTL', 'svgHutongLampTL'];

/** dark：近景往 ink 压几成（框景用：四角的大近景深一档，框得住） */
export const Near: React.FC<{kinds: NearKind[]; p: BgPal; f: number; keep?: Rect; mul?: number; dark?: number; mirrorRight?: boolean}> = ({kinds, p: p0, f, keep, mul = 1, dark = 0, mirrorRight}) => {
  const p = dark > 0 ? {...p0, nearA: mix(p0.nearA, V.ink, dark), nearB: mix(p0.nearB, V.deep, dark), nearC: mix(p0.nearC, p0.nearB, dark * .5)} : p0;
  return (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
    {kinds.map((k) => { if (isTraced(k)) return <TracedPiece key={k} id={k} p={p} f={f} keep={keep} mul={mul} mirrorRight={mirrorRight} />; const C = PIECES[k as Exclude<NearKind, TracedId>]; return <C key={k} p={p} f={f} keep={keep} />; })}
  </svg>
  );
};
