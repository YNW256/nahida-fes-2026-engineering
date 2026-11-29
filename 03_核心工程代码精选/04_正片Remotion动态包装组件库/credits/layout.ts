// 小票排版和时间表：每张小票拆成一行一行（行高固定、不靠浏览器排版），算出纸长；再按走纸速度排出每张的出纸、撕下时刻。
// 所有长度是 1080 下的 px，帧按 60 fps。
import {Block, LAST, RECEIPTS, Receipt, SECTIONS, Section, clean, isPend} from './roster';

export const PW = {80: 600, 58: 452} as const;     // 纸宽（80 mm / 58 mm 热敏纸）
export const PAD = 40;                             // 纸内左右边距
export const FS = {title: 56, sub: 28, meta: 24, role: 24, name: 32, name2: 26, group: 26, foot: 24} as const;

export type Row =
  | {k: 'gap'; h: number}
  | {k: 'icon'; h: number}
  | {k: 'invert' | 'title' | 'hero'; h: number; text: string}
  | {k: 'box'; h: number; text: string; sub?: string}
  | {k: 'sub' | 'foot' | 'memo' | 'stars'; h: number; text: string}
  | {k: 'meta'; h: number; l: string; r: string}
  | {k: 'rule'; h: number; ch: '-' | '=' | '*'}
  | {k: 'group'; h: number; text: string; block: number}
  | {k: 'role'; h: number; text: string; n: number; block: number}
  | {k: 'name'; h: number; text: string; pend: boolean; block: number; fs: number}
  | {k: 'name2'; h: number; a: string; b?: string; span?: boolean; block: number}
  | {k: 'total'; h: number; n: number}
  | {k: 'barcode'; h: number; code: string}
  | {k: 'seal'; h: number};

/** 粗量字宽（em）：汉字和全角 1，拉丁字母 .56，数字 .6，空格 .3 */
export const em = (s: string) => [...clean(s)].reduce((a, ch) => a + (/[\u0000-ÿ]/.test(ch) ? (/[0-9]/.test(ch) ? .6 : ch === ' ' ? .3 : .56) : 1), 0);

/** 定字号用的字宽（em）：方圆体 Bold Round 实测，ASCII 逐字查表，其余（汉字、全角标点、「·」「©」）都是 1。
 *  10-26 晚用户指出线下活动副标题飞出纸外：原来的 em() 把「·」大写字母估窄了，副标题也没有缩字。
 *  em() 还管着「名字两个一行还是独占一行」，改它会改行数、改片尾长度，所以另起这一个，只用来缩字号，不动排版。 */
const ASCII_ADV = [0.34,0.354,0.349,0.663,0.657,0.842,0.76,0.2,0.368,0.368,0.426,0.576,0.33,0.46,0.33,0.561,0.6,0.4,0.6,0.6,0.6,0.6,0.6,0.54,0.6,0.6,0.33,0.33,0.545,0.576,0.545,0.493,0.915,0.664,0.624,0.737,0.729,0.581,0.563,0.817,0.748,0.286,0.549,0.651,0.533,0.956,0.72,0.852,0.604,0.86,0.638,0.626,0.559,0.717,0.708,0.912,0.692,0.634,0.669,0.334,0.567,0.334,0.588,0.452,0.333,0.652,0.649,0.577,0.649,0.623,0.393,0.649,0.599,0.254,0.292,0.531,0.254,0.92,0.599,0.64,0.649,0.649,0.377,0.506,0.43,0.603,0.556,0.838,0.562,0.566,0.541,0.404,0.288,0.404,0.636];
export const emFit = (s: string) => [...clean(s)].reduce((a, ch) => { const c = ch.charCodeAt(0); return a + (c >= 32 && c < 127 ? ASCII_ADV[c - 32] : 1); }, 0);
/** 放不下就缩字号：base 是原字号，room 是能用的宽，ls 是字间距 */
export const fitFs = (s: string, base: number, room: number, ls = 0, min = 16) => Math.max(min, Math.min(base, Math.floor((room - ls * [...clean(s)].length) / emFit(s))));

