// 04 启程 GTA 式切换（A1-Switch）的节拍表和镜头曲线。纯函数、不 import 任何东西：Switch.tsx 用它，curves.mjs 也直接读它画速度曲线检查图。
// 方案见 04_视觉/视觉语言/v3/延伸/旅行包装/19_启程_GTA切换方案.md。
//
// 镜头只有三个量：
//   z   缩放（对数）。屏幕倍率 = e^-z。z = 0 时提瓦特和地球都是星海里直径 WORLD_D 的小世界；每一级地图「落定」时的 z 见 Z。
//       按对数走，每一跳才是匀速感（方案第 5 条）。
//   pan 平移进度 0–1：镜头中心从须弥城（提瓦特上）移到地球中心。
//   spin 地球转到东亚的进度 0–1。
// 定位针始终在画面正中，镜头中心永远是「纳西妲在哪」。
//
// 换音乐：改 MUSIC（速度、第一拍在第几秒）；镜头落点都按「第几拍」写在 CUE 里，帧号自动跟着变。
export const FPS = 60;
/** 遐风碧絮（总装里开场那段 BGM），从 0.0 秒起放：拍点检测 142 BPM、很稳，第一拍在 0.085 秒；4 拍一小节，0、4、8… 拍是重拍 */
export const MUSIC = {bpm: 142, t0: 0.085};
export const beatF = (b: number, m = MUSIC) => (m.t0 + b * 60 / m.bpm) * FPS;

/** 落点（第几拍）。每一跳在这一拍「咚」地落定；两跳之间停的那一会儿就是两拍减去跳的时长 */
export const CUE = {
  rise: 1,            // 起手：镜头从净善宫的屋顶升上去，针落定
  out: [4, 6, 8],     // 拉远三跳：须弥城、须弥、提瓦特
  leave: 10,          // 提瓦特缩成小世界，接着往右平移
  panEnd: 18,         // 平移到地球
  earth: 20,          // 地球转到东亚、推到一整颗
  in: [22, 24, 26],   // 推近三跳：中国、北京、什刹海
  dive: 28,           // 针扎进站点，圆窗张开
  end: 32,            // 圆窗盖满 = 北京站名卡第 0 帧（第 8 小节的重拍）
};
export const SWITCH_FRAMES = Math.floor(beatF(CUE.end));

// ───────── 每一级地图落定时的 z ─────────
// 比例链照 svg 的地图套件（svg/SwitchMaps.tsx 的 SWITCH_CHAIN：相邻两级的倍率 = 两级标称宽度之比，嵌套已对齐）。
//   提瓦特一侧（官方互动地图像素）：须弥城 900 → 须弥 3600 → 提瓦特 24000；起手的「净善宫」是须弥城那张图再放大 2.5 倍
//   地球一侧（公里）：地球 32190 → 东亚 6000 → 华北 1000 → 北京环路 40 → 北京城区 12
// 推近只跳三下：地球 → 东亚（中国）→ 北京环路（北京，中间穿过华北和一层云，倍率 150）→ 北京城区（什刹海站）
export const WORLD_D = 120;
/** 提瓦特缩成小世界时那颗圆在提瓦特图局部坐标里的直径（svg TeyvatOrb：r = 1920 / 2.1 时大陆和地图一样大）；地球落定时的直径（GlobeMap r = 380） */
export const TEYVAT_D = 2 * 1920 / 2.1, EARTH_D = 760;
const W_TY = {city: 900, region: 3600, teyvat: 24000}, W_KM = {globe: 32190.315789473683, eastasia: 6000, huabei: 1000, rings: 40, beijing: 12};
/** 相邻两级的倍率：净善宫 → 须弥城 → 须弥 → 提瓦特；地球 → 东亚 → 华北 → 北京环路 → 北京城区 */
export const R_OUT = [2.5, W_TY.region / W_TY.city, W_TY.teyvat / W_TY.region];
export const R_IN = [W_KM.globe / W_KM.eastasia, W_KM.eastasia / W_KM.huabei, W_KM.huabei / W_KM.rings, W_KM.rings / W_KM.beijing];
const ln = Math.log;
/** 北京城区那一级比标称（12 公里宽）再近多少落定：什刹海、鼓楼、中轴线要看得清 */
export const BJ_IN = 1.6;
const zO3 = -ln(TEYVAT_D / WORLD_D), zE0 = -ln(EARTH_D / WORLD_D);
/** 落点的 z：O0 起手（净善宫）、O1 须弥城、O2 须弥、O3 提瓦特；E0 地球、E1 东亚、E2 北京环路、E3 北京城区 */
export const Z = {
  start: 0, O0: 0, O1: 0, O2: 0, O3: zO3,
  space: 0, deep: .55,
  E0: zE0, E1: zE0 - ln(R_IN[0]), E2: zE0 - ln(R_IN[0]) - ln(R_IN[1]) - ln(R_IN[2]), E3: zE0 - ln(R_IN[0]) - ln(R_IN[1]) - ln(R_IN[2]) - ln(R_IN[3]) - ln(BJ_IN),
};
Z.O2 = zO3 - ln(R_OUT[2]); Z.O1 = Z.O2 - ln(R_OUT[1]); Z.O0 = Z.O1 - ln(R_OUT[0]); Z.start = Z.O0 - .7;          // 第 0 帧：净善宫屋顶再近 2 倍（再近就只剩一个白环，读不出是哪）

