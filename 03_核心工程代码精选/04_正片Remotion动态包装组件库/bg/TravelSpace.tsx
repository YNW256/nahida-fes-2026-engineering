// 背景库的总组件：一张卡（主体）放进这一章的那片空间里，前后各有层。
//   <TravelSpace chapter="beijing" shot={1}>{卡}</TravelSpace>
// 从后到前：天 → 光（日盘 / 月）→ 天上的云 → 远景城 → 后一层雾 / 云海 → 路线大弧 → 纹样 → 【主体】→ 前一层雾 / 云海 → 近景 → 落叶。
// 视差（验收表三）：天 .34、光 .4、云 .46、远景 .44、路线 .55、纹样 .62、主体 .85、前雾 1.1、近景 1.16、落叶 1.2。
// 镜头两部分：机位（chapters.ts 的 shot.x，换卡就换）+ 这一镜里慢慢横移的 drift。天和光只跟 drift 走（离得无穷远，换机位不动，光永远在右上）。
// 接口说明：共享笔记「背景库_接口说明.md」；规矩和编号见 04_视觉/视觉语言/v3/延伸/transit/记录.md「背景库」。
import React, {useId} from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {bez} from '../../lib/motion';
import {CHAPTERS, ChapterId} from './chapters';
import {BigClouds, PatternKind, Pattern, WeatherBack, WeatherFront, WeatherKind} from './deco';
import {CITY_W, FarCity} from './far';
import {Near, NearKind, TL_PIECES, TR_PIECES} from './near';
import {Base, Tod, TOD, bgPal} from './pal';
import {RouteKind, Routes, Swoosh} from './route';
import {LightKind, Light, Sky} from './sky';
import {Family, variantById} from './variants';
import {SUN_STD} from './Sun';
export type {Family};

export type BgLayer = 'sky' | 'light' | 'far' | 'route' | 'pattern' | 'weather' | 'near';
export const K = {sky: .34, light: .4, cloud: .46, far: .44, route: .55, pattern: .62, subject: .85, fog: 1.1, near: 1.16, drop: 1.2};