const pad2 = (n: number) => String(n).padStart(2, '0');
export const NO_TOTAL = RECEIPTS.length + 1;      // 加上最后那张（结束卡）

export type Laid = {r: Receipt; i: number; rows: (Row & {y: number})[]; L: number; W: number; blockY: number[]; count: number};

const layout = (r: Receipt, i: number): Laid => {
  const W = PW[r.paper], inner = W - PAD * 2;
  const rows: Row[] = [];
  if (r.id === 'end') {
    rows.push({k: 'gap', h: 36}, {k: 'icon', h: 86}, {k: 'sub', h: 52, text: LAST.kicker}, {k: 'hero', h: 118, text: r.title}, {k: 'sub', h: 50, text: LAST.line},
      {k: 'gap', h: 18}, {k: 'meta', h: 34, l: `NO.${pad2(i + 1)}/${NO_TOTAL}`, r: '收银 纳西妲'}, {k: 'rule', h: 30, ch: '-'}, {k: 'gap', h: 14}, {k: 'seal', h: 262},
      {k: 'rule', h: 40, ch: '='}, {k: 'foot', h: 40, text: r.footer}, {k: 'gap', h: 44});
    let y = 0;
    return {r, i, rows: rows.map((row) => { const o = {...row, y}; y += row.h; return o; }), L: y, W, blockY: [], count: 0};
  }
  rows.push({k: 'gap', h: 44}, {k: 'icon', h: 86});
  if (r.head === 'invert') { rows.push({k: 'invert', h: 92, text: r.title}); if (r.sub) rows.push({k: 'sub', h: 50, text: r.sub}); }
  else if (r.head === 'box') rows.push({k: 'box', h: r.sub ? 150 : 104, text: r.title, sub: r.sub});
  else if (r.head === 'stars') { rows.push({k: 'stars', h: 34, text: '★'}, {k: 'title', h: 78, text: r.title}); if (r.sub) rows.push({k: 'sub', h: 44, text: r.sub}); rows.push({k: 'stars', h: 34, text: '★'}); }
  else { rows.push({k: 'title', h: 80, text: r.title}); if (r.sub) rows.push({k: 'sub', h: 44, text: r.sub}); }
  rows.push({k: 'gap', h: 14});
  // 机器打的两行：单号 / 收银（单品是「下一程」车次）；日期只在第一张和最后一张出现，一张票上 10.27 只出现一次
  rows.push({k: 'meta', h: 34, l: `NO.${pad2(i + 1)}/${NO_TOTAL}`, r: r.next ? `下一程 ${r.next}` : '收银 纳西妲'});
  if (r.blocks.length) rows.push({k: 'rule', h: 30, ch: '-'});
  const blockY: number[] = [];
  const all = new Set<string>();
  r.blocks.forEach((b: Block, bi) => {
    blockY.push(rows.length);
    if (b.group) rows.push({k: 'group', h: bi ? 58 : 48, text: b.group, block: bi});
    if (b.role) rows.push({k: 'role', h: 36, text: b.role, n: b.names.filter((n) => clean(n) !== '待定').length, block: bi});   // 数量 ×n 连没定的条目也算上（借物表三首歌写 ×3），只有「待定」空位不算
    if (!b.org) b.names.forEach((n) => { if (!isPend(n)) all.add(clean(n)); });   // 单位、场地、平台不算人数
    if (b.cols === 2) {
      const col = (inner - 24) / 2;
      const ns = [...b.names];
      while (ns.length) {
        const a = ns.shift()!;
        if (em(a) * FS.name2 > col) { rows.push({k: 'name2', h: 40, a, span: true, block: bi}); continue; }
        const nb = ns[0];
        if (nb !== undefined && em(nb) * FS.name2 > col) { rows.push({k: 'name2', h: 40, a, block: bi}); continue; }
        rows.push({k: 'name2', h: 40, a, b: ns.shift(), block: bi});
      }
    } else b.names.forEach((n) => {
      // 一行放不下就把这一行的字缩小（最小 26），不折行；待定的后面还要留「待定」两个点阵字的位置
      const room = inner - 26 - (isPend(n) && clean(n) !== '待定' ? 64 : 0);
      rows.push({k: 'name', h: 44, text: n, pend: isPend(n), block: bi, fs: fitFs(n, FS.name, room, 0, 22)});   // 10-26 晚：改用实测字宽，最小放到 22（LAVAZZA 那几个长店名）
    });
  });
  rows.push({k: 'rule', h: 34, ch: '-'});
  if (r.section !== 'thanks') rows.push({k: 'total', h: 48, n: all.size});
  if (r.memo) rows.push({k: 'memo', h: 36, text: `备注 ${r.memo}`});
  if (r.barcode) rows.push({k: 'gap', h: 10}, {k: 'barcode', h: 112, code: `1027${pad2(i + 1)}2026`});
  rows.push({k: 'rule', h: 30, ch: '='}, {k: 'foot', h: 40, text: r.footer}, {k: 'gap', h: 60});
  let y = 0;
  const out = rows.map((row) => { const o = {...row, y}; y += row.h; return o; });
  return {r, i, rows: out, L: y, W, blockY: blockY.map((k) => out[k].y), count: all.size};
};