/** 地图一级一级的登记（id 就是 svg 的 SwitchLevel id）：落定时这一级铺满画面的 z */
export type LevelId = 'city' | 'region' | 'teyvat' | 'globe' | 'eastasia' | 'huabei' | 'rings' | 'beijing';
export const LEVELS: {id: LevelId; z: number}[] = [
  {id: 'city', z: Z.O1}, {id: 'region', z: Z.O2}, {id: 'teyvat', z: Z.O3},
  {id: 'globe', z: Z.E0}, {id: 'eastasia', z: Z.E1}, {id: 'huabei', z: Z.E1 - ln(R_IN[1])}, {id: 'rings', z: Z.E2}, {id: 'beijing', z: Z.E3 + ln(BJ_IN)},
];
/** 华北 → 北京环路那一跳穿过的一层云：云层 3.7 倍于环路图时正好盖满（环路图在云底下换进来），再往下云散开出画 */
export const Z_CLOUD = Z.E2 + 1.31;
/** 云里顿一下的那个 z（云层 1.15 倍于盖满画面，正中刚开一个小洞）；从这里穿出去用多少帧 */
export const Z_IN_CLOUD = Z_CLOUD - ln(1.15), CLOUD_HOLD = 18;
/** 每个落点弹的地名（null = 不弹：北京城区那一下紧接着就是北京站名卡，字别重复） */
export const LABEL_AT: [keyof typeof Z, string | null][] = [['O0', '净善宫'], ['O1', '须弥城'], ['O2', '须弥'], ['O3', '提瓦特'], ['E0', '地球'], ['E1', '中国'], ['E2', '北京'], ['E3', null]];
/** 某一级在镜头 z 时的屏幕倍率（落定时 = 1） */
export const sigma = (lz: number, z: number) => Math.exp(lz - z);

// ───────── 一跳的形状 ─────────
// 起步：q = aτ³ + bτ⁴，起点速度、加速度都是 0（前 4 帧几乎不动 = 缓入）；在落点那一帧正好到位，但还带着速度 v1，
// 冲过去一点再弹回来：1 + A·e^(-β s)·sin(ω s)，A·ω = v1，速度连续（一阶连续，不会顿一下）。
// v1 = .7、ω = 5、β = 4（时间单位是这一跳的帧数 D）：落点时速度剩最快时的 4 成，再用约 5 帧刹到最远（冲过 5.3%，≤ 8%），
// 之后 15 帧左右回到位。缓出一共约 12 帧（统一做法：落定 8 帧以上缓出），落点那一拍听起来是「咚」，看起来是「顿一下、回一点」。
const jumpQ = (tau: number, v1 = .7, w = 5, beta = 4) => {
  if (tau <= 0) return 0;
  if (tau <= 1) { const b = v1 - 3, a = 4 - v1; return a * tau ** 3 + b * tau ** 4; }
  const s = tau - 1;
  return 1 + (v1 / w) * Math.exp(-beta * s) * Math.sin(w * s);
};
const jumpV = (tau: number, D: number, v1 = .7, w = 5, beta = 4) => {
  if (tau <= 0) return 0;
  if (tau <= 1) { const b = v1 - 3, a = 4 - v1; return (3 * a * tau ** 2 + 4 * b * tau ** 3) / D; }
  const s = tau - 1, A = v1 / w;
  return A * Math.exp(-beta * s) * (w * Math.cos(w * s) - beta * Math.sin(w * s)) / D;
};
/** 平滑起停（五次，起止速度加速度都是 0） */
const smoother = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * t * (t * (t * 6 - 15) + 10); };
const smootherV = (x: number) => (x <= 0 || x >= 1 ? 0 : 30 * x * x * (1 - x) * (1 - x));

