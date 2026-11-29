// 线路图片尾的排布：一组一站，排成一条「旅叶知微线」从左往右；参与四个组以上的人各有一条快线，和干线平行、在他参与的站打停站点。
// 数据：stations.json（from_committee.py 从组委会的名单 md 转出来）。这里只算位置和时间，不画东西。
import raw from './stations.json';

export const W = 1920, H = 1080;
export const PEND = '⁣';
export const clean = (s: string) => s.replace(PEND, '');
export const isPend = (s: string) => s.endsWith(PEND);

export type Block = {role?: string; names: string[]};
export type Sec = 'core' | 'group' | 'proj' | 'main' | 'city' | 'item' | 'thanks';
export type StationRaw = {id: string; name: string; kicker: string; sec: Sec; unit: string; blocks: Block[]; clip?: string | null; stamp?: string};
export const RAW = raw as unknown as StationRaw[];

/** 这些职位写的是单位、场地、平台，不是人：不计人数、不进快线 */
export const NON_PERSON = new Set(['主办方', '承办方', '物料支持', '场地支持', '合作品牌', '合作组织', '票务', '线下承办', '资源合作平台', '出品', 'AI伙伴']);
/** 快线门槛：出现在几个「组或项目」里（主线五站算一个项目、线下各城算一个） */
export const EXPRESS_MIN = 4;

// ───────── 字宽（方圆体近似：汉字 1，拉丁 .56，数字 .6，空格 .3） ─────────
export const tw = (s: string, size: number) => [...clean(s)].reduce((a, ch) => a + (/[\u0000-ÿ]/.test(ch) ? (/[0-9]/.test(ch) ? .6 : ch === ' ' ? .3 : .56) : 1), 0) * size;

// ───────── 竖向版式 ─────────
export const FS = {kicker: 24, name: 52, role: 24, person: 32, tag: 24, label: 24} as const;
export const TOP = 120;                    // 上下守 120
export const LANE_Y0 = 204;                // 第一条快线
export const LANE_GAP = 27;
export const FOCUS_X = 600;                // 到站时站点停在画面这个横坐标
export const LABEL_X = 64;                 // 快线名字钉在左边

// ───────── 人：谁出现在哪些站、算哪个组 ─────────
type P = {name: string; units: Set<string>; stops: number[]};
const people = new Map<string, P>();
RAW.forEach((s, i) => s.blocks.forEach((b) => {
  if (b.role && NON_PERSON.has(b.role)) return;
  b.names.forEach((n0) => {
    const n = clean(n0);
    const p = people.get(n) ?? {name: n, units: new Set(), stops: []};
    p.units.add(s.unit);
    if (p.stops[p.stops.length - 1] !== i) p.stops.push(i);
    people.set(n, p);
  });
}));
export const PEOPLE = people;

// 快线配色：夜色底上要分得开，又不能比名字（奶白）更抢；主绿 #84b403 留给列车
const LINE_COLORS = ['#f2d16b', '#7fc8c0', '#ef9a7c', '#a9c4ff', '#d5a8f0', '#f5a3c0', '#b9dc78', '#f0b366', '#86d39b', '#e7d9a8', '#9fb7c9', '#d9a27f'];
export type Express = {name: string; lane: number; color: string; stops: number[]; units: number};
export const EXPRESS: Express[] = [...people.values()]
  .filter((p) => p.units.size >= EXPRESS_MIN)
  .sort((a, b) => b.units.size - a.units.size || a.stops[0] - b.stops[0])
  .map((p, i) => ({name: p.name, lane: i, color: LINE_COLORS[i % LINE_COLORS.length], stops: p.stops, units: p.units.size}));
export const EXPRESS_BY = new Map(EXPRESS.map((e) => [e.name, e]));
export const LANES = EXPRESS.length;
export const laneY = (lane: number) => LANE_Y0 + lane * LANE_GAP;
export const TRUNK_Y = LANE_Y0 + LANES * LANE_GAP + 14;
export const SIGN_Y = TRUNK_Y + 26;                 // 站牌小字（组别）的顶
export const NAMES_Y = TRUNK_Y + 142;               // 名单从这里往下
export const NAMES_BOTTOM = H - TOP;
/** 只在两个组里出现的人：名字后面挂一个小换乘标，写他的另一站 */
export const transferOf = (name: string, here: number): string | null => {
  const p = people.get(name);
  if (!p || p.units.size !== 2 || EXPRESS_BY.has(name)) return null;
  const other = p.stops.find((i) => RAW[i].unit !== RAW[here].unit);
  return other == null ? null : shortName(RAW[other]);
};
export const shortName = (s: StationRaw) => (s.sec === 'city' ? `${s.name}·线下` : s.name.replace(/《.*》|（.*）/g, ''));