export type TravelSpaceProps = {
  /** 第九轮（14、39 换站镜头往右摇）：贴右边的近景件按它贴边的那条边镜像接一截，摇镜头时不露出断口 */
  extendNear?: boolean;
  /** 第九轮回看：把某几件近景换成别的件（换站镜头用完整的长件代替贴边的角件） */
  nearSwap?: Record<string, string>;
  chapter: ChapterId;
  /** 机位编号（chapters.ts 的 shots，0 = 站名卡） */
  shot?: number;
  /** 背景库编号（如 'BJ-03'）：底、时段、光型、纹样一次给齐；下面单项给了就覆盖它 */
  variant?: string;
  base?: Base; tod?: Tod; light?: LightKind; pattern?: PatternKind; weather?: WeatherKind[]; routes?: RouteKind[]; near?: NearKind[];
  /** 构图：'wide' 城拉远（天大）/ 'mid' / 'close' 城放大；bold 路线加重；alt 换另一套近景；big 加左下大圆窗 */
  frame?: 'wide' | 'mid' | 'close'; bold?: boolean; alt?: boolean; big?: boolean;
  /** 大特写再放大多少倍（夜·大特写用 1.5，地标占半边） */
  closeK?: number;
  /** 直接指定用第几套近景（0–2）；不给就按机位轮流 */
  nearSet?: number;
  /** 构图家族（协调会话 10-25 第二轮意见：一眼分得出的不同）：
   *  'classic' 经典（城在中下、角上近景）· 'closeup' 远景大特写（这一章的地标放大 2–2.6 倍，只露一截，被画面边和卡裁掉）
   *  · 'horizon' 低地平线大天空（城沉到底部一条，上面是光和云）· 'arcs' 路线大弧主导（两三条大弧斜穿全画面）
   *  · 'frame' 近景框景（近景放大，从两个对角围成框） */
  family?: Family;
  /** 0–1，覆盖时段的明暗（来信卡从白天淡进夜、夜淡出用）；不给就按时段、来信机位默认 1 */
  night?: number;
  /** 窗灯 0–1，默认跟 night */
  lights?: number;
  /** 镜头从 fromShot 的机位移到 shot（前 move 帧，镜头缓动 .45,0,.55,1） */
  fromShot?: number; move?: number;
  /** 这一镜里镜头慢慢横移多少（视差 1 的像素，整镜从 −drift/2 走到 +drift/2），默认 90；0 = 不动 */
  drift?: number;
  /** 公用慢漂镜头（检查点 1 统一决定：停稳以后整屏不能冻住）。速度倍数，默认 1；0 = 关（横移回到两头缓停的老样子、不推）。
   *  开着时：横移匀速、不缓停（整镜走 drift 那么多）；同时极慢地推，每 8 秒推 1.5%（各层按视差系数放大，主体 .85 约 1.3%），停稳以后也不停。
   *  只用 TravelBack 的会话：卡自己用 slowCam() / subjectStyle() 跟着推，别让背景动、卡不动 */
  slow?: number;
  /** 太阳（夜里是月亮）的位置，默认 [1790, 70] 右上角。牌子挡住右上角时可以挪（往上边、往右边挪，别挪到左边：光要从右上来） */
  sun?: [number, number];
  /** 直接给镜头：相对这一机位的横向位置（视差 1 的像素），给了就替换 drift（天和光仍只跟 drift 走）。
   *  camRange = cam 会走到的范围，远景城、路线、天气按它补宽，两头不露边；默认 [−1100, 1600] */
  cam?: number; camRange?: [number, number];
  /** 安静框（画面坐标 [x, y, w, h]）：框里把路线、纹样、天气淡掉，框外约 70 px 渐回来；远景城和天不动。给卡上的小字让位。
   *  quietK = 框里留几成（默认 0；江水那种宽带整块挖掉后框里会比周围暗一点，嫌显眼就给 .3） */
  quiet?: [number, number, number, number][]; quietK?: number;
  /** 0–1：背景让开给交通工具（换站用，检查点 2 审查第 3 条）：天气、纹样、keepRoute 以外的路线全部淡掉；stripFar 时远景城也淡掉（飞机高飞，下面只有云）。
   *  只留天、日盘、一个地标剪影、一道路线弧 */
  strip?: number; keepRoute?: RouteKind; stripFar?: boolean;
  /** 0–1：背景主动变空（路线、纹样、天气淡掉四成），主体到位时用；或者给 calmAt（帧号），从那一帧起 24 帧里变空 */
  calm?: number; calmAt?: number;
  /** 镜头推近：0 = 不推；每层按视差系数放大 1 + zoom·k，绕 origin（默认画面中心） */
  zoom?: number; origin?: [number, number];
  /** 主体跟镜头漂移的系数，默认 .85；0 = 主体自己管位置 */
  subjectK?: number;
  /** 主体（卡）在画面里的框：近景按它重新摆，沿对角推到不进卡里写字的地方（卡边往里 50，再留 16）。不给就按报幕卡 72% 宽居中算好的位置 */
  subject?: {x: number; y: number; w: number; h: number};
  /** 近景让到卡框（subject）往里多少 px：默认 NEAR_IN = 90（检查点 5 起近景可以压住卡的边和角）；卡的字离边近的，传大一点（比如 120），传 0 = 近景完全不碰卡。
   *  也可以按边给：{t, r, b, l}，没写的边用 90。例：底边有机读码带的集章卡传 {b: 0} */
  nearIn?: number | {t?: number; r?: number; b?: number; l?: number};
  /** 关掉某几层（简化 / 调试） */
  hide?: BgLayer[];
  /** 覆盖帧号（默认 useCurrentFrame）、整镜帧数（默认 useVideoConfig） */
  f?: number; total?: number;
  id?: string;
  children?: React.ReactNode;
};

const camE = bez(.45, 0, .55, 1), calmE = bez(.33, 0, .2, 1);

/** 公用慢漂镜头：这一帧镜头横移多少（视差 1 的像素）、推近多少（视差 1 的放大量）。
 *  slow > 0：横移匀速（整镜从 −drift/2 走到 +drift/2，过了这一镜也接着走），推近每 8 秒 1.5%；slow = 0：横移两头缓停、不推。
 *  extra = 给了 cam 时额外叠上的慢横移（从第 0 帧的 0 开始，不改 cam 第 0 帧的位置） */