export const LAID: Laid[] = RECEIPTS.map(layout);
/** 最后一张 = 结束卡：只有抬头、单号、备注、条码；纸卷到头（边上有粉红警示条） */
export const LAST_LAID: Laid = layout({id: 'end', section: 'thanks', paper: 80, head: 'box', icon: 'gift', title: LAST.title, sub: LAST.line, blocks: [],
  memo: LAST.kicker, barcode: true, footer: '欢迎再次光临', roll: true, panel: {kind: 'text', lines: []}}, RECEIPTS.length);

// ───────── 时间表 ─────────
// 每张：出纸（匀速走纸 = 读名单的速度；起步 4 帧缓入，最后 16 帧缓出停住，停住时小票下沿正好在锯齿刀上）
//   → 停一会儿给最后几行 → 往上一扯、在锯齿刀上撕下飞走 → 下一张开始打。
export const V = 2.6;             // 名单的走纸速度 px/帧（156 px/s：一行字从出纸口走到画面顶约 5.8 秒；抬头那几行打得快）
export const V_CHOIR = 3.6;       // 大合唱的演唱名单长，走快一点
export const T0 = 26;             // 第 0 帧是静止的待机画面（结尾引导最后一帧接这里），26 帧起打第一张
export const SETTLE = 16, HOLD = 50, TEAR = 30, NEXT = 12, SEC_GAP = 26;

export type Tm = {start: number; L: number; v: number; pos: number[]; stop: number; tear: number; gone: number; section: Section; secStart: boolean};
/** 走纸：逐帧算（像步进电机）——抬头那几行打得快（2.4 倍），到名单降到读名单的速度；起步约 4 帧加速，
 *  最后约 16 帧减速，停住时正好走完 L（小票下沿停在锯齿刀上）。速度变化都是连续的，没有跳变 */