/** 镜头的每一段动作：z 叠加（每段只管自己的 dz，几段可以重叠） */
type Move = {kind: 'jump'; land: number; dur: number; dz: number; v1?: number} | {kind: 'smooth'; at: number; dur: number; dz: number} | {kind: 'bump'; at: number; dur: number; dz: number};
const B = beatF;
/** 每跳用多少帧（不算落定以后的回弹）。拉远、推近都是一拍多一点；东亚 → 北京环路倍率 150（穿云），多给几帧 */
export const JUMP_D = {rise: 24, out: [26, 28, 26], earth: 80, in: [26, 48, 26]};
export const MOVES: Move[] = [
  {kind: 'jump', land: B(CUE.rise), dur: JUMP_D.rise, dz: Z.O0 - Z.start, v1: .6},
  {kind: 'jump', land: B(CUE.out[0]), dur: JUMP_D.out[0], dz: Z.O1 - Z.O0},
  {kind: 'jump', land: B(CUE.out[1]), dur: JUMP_D.out[1], dz: Z.O2 - Z.O1},
  {kind: 'jump', land: B(CUE.out[2]), dur: JUMP_D.out[2], dz: Z.O3 - Z.O2},
  // 离开提瓦特：两拍半慢慢加速拉远成小世界，和平移的起步叠在一起
  {kind: 'smooth', at: B(CUE.leave), dur: B(CUE.leave + 2.6) - B(CUE.leave), dz: Z.space - Z.O3},
  // 平移途中再往外退一点（看得见两颗小世界都在星海里），到地球前回来
  {kind: 'bump', at: B(CUE.leave + 2.6), dur: B(CUE.panEnd) - B(CUE.leave + 2.6), dz: Z.deep},
  // 推到一整颗地球（和转到东亚同时）：平移还没停稳就开始推（地球一边滑进来一边变大，不在针底下干等），落定也带一点回弹
  {kind: 'jump', land: B(CUE.earth), dur: JUMP_D.earth, dz: Z.E0 - Z.space, v1: .5},
  {kind: 'jump', land: B(CUE.in[0]), dur: JUMP_D.in[0], dz: Z.E1 - Z.E0},
  // 东亚 → 北京环路（×150，中间穿过华北和一层云）分两段：先减速扎进云层、在云里顿一下（正中露个小洞看见下面的地），再穿过去落到环路。
  // 第六轮（协调：穿云只有约 0.15 秒）：一口气跳过去时云只盖满 6 帧，回弹在画面上有 30%；分两段后云盖 20 帧上下，落定回弹约 5%
  {kind: 'jump', land: B(CUE.in[1]) - CLOUD_HOLD, dur: JUMP_D.in[1] - CLOUD_HOLD + 6, dz: Z_IN_CLOUD - Z.E1, v1: .35},
  {kind: 'jump', land: B(CUE.in[1]), dur: CLOUD_HOLD, dz: Z.E2 - Z_IN_CLOUD, v1: .5},
  {kind: 'jump', land: B(CUE.in[2]), dur: JUMP_D.in[2], dz: Z.E3 - Z.E2},
  // 什刹海停稳以后极慢地往下靠；针扎下去以后跟着圆窗往里推
  {kind: 'smooth', at: B(CUE.in[2]) + 14, dur: B(CUE.dive) - B(CUE.in[2]) - 14, dz: -.12},
  {kind: 'smooth', at: B(CUE.dive), dur: B(CUE.end) - B(CUE.dive), dz: -.5},
];

