// 04 启程第八版的节拍表（单独一个纯 .ts，声音小样脚本 switch_preview.py 用 node 直接读它）。
// 遐风碧絮从 0 秒起放：142 BPM，第一拍在 0.085 秒；切都落在拍子上。
export const FPS8 = 60;
export const B8 = (n: number) => Math.round((0.085 + (n * 60) / 142) * FPS8);
// 第十一轮（用户 02：「须弥传送锚点停留增加1秒、提瓦特星球停留增加1秒，故宫上空增加1秒（再出现光束）」）：三处各加 2.5 拍（约 1.06 秒），其余间隔不变
export const CUT8 = {
  open: 0,            // 黑 → 须弥夜里的锚点（复用 A1-Depart 第 30 帧起：解锁后半 → 激活 → 蓄力 → 光柱冲天 → 整屏转白）
  c1: B8(5.5),        // 白 → 须弥城（地图插画）
  c2: B8(7),          // 须弥
  c3: B8(8.5),        // 提瓦特星球：停一会儿（GTA 在这里等加载），星空三层浮动
  warp: B8(15),       // 跃迁约 1 秒
  earth: B8(17),      // 地球（染上纳西妲的绿）
  c4: B8(19),         // 穿云 → 华北
  c5: B8(21),         // 北京（什刹海在正中）
  beam: B8(25.5),     // 锚点的光柱落下来
  white: B8(27),      // 白光盖满 = 03 第 0 帧
};
export const SWITCH8_FRAMES = CUT8.white + 4;
/** 声音占位：每一下「呼——咚」（呼从前几帧起，咚在切点） */
export const WHOOSH: {from: number; land: number; big?: boolean}[] = [
  {from: CUT8.c1 - 14, land: CUT8.c1}, {from: CUT8.c2 - 12, land: CUT8.c2}, {from: CUT8.c3 - 12, land: CUT8.c3},
  {from: CUT8.warp, land: CUT8.earth - 10, big: true}, {from: CUT8.c4 - 12, land: CUT8.c4}, {from: CUT8.c5 - 12, land: CUT8.c5},
  {from: CUT8.beam - 10, land: CUT8.white, big: true},
];
export const SWITCH_FRAMES = SWITCH8_FRAMES;