const simFeed = (L: number, v: number, head: number) => {
  const pos = [0];
  let x = 0, vel = 0;
  const acc = v / 4, dec = v / SETTLE;
  for (let k = 0; k < 20000 && x < L; k++) {
    let target = x < head - 40 ? v * 2.4 : v;
    target = Math.min(target, Math.sqrt(2 * dec * Math.max(0, L - x)));
    vel += Math.max(-acc, Math.min(acc, target - vel));
    x = Math.min(L, x + Math.max(vel, .35));
    pos.push(x);
  }
  return pos;
};
const tmOf = (start: number, L: number, v: number, hold: number, head: number) => {
  const pos = simFeed(L, v, head);
  const stop = start + pos.length - 1;
  const tear = stop + hold;
  return {start, L, v, pos, stop, tear, gone: tear + TEAR};
};
/** 走纸位置：第 f 帧这张小票已经出来多长（px），停住时正好 = L */
export const fed = (tm: Tm, f: number) => {
  const k = Math.round(f - tm.start);
  return k <= 0 ? 0 : tm.pos[Math.min(k, tm.pos.length - 1)];
};

/** 10-26 晚（用户想要针式打印机那种顿挫感）：一行一行地走——每行在前 STEP_MOVE 的时间里快走完（三次缓出），剩下的时间停住。
 *  只改「一行之内怎么走」，每行的起止时刻不变，所以出纸、撕纸、片尾长度、和音乐的对位都不变。STEP_FEED = false 就是原来的匀速 */
export const STEP_FEED = true, STEP_MOVE = .45;   // 10-26 晚用户看完对比小样：「顿挫的好多了」
const stepPos = (pos: number[], ys: number[]) => {
  let i = 0;
  return pos.map((x) => {
    while (i + 1 < ys.length && ys[i + 1] <= x) i++;
    if (i + 1 >= ys.length) return x;
    const a = ys[i], b = ys[i + 1], t = Math.min(1, (x - a) / (b - a) / STEP_MOVE);
    return a + (b - a) * (1 - (1 - t) ** 3);
  });
};

export const TIMES: Tm[] = (() => {
  let t = T0;
  let prev: Section | null = null;
  return LAID.map((l) => {
    const v = l.r.id === 'chorus' ? V_CHOIR : V;
    const secStart = l.r.section !== prev;
    if (secStart && prev) t += SEC_GAP;                            // 换段落：打印机转个角度、色带换字，多等一下
    prev = l.r.section;
    const tm0 = tmOf(t, l.L, v, HOLD + (l.r.hold ?? 0), l.blockY[0] ?? l.L);
    const tm = {...tm0, pos: STEP_FEED ? stepPos(tm0.pos, [...l.rows.map((r) => r.y), l.L]) : tm0.pos, section: l.r.section, secStart};
    t = tm.tear + NEXT;
    return tm;
  });
})();

/** 最后那张（结束卡）：打完停住，不撕；片尾到它停住后 20 帧为止，结束卡从这里接着往后（同一条时间线） */
export const LAST_TM: Tm = {...tmOf(TIMES[TIMES.length - 1].tear + NEXT + SEC_GAP, LAST_LAID.L, 3.4, 20, LAST_LAID.L * .5), section: 'thanks', secStart: false};
export const CREDITS_FRAMES = LAST_TM.tear;
/** 片尾 + 结束卡正好放完一整首《生辰的圆舞曲》（191.9 s = 11514 帧）；名单变长了结束卡至少留 12 秒 */
export const BGM_FRAMES = 11514;
export const END_FRAMES = Math.max(720, BGM_FRAMES - CREDITS_FRAMES);
export const TOTAL_FRAMES = CREDITS_FRAMES + END_FRAMES;

/** 第 f 帧属于哪一段（色带的字、打印机角度）：段落从这一段第一张开始打前 26 帧切过去 */
export const sectionAt = (f: number): {sec: Section; since: number; idx: number} => {
  let cur = {sec: TIMES[0].section, since: -999, idx: 0};
  let idx = 0;
  for (const tm of TIMES) if (tm.secStart) { if (f >= tm.start - 26) cur = {sec: tm.section, since: tm === TIMES[0] ? -999 : tm.start - 26, idx}; idx++; }
  return cur;
};
export const TILTS = Object.fromEntries(Object.entries(SECTIONS).map(([k, v]) => [k, v.tilt])) as Record<Section, number>;