export const SLOW_PUSH = .015 / 480;
export const slowCam = ({f, total, drift = 90, slow = 1}: {f: number; total: number; drift?: number; slow?: number}) => {
  const T = Math.max(1, total);
  if (slow <= 0) return {pan: drift * (camE(clamp01(f / T)) - .5), zoom: 0, extra: 0};
  return {pan: drift * (f / T - .5), zoom: slow * SLOW_PUSH * f, extra: slow * (90 / 480) * f};
};
/** 只用 TravelBack 的会话：卡（主体）跟着慢漂镜头走的 transform（视差 .85，绕画面中心或 origin） */
export const subjectStyle = (o: {f: number; total: number; drift?: number; slow?: number; k?: number; origin?: [number, number]}): React.CSSProperties => {
  const s = slowCam(o), k = o.k ?? .85, [x, y] = o.origin ?? [960, 540];
  return {transformOrigin: `${x}px ${y}px`, transform: `translate(${-s.pan * k}px, 0px) scale(${1 + s.zoom * k})`};
};
export const SUBJECT = {x: 240, y: 120, w: 1440, h: 840};
/** 近景让到卡框往里多少（原来 50：近景碰不到卡，用户说遮得太少）；近景整体放大多少 */
export const NEAR_IN = 90, NEAR_MUL = 1.3;