// ───────── 一站的名单排成几栏 ─────────
export type Cell = {kind: 'role' | 'name'; text: string; x: number; y: number; pend?: boolean; express?: Express; transfer?: string | null; person: boolean};
export type Laid = {s: StationRaw; i: number; x: number; w: number; cells: Cell[]; colsW: number; clip?: {x: number; y: number; w: number; h: number}; signW: number};
const ROW = {role: 40, name: 46};
const COL_GAP = 64;
const layStation = (s: StationRaw, i: number): Omit<Laid, 'x'> => {
  const cells: Cell[] = [];
  const maxY = NAMES_BOTTOM - ROW.name;
  let cx = 0, cy = 0, colW = 0;
  const newCol = () => { cx += colW + COL_GAP; cy = 0; colW = 0; };
  for (const b of s.blocks) {
    const person = !(b.role && NON_PERSON.has(b.role));
    const need = (b.role ? ROW.role : 0) + ROW.name * Math.min(2, b.names.length);
    if (cy > 0 && cy + need > maxY - NAMES_Y + ROW.name) newCol();
    if (b.role) { cells.push({kind: 'role', text: b.role, x: cx, y: cy, person}); colW = Math.max(colW, tw(b.role, FS.role)); cy += ROW.role; }
    for (const n0 of b.names) {
      if (NAMES_Y + cy > maxY) { newCol(); }
      const n = clean(n0);
      const ex = person ? EXPRESS_BY.get(n) : undefined;
      const tr = person ? transferOf(n, i) : null;
      cells.push({kind: 'name', text: n, x: cx, y: cy, pend: isPend(n0), express: ex, transfer: tr, person});
      colW = Math.max(colW, tw(n, FS.person) + (ex ? 26 : 0) + (tr ? tw(tr, FS.tag) + 64 : 0));
      cy += ROW.name;
    }
    cy += 18;
  }
  const colsW = cx + colW;
  const signW = Math.max(tw(s.name, FS.name), tw(s.kicker, FS.kicker) + 40);
  let clip: Laid['clip'];
  if (s.clip) {
    const h = Math.min(NAMES_BOTTOM - NAMES_Y + 40, 340), w = h * 16 / 9;
    clip = {x: colsW + 90, y: -40, w, h};
  }
  const w = Math.max(signW, clip ? clip.x + clip.w : colsW);
  return {s, i, w, cells, colsW, clip, signW};
};

const GAP = 260;           // 站与站之间的空（列车开过去的那段）
export const LAID: Laid[] = (() => {
  let x = 0;
  return RAW.map((s, i) => {
    const l = layStation(s, i);
    const out = {...l, x};
    x += l.w + GAP + (RAW[i + 1] && RAW[i + 1].sec !== s.sec ? 180 : 0);
    return out;
  });
})();
export const LINE_END = LAID[LAID.length - 1].x + LAID[LAID.length - 1].w + 600;   // 终点站「须弥·10.27」

// ───────── 人数：到第 i 站为止上过车的人（去重） ─────────
export const RIDERS: number[] = (() => {
  const seen = new Set<string>();
  return RAW.map((s) => {
    s.blocks.forEach((b) => { if (!(b.role && NON_PERSON.has(b.role))) b.names.forEach((n) => seen.add(clean(n))); });
    return seen.size;
  });
})();
export const TOTAL_RIDERS = RIDERS[RIDERS.length - 1];

// ───────── 时间：到站、慢慢扫过名单、开往下一站（关键帧 + 单调三次插值，速度连续） ─────────
export const T0 = 30;
const READ_V = 2.2;        // 扫过名单的速度 px/帧（大合唱的演唱名单 ×2）
const RUN_V = 12;          // 站间速度
export type Key = {t: number; x: number};
export const STOPS: {arr: number; dep: number}[] = [];
export const KEYS: Key[] = (() => {
  const ks: Key[] = [{t: 0, x: LAID[0].x - FOCUS_X - 360}];
  let t = T0 + 70;
  LAID.forEach((l) => {
    const xa = l.x - FOCUS_X;
    const people = l.cells.filter((c) => c.kind === 'name').length;
    const xd = Math.max(xa + 60, l.x + l.w - (W - 150));
    const rv = READ_V * (l.s.unit === '大合唱' ? 2 : 1);
    const dwell = Math.max(Math.min(130 + people * 7, 400), (xd - xa) / rv);
    ks.push({t, x: xa});
    ks.push({t: t + dwell, x: xd});
    STOPS.push({arr: t, dep: t + dwell});
    const next = LAID[l.i + 1];
    const dist = (next ? next.x - FOCUS_X : LINE_END - W * .5) - xd;
    t += dwell + Math.max(54, dist / RUN_V);
  });
  ks.push({t, x: LINE_END - W * .5});
  return ks;
})();
export const LINE_FRAMES = Math.round(KEYS[KEYS.length - 1].t + 120);

/** Fritsch–Carlson 单调三次：经过每个关键帧，不过冲，一阶导连续 */
const slopes = (() => {
  const n = KEYS.length, d: number[] = [], m: number[] = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((KEYS[i + 1].x - KEYS[i].x) / (KEYS[i + 1].t - KEYS[i].t));
  for (let i = 1; i < n - 1; i++) {
    const a = d[i - 1], b = d[i];
    m[i] = a * b <= 0 ? 0 : (2 * a * b) / (a + b);
  }
  return m;
})();
export const camX = (f: number) => {
  if (f <= KEYS[0].t) return KEYS[0].x;
  for (let i = 0; i < KEYS.length - 1; i++) {
    const a = KEYS[i], b = KEYS[i + 1];
    if (f <= b.t) {
      const h = b.t - a.t, u = (f - a.t) / h;
      const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u, h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2;
      return h00 * a.x + h10 * h * slopes[i] + h01 * b.x + h11 * h * slopes[i + 1];
    }
  }
  return KEYS[KEYS.length - 1].x;
};
/** 现在停在（或刚过）第几站 */
export const stationAt = (f: number) => {
  let k = -1;
  STOPS.forEach((s, i) => { if (f >= s.arr - 20) k = i; });
  return k;
};

// ───────── 段落：左上角的小标题 ─────────
export const SEC_LABEL: Record<Sec, [string, string]> = {
  core: ['始发站', 'DEPARTURE'], group: ['生日会制作组', 'STAFF'], proj: ['独立项目', 'PROJECTS'], main: ['主线·五站', 'MAIN STORY'],
  city: ['线下活动·十三城', 'OFFLINE'], item: ['单品制作', 'PROGRAMME'], thanks: ['特别鸣谢', 'SPECIAL THANKS'],
};