const moveZ = (m: Move, t: number) => {
  if (m.kind === 'jump') return m.dz * jumpQ((t - (m.land - m.dur)) / m.dur, m.v1);
  if (m.kind === 'smooth') return m.dz * smoother((t - m.at) / m.dur);
  const x = (t - m.at) / m.dur;
  return x <= 0 || x >= 1 ? 0 : m.dz * Math.sin(Math.PI * x) ** 2;
};
const moveV = (m: Move, t: number) => {
  if (m.kind === 'jump') return m.dz * jumpV((t - (m.land - m.dur)) / m.dur, m.dur, m.v1);
  if (m.kind === 'smooth') return m.dz * smootherV((t - m.at) / m.dur) / m.dur;
  const x = (t - m.at) / m.dur;
  return x <= 0 || x >= 1 ? 0 : m.dz * Math.PI * Math.sin(2 * Math.PI * x) / m.dur;
};
export const zAt = (t: number) => MOVES.reduce((z, m) => z + moveZ(m, t), Z.start);
/** z 每帧变多少（算动态模糊、去饱和用） */
export const zVel = (t: number) => MOVES.reduce((v, m) => v + moveV(m, t), 0);

// ───────── 平移、地球转 ─────────
/** 镜头中心（星海里的坐标，z = 0 时 1 单位 = 1 px）：须弥城在原点；地球中心在右边 PAN_D 处。
 *  提瓦特的圆心在 svg 地图的 SWITCH_ANCHORS.teyvat.center（提瓦特图局部 −171.9, −192.6，就是须弥城的左上） */
export const PAN_D = 3600;
const PAN0 = B(CUE.leave + 1.4), PAN1 = B(CUE.panEnd + .3);
export const panAt = (t: number) => smoother((t - PAN0) / (PAN1 - PAN0));
export const panVel = (t: number) => smootherV((t - PAN0) / (PAN1 - PAN0)) / (PAN1 - PAN0);
const SPIN0 = B(CUE.panEnd - 1.2), SPIN1 = B(CUE.earth);
export const spinAt = (t: number) => smoother((t - SPIN0) / (SPIN1 - SPIN0));
/** 地球转（svg GlobeMap 的 rot / tilt，0 = 什刹海正对镜头）：从太平洋那一面转过来（地球本来就是这么自转的），南北也摆正 */
export const EARTH_FROM = {rot: -90, tilt: 24};
/** 镜头在哪个世界：平移过半以前是提瓦特，以后是地球 */
export const worldAt = (t: number) => (panAt(t) < .5 ? 'T' : 'E');

/** 屏幕上的运动快慢（0–1），1 ≈ 跳到最快那一刻：拿来定动态模糊的采样数和去饱和 */
export const speedAt = (t: number) => {
  const zs = Math.abs(zVel(t)) / .11;
  const ps = panVel(t) * PAN_D * Math.exp(-zAt(t)) / 30;
  return Math.min(1, Math.max(zs, ps));
};

/** 每个落点的帧号（给音效表、curves.mjs 用）：[名字, 帧] */
export const LANDINGS: [string, number][] = [
  ['起手 · 净善宫', B(CUE.rise)], ['须弥城', B(CUE.out[0])], ['须弥', B(CUE.out[1])], ['提瓦特', B(CUE.out[2])],
  ['离开提瓦特', B(CUE.leave)], ['到地球', B(CUE.panEnd)], ['地球 · 东亚', B(CUE.earth)],
  ['中国', B(CUE.in[0])], ['北京', B(CUE.in[1])], ['什刹海', B(CUE.in[2])], ['针扎下去', B(CUE.dive)], ['接北京站名卡', B(CUE.end)],
];
/** 每一跳的「呼——咚」：呼从起跳开始，咚在落点 */
export const WHOOSH: {from: number; land: number; big?: boolean}[] = [
  {from: B(CUE.rise) - JUMP_D.rise, land: B(CUE.rise)},
  ...CUE.out.map((b, i) => ({from: B(b) - JUMP_D.out[i], land: B(b)})),
  {from: B(CUE.leave), land: B(CUE.panEnd), big: true},
  {from: B(CUE.earth) - JUMP_D.earth, land: B(CUE.earth)},
  ...CUE.in.map((b, i) => ({from: B(b) - JUMP_D.in[i], land: B(b)})),
  {from: B(CUE.dive) - 8, land: B(CUE.dive)},
  {from: B(CUE.dive) + 6, land: B(CUE.end), big: true},
];