/** 安静框的遮罩：整屏不透明，框（往外扩 36 px）里透明，边上高斯模糊成约 70 px 的渐变 */
const quietMask = (boxes: [number, number, number, number][], keepK = 0, circles: [number, number, number][] = [], circleKeep = 0, band?: [number, number]) => {
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='1920' height='1080'><defs><filter id='b' x='-50%' y='-50%' width='200%' height='200%'><feGaussianBlur stdDeviation='18'/></filter>`
    + `<mask id='m'><rect width='1920' height='1080' fill='white'/><g filter='url(#b)'>${boxes.map(([x, y, w, h]) => `<rect x='${x - 36}' y='${y - 36}' width='${w + 72}' height='${h + 72}' rx='40' fill='black' fill-opacity='${1 - keepK}'/>`).join('')}${circles.map(([x, y, r]) => `<circle cx='${x}' cy='${y}' r='${r}' fill='black' fill-opacity='${1 - circleKeep}'/>`).join('')}${band ? `<rect x='-200' y='-200' width='${band[0] + 200}' height='1480' fill='black'/><rect x='${band[1]}' y='-200' width='${2200 - band[1]}' height='1480' fill='black'/>` : ''}</g></mask></defs>`
    + `<rect width='1920' height='1080' fill='white' mask='url(#m)'/></svg>`;
  const url = `url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`;
  return {maskImage: url, WebkitMaskImage: url, maskSize: '1920px 1080px', WebkitMaskSize: '1920px 1080px', maskRepeat: 'no-repeat', WebkitMaskRepeat: 'no-repeat'} as React.CSSProperties;
};
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

/** 把 props 算成这一帧的样子（后层、前层共用） */
const useTravel = (props: TravelSpaceProps) => {
  const fNow = useCurrentFrame(), {durationInFrames} = useVideoConfig();
  const f = props.f ?? fNow, total = props.total ?? durationInFrames;
  const c = CHAPTERS[props.chapter], v = props.variant ? variantById(props.variant) : undefined;
  const shotI = Math.max(0, Math.min(c.shots.length - 1, props.shot ?? 0)), shot = c.shots[shotI];
  const base = props.base ?? v?.base ?? c.base, tod = props.tod ?? v?.tod ?? c.tod;
  const light = props.light ?? v?.light ?? c.light, pattern = props.pattern ?? v?.pattern ?? c.pattern;
  const family: Family = props.family ?? v?.family ?? 'closeup';          // 各章默认就是「这一章的大形」
  const addW: WeatherKind[] = [...(v?.addWeather ?? []), ...(family === 'horizon' ? ['bigclouds' as const] : [])];
  const weather = props.weather ?? [...c.weather, ...addW.filter((w) => !c.weather.includes(w))], routes = props.routes ?? c.routes;
  const shift = props.alt ? 1 : v?.nearShift ?? 0, fam0 = family;
  // 框景：这一镜那一套再加上它下一套（两条对角各一对，四个角都有近景，围成一个框）
  // 右上角是日盘的地方（暖色焦点要完整露出）：默认的近景套里去掉右上角那几件；框景用左上 + 右下 + 左下三个角
  const noTR = (n: NearKind[]) => n.filter((k) => !TR_PIECES.includes(k));
  const nearOf = (i: number) => props.near ?? noTR(fam0 === 'frame'
    ? [...c.near[(props.nearSet ?? i + shift) % c.near.length], ...c.near[((props.nearSet ?? i + shift) + 1) % c.near.length]]
    : c.near[(props.nearSet ?? i + shift) % c.near.length]), near = nearOf(shotI);
  const frame = props.frame ?? v?.frame ?? 'mid', bold = props.bold ?? v?.bold ?? false, big = props.big ?? v?.big ?? false;
  const night = clamp01(props.night ?? shot.night ?? TOD[tod].night);
  const p = bgPal(base, night >= 1 ? 'night' : tod, night);
  // 背景里的窗灯只亮一半多（地标先亮），夜里的暖灯要少而集中
  // 夜里的暖色焦点是一处窗灯：SVG 长卷每卷已经只留一处暖（其余冷的小点），这里整卷点亮（检查点 4：夜版大多没有暖窗）
  const lights = props.lights ?? clamp01((night - .55) / .4);
  const hide = new Set(props.hide ?? []);
  // SVG 渐变、遮罩的 id 每个背景唯一（同一帧里有两个背景时——比如总览、收卡叠两张——id 撞了，后面的会吃到前面的天色：夜版显示成白天）
  const uid = useId().replace(/[^a-zA-Z0-9]/g, ''), id = props.id ?? `ts-${props.chapter}-${shotI}-${uid}`;
  // 镜头：机位（换卡就换）+ 这一镜里的慢横移
  const mv = props.move ?? 48;
  const camShot = props.fromShot !== undefined ? c.shots[props.fromShot].x + (shot.x - c.shots[props.fromShot].x) * camE(clamp01(f / mv)) : shot.x;
  const D = props.drift ?? 90, sl = slowCam({f, total, drift: D, slow: props.slow}), drift = sl.pan;
  const rel = props.cam !== undefined ? props.cam + sl.extra : drift, cam = camShot + rel;          // rel：镜头相对机位的位置（纹样、近景、主体跟它走）
  const calmK = Math.max(clamp01(props.calm ?? 0), props.calmAt !== undefined ? calmE(clamp01((f - props.calmAt) / 24)) : 0);
  const calm = 1 - .4 * calmK;
  const z = (props.zoom ?? 0) + sl.zoom, [ox, oy] = props.origin ?? [960, 540];
  /** 一层的横移 + 推近。给了 origin（换站 Hop 的推近）：推近（zoom）绕 origin、背景自己的慢推（slowCam）仍绕画面中心——
   *  第六轮：原来两个一起绕 origin，换站第 0 帧比收卡最后一帧挪了几个像素。没给 origin 的照旧（一个 scale 绕中心） */
  const zT = (k: number, tx: number): React.CSSProperties => props.origin
    ? {transformOrigin: '0 0', transform: `translate(${tx}px, 0px) translate(${ox}px, ${oy}px) scale(${1 + (props.zoom ?? 0) * k}) translate(${-ox}px, ${-oy}px) translate(960px, 540px) scale(${1 + sl.zoom * k}) translate(-960px, -540px)`}
    : {transformOrigin: `${ox}px ${oy}px`, transform: `translate(${tx}px, 0px) scale(${1 + z * k})`};
  /** 一层：按视差 k 横移（true = 跟机位和镜头走；false = 只跟镜头相对机位的那一截；'sky' = 天和光，只跟 drift），推近时按 k 放大 */
  const L = (k: number, fromShot: boolean | 'sky', node: React.ReactNode, op = 1) => (
    <AbsoluteFill style={{...zT(k, -(fromShot === 'sky' ? drift : fromShot ? cam : rel) * k), opacity: op}}>{node}</AbsoluteFill>
  );
  const range = props.cam !== undefined ? (props.camRange ?? [-1100, 1600]) : undefined;
  const maxX = Math.max(Math.max(...c.shots.map((s) => s.x)) + D, range ? camShot + range[1] : -Infinity);
  const minX = range ? Math.min(0, camShot + range[0]) : 0;
  const worldW = (k: number) => 1920 + maxX * k + 400;
  // 纹样：一块大圆，放在近景没占的那个角（左上有近景就放左下，否则放左上），不和右上的日盘抢
  const patOf = (n: NearKind[]) => (n.some((k) => TL_PIECES.includes(k)) ? {cx: 280, cy: 900, r: 600} : {cx: 240, cy: 160, r: 560});
  const pat = patOf(near);
  // 移机位时：近景、纹样跟着机位走（旧机位的从左边扫出去，新机位的从右边扫进来）
  const fromI = props.fromShot !== undefined && props.fromShot !== shotI ? props.fromShot : undefined;
  //   近景离镜头最近，扫得最快：位移至少 2400 px（不然比画面还宽的那几件会留在画面里）；纹样边走边交叉淡换
  const dX = fromI !== undefined ? Math.abs(shot.x - c.shots[fromI].x) : 0;
  const sweep = (k: number, x: number) => -(cam - rel - x) * (k >= 1 && dX > 0 ? Math.max(k, 2400 / dX) : k);
  const mvT = camE(clamp01(f / mv));
  // 近景让开卡里写字的地方：卡的框往里 50 px。不给 subject 就按「画面正中 1440 × 840」算（纸与章的票最大到这么大）
  // 检查点 5（用户：「对角近景多遮一点，约占画面宽 12–18%，要真的挡住一点东西才有空间感」）：近景放大一档（NEAR_MUL），
  // 让开的框再往里收到 NEAR_IN——近景可以压住卡的边框和四角，压不到写字的地方
  // nearIn 可以按边给（第六轮：58 集章卡底边是机读码带，近景压进 90 px 正好盖住那一行 → 那张卡传 {b: 0}）
  const sb = props.subject ?? SUBJECT, ni = props.nearIn ?? NEAR_IN;
  const [nt, nr, nb, nl] = typeof ni === 'number' ? [ni, ni, ni, ni] : [ni.t ?? NEAR_IN, ni.r ?? NEAR_IN, ni.b ?? NEAR_IN, ni.l ?? NEAR_IN];
  const keep = {x: sb.x + nl, y: sb.y + nt, w: sb.w - nl - nr, h: sb.h - nt - nb};
  // 日盘（白天的暖色焦点）要完整露出（检查点 2 第 3 条）：放在卡右边那条空里，和卡之间至少 40 px 的天，不被画面边、卡切开
  // 统一的 Sun（Sun.tsx）：标准半径和高度；横向放在卡右边那条空里（和卡之间 40 px），但不超出离右边 40 px 的线
  const sunR = SUN_STD.r, sunAt = {at: [Math.min(1920 - 40 - sunR, Math.max(SUN_STD.x, sb.x + sb.w + 40 + sunR)), SUN_STD.y] as [number, number], r: sunR};
  const closeK = props.closeK ?? v?.closeK ?? 1;
  return {closeK, sunAt, family, keep, f, c, shotI, base, light, pattern, weather, routes, near, night, p, lights, hide, id, cam, drift, rel, calm, z, ox, oy, zT, L, maxX, minX, range, worldW, pat, frame, bold, big, fromI, nearOf, patOf, sweep, mvT, shotX: shot.x};
};

/** 后层：天 → 光 → 云 → 远景城 → 后雾 / 云海 → 路线大弧 → 纹样。可以单独当卡的底（比如纸与章报幕卡的 Bg 插口） */
export const TravelBack: React.FC<TravelSpaceProps> = (props) => {
  const t = useTravel(props), {p, f, c, hide, L, calm, weather, id} = t;
  const cityW = CITY_W[c.city];
  const fs = t.frame === 'wide' ? .8 : t.frame === 'close' ? 1.28 : 1, fy = t.frame === 'wide' ? 150 : t.frame === 'close' ? -30 : 0;
  // 给了 cam：镜头往左走到 minX 时远景城左边也不露（整卷再往左挪）
  const x0 = Math.min(c.place.x, t.minX * K.far - 40);
  const st = Math.max(0, Math.min(1, props.strip ?? 0));
  const sunC: [number, number, number][] = hide.has('light') || (t.light === 'none' && t.night < .5) ? [] : [[...(props.sun ?? t.sunAt.at), t.sunAt.r * 2.05]];
  // 远景城按构图家族摆：经典照章配置；大特写把地标那一点放大摆到指定处（只跟镜头相对机位那一截走，视差稍大）；低地平线整卷沉下去只露天际线；大弧主导城往下沉、再淡一点
  let city = {x: x0 - t.cam * K.far, y: c.place.y + fy, s: Math.max(c.place.s * fs, (1920 - (t.range ? Math.min(0, x0) : 0) + t.maxX * K.far + 200) / cityW), depth: t.cam * .1, op: 1 - p.hazeK};
  if (t.family === 'closeup') {
    // 单号机位再放大一点、往里挪一点（同一章换卡换构图，不换底）
    const odd = t.shotI % 2 === 1, cu = {...c.closeup, s: c.closeup.s * (odd ? 1.15 : 1) * t.closeK, sx: c.closeup.sx + (odd ? 70 : 0)};          // closeK：夜·大特写再放大，地标占半边
    city = {x: cu.sx - cu.ax * cu.s - t.rel * .6, y: cu.sy - 1080 + (1080 - cu.ay) * cu.s, s: cu.s, depth: 0, op: Math.min(.92, 1 - p.hazeK * .45)};
    // （检查点 4：原来这里给大特写左右加了渐隐裁切，读成一道竖缝，去掉；太阳不被楼压住靠日盘一圈的安静区）
  } else if (t.family === 'horizon') city = {...city, y: city.y + 430};
  else if (t.family === 'arcs') city = {...city, y: city.y + 170, op: city.op * .8};
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: p.skyLow}}>
      {!hide.has('sky') && L(K.sky, 'sky', <Sky p={p} id={id} />)}
      {!hide.has('light') && L(K.light, 'sky', <Light p={p} kind={t.light} night={t.night} f={f} id={id} big={t.big} at={props.sun ?? t.sunAt.at} r={t.sunAt.r} beamOp={1 - Math.max(0, Math.min(1, props.strip ?? 0))} />)}
      {/* 路线大弧（大弧家族以外）：画在远景城后面、不透明（地标把它挡住），日盘一圈和安静框里让开 */}
      {!hide.has('route') && t.family !== 'arcs' && <AbsoluteFill style={quietMask(props.quiet ?? [], props.quietK ?? 0, sunC)}>
        {st > 0
          ? <>{L(K.route, true, <Routes kinds={t.routes.filter((r) => r === props.keepRoute)} p={p} f={f} width={t.worldW(K.route)} bold={t.bold} op={calm} />)}
            {L(K.route, true, <Routes kinds={t.routes.filter((r) => r !== props.keepRoute)} p={p} f={f} width={t.worldW(K.route)} bold={t.bold} op={calm} />, 1 - st)}</>
          : L(K.route, true, <Routes kinds={t.routes} p={p} f={f} width={t.worldW(K.route)} bold={t.bold} op={calm} />)}
      </AbsoluteFill>}
      {/* 远景城：第七轮（31，用户：太阳「居然是在大楼图层的前面，这真的是太阳吗？」）——不再在日盘一圈把城淡掉，太阳在最远一层，楼挡得住它；大特写只露地标那一段 */}
      {!hide.has('far') && <AbsoluteFill><AbsoluteFill style={{...t.zT(K.far, 0), opacity: props.stripFar ? 1 - st : 1}}>
        <FarCity city={c.city} p={p} base={t.base} night={t.night} lights={t.lights} f={f} x={city.x} depth={city.depth} s={city.s} y={city.y} opacity={city.op} id={id} /></AbsoluteFill></AbsoluteFill>}
      {/* 安静区：卡上的小字（quiet）和日盘一圈（4K 自查：路线、航线不许从日盘上穿过去，日盘要完整） */}
      <AbsoluteFill style={quietMask(props.quiet ?? [], props.quietK ?? 0, sunC)}>
      {!hide.has('weather') && weather.includes('clouds') && L(K.cloud, true, <WeatherBack kinds={['clouds']} p={p} f={f} width={t.worldW(K.cloud)} />, calm * (1 - st))}
      {!hide.has('weather') && weather.includes('bigclouds') && L(K.cloud, false, <BigClouds p={p} f={f} />, calm * (1 - st))}
      {!hide.has('weather') && L(.5, true, <WeatherBack kinds={weather.filter((w) => w !== 'clouds' && w !== 'bigclouds')} p={p} f={f} width={t.worldW(.5)} />, calm * (1 - st))}
      {!hide.has('route') && t.family === 'arcs' && L(K.route, false, <Swoosh kinds={t.routes} p={p} f={f} />, 1)}
      {!hide.has('pattern') && t.pattern !== 'none' && (t.fromI === undefined
        ? L(K.pattern, false, <Pattern kind={t.pattern} p={p} {...t.pat} id={id} drift={f * .2} />, calm * (1 - st))
        : [t.fromI, t.shotI].map((i) => <AbsoluteFill key={i} style={{transform: `translateX(${t.sweep(K.pattern, c.shots[i].x) - t.rel * K.pattern}px)`, opacity: calm * (i === t.shotI ? t.mvT : 1 - t.mvT)}}><Pattern kind={t.pattern} p={p} {...t.patOf(t.nearOf(i))} id={`${id}-${i}`} drift={f * .2} /></AbsoluteFill>))}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

/** 前层：前雾 / 云海 → 近景（对角伸进来的扁平物）→ 落叶。透明底，盖在主体上面 */
export const TravelFront: React.FC<TravelSpaceProps> = (props) => {
  const t = useTravel(props), {p, f, hide, L, weather} = t;
  return (
    <AbsoluteFill style={{overflow: 'hidden', pointerEvents: 'none'}}>
      {!hide.has('weather') && L(K.fog, false, <WeatherFront kinds={weather.filter((w) => w === 'cloudsea' || w === 'fog')} p={p} f={f} floor={props.subject ? props.subject.y + props.subject.h : undefined} />)}
      {!hide.has('near') && (t.fromI === undefined
        ? L(K.near, false, <Near kinds={props.nearSwap ? t.near.map((k) => (props.nearSwap![k] ?? k) as NearKind) : t.near} p={p} f={f} keep={t.keep} mul={t.family === 'frame' ? 1.55 : NEAR_MUL} dark={t.family === 'frame' ? .35 : 0} mirrorRight={props.extendNear} />)
        : [t.fromI, t.shotI].map((i) => <AbsoluteFill key={i} style={{transform: `translateX(${t.sweep(K.near, t.c.shots[i].x) - t.rel * K.near}px)`}}><Near kinds={t.nearOf(i)} p={p} f={f} keep={t.keep} mul={t.family === 'frame' ? 1.55 : NEAR_MUL} dark={t.family === 'frame' ? .35 : 0} /></AbsoluteFill>))}
      {!hide.has('weather') && L(K.drop, false, <WeatherFront kinds={weather.filter((w) => w === 'leaves' || w === 'petals')} p={p} f={f} keep={t.keep} />)}
    </AbsoluteFill>
  );
};

/** 合体：后层 + 主体（按 subjectK 跟镜头漂、按 zoom 推近）+ 前层 */
export const TravelSpace: React.FC<TravelSpaceProps> = (props) => {
  const t = useTravel(props), k = props.subjectK ?? K.subject;
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <TravelBack {...props} />
      {props.children !== undefined && <AbsoluteFill style={t.zT(k, -t.rel * k)}>{props.children}</AbsoluteFill>}
      <TravelFront {...props} />
    </AbsoluteFill>
  );
};
