// 会场现场屏幕轮播广告：16:9 1920×1080，60 fps，40 秒一轮无缝循环。
// 用户 2026-10-23："现在可以制作会场现场屏幕的轮播广告啦，风格方面你可以学习大屏会话那边的。可以分成好几个屏幕轮播，每个停留一些时间供大家阅读或扫码。动效和排版都要做好"
// 四屏（和关注引导海报同样四块内容）：① 线上生日会＋关注妲站 ② 线上互动会场（全片唯一的码）③ 生日会周边（周边合作店铺实物照片）④ 联动同人文活动（联动活动）
// 学大屏那边的（线下_长沙大屏/设计规范.md 第五节、记忆里的动效原则）：一屏一个主体、字直接压在色面上做大；入场按层级成组、约 2 秒内就位，之后靠待机小动作撑活；
//   冲击动作带涟漪（周围元素按距离依次起伏一次，不画线）；转场用我们自己的东西（叶尖擦屏、信封滑入、邮戳圆洞），不用淡入淡出；底部跑马灯是 HUD，一直在走。
// 底部 HUD 另加一排页签 + 进度：路过的人看得出一共几页、现在第几页、二维码那页什么时候来。
import React, {useLayoutEffect, useRef, useState} from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, Easing, delayRender, continueRender, getInputProps} from 'remotion';
import parts from '../public/parts.json';
import {CreditsScreen, creditsIris} from './Credits';
import {KVScreen, DPScreen, TTScreen} from './Standby';
import {WelcomeScreen, DotsWipe, ZoomDots, ZOOM_SPLIT, zoomInStyle, zoomPull} from './Welcome';
import {HuashenScreen, PVScreen, HS_V, HS_ILLU, Lock, Home, ENTRY, hsFullK, hsOrig, setHsCuts, hsAddr, LiveDot} from './Huashen';
import {RecapWall, RecapVideo} from './Recap';
import {DawenRoute, DawenBook, DawenNames, DawenToc, DawenPick0, DawenPick1, DawenPick2, FilmOut, LiveToast} from './Afterlive';

export const FPS = 60;
export let DUR = 40;          // 只有四屏广告（已交付的那版）40 秒；场次合并版 120 秒（configure 里改）
const W = 1920, H = 1080, RAIL = 76, CH = H - RAIL;

export const G = '#84b403', G1 = '#6a9f06', G0 = '#4f8205', LIGHT = '#cfe78c', L2 = '#e2ecc6', CREAM = '#f7fce8', PAPER = '#fffef6', BG = '#f6fbe5',
  DARK = '#4a6301', MID = '#539108', MUTED = '#8fae4a', LINE = '#cfe2a0';
export const FY: React.CSSProperties = {fontFamily: "'Alimama FangYuanTi VF'", fontVariationSettings: "'wght' 700, 'BEVL' 100"};
export const img = (n: string) => staticFile('img/' + n);

// ---- 时间轴 --------------------------------------------------------------------------------------------------
// 用户 10-23："底部条需要按照广告轮播来做哦，这个是做在一起的啦"——会场待机轮播的致谢页（Credits.tsx）是这条轮播的第五屏，每个场次一版（合成 carousel-<场次>）
// 段：c = 用哪块画面（0–3 四屏广告、4 致谢页、5 动态主视觉、6 动态大屏、7 抬头沉浸、8 欢迎页）；label = 底部页签（满屏的待机画面没有页签，底部条收起）
type Seg = {t0: number; t1: number; label: string | null; c: number};
type Tr = {a: number; d: number; kind: string};          // 转场 i：从第 i 段到第 i+1 段（最后一段接回第一段）
const SEGS4: Seg[] = [
  {t0: 0, t1: 10, label: '线上生日会', c: 0},
  {t0: 10, t1: 21, label: '互动会场', c: 1},          // 二维码那屏停最久
  {t0: 21, t1: 30.5, label: '生日会周边', c: 2},
  {t0: 30.5, t1: 40, label: '联动同人文活动', c: 3},
];
const TRANS4: Tr[] = [{a: 9.55, d: 0.9, kind: 'wipeA'}, {a: 20.55, d: 0.9, kind: 'wipeB'}, {a: 30.0, d: 0.95, kind: 'rise'}, {a: 39.45, d: 0.85, kind: 'irisPM'}];
// 场次合并版（用户 10-23："这个是做在一起的啦"；"可以再接入更多待机画面啦，比如动态的主视觉图、动态的大屏图"）：
//   用户 10-23："两个待机画面都放在前面。然后在最最前面加入欢迎来到线下庆典一类的欢迎页"；页签顺序（同日）："制作人员名单、线上生日会、互动会场、生日会周边、联动同人文活动"
//   欢迎页 8 → 动态主视觉 16 → 动态大屏 24 → ①主办与制作 14 → ②线上生日会 10 → ③互动会场 11 → ④生日会周边 9.5 → ⑤联动同人文活动 9.5 → 抬头沉浸 18 ＝ 120 秒
const SEGSC: Seg[] = [
  {t0: 0, t1: 8, label: null, c: 8},
  {t0: 8, t1: 24, label: null, c: 5},
  {t0: 24, t1: 48, label: null, c: 6},
  {t0: 48, t1: 62, label: '主办与制作', c: 4},
  {t0: 62, t1: 72, label: '线上生日会', c: 0},
  {t0: 72, t1: 83, label: '互动会场', c: 1},
  {t0: 83, t1: 92.5, label: '生日会周边', c: 2},
  {t0: 92.5, t1: 102, label: '联动同人文活动', c: 3},
  {t0: 102, t1: 120, label: null, c: 7},
];
// 欢迎 →(网点)→ 主视觉 →(叶尖)→ 大屏 →(叶尖从上往下)→ 主办与制作 →(邮戳圆洞 → 线上生日会的圆窗，同物接)→ 线上生日会 → … → 妲文 →(邮戳圆洞)→ 抬头 →(叶尖)→ 欢迎（循环接缝）
const TRANSC: Tr[] = [{a: 6.9, d: 2.8, kind: 'zoomdots'}, {a: 23.55, d: 0.9, kind: 'wipeE'}, {a: 47.55, d: 0.9, kind: 'wipeC'}, {a: 61.35, d: 0.9, kind: 'irisCR'},
  {a: 71.55, d: 0.9, kind: 'wipeA'}, {a: 82.55, d: 0.9, kind: 'wipeB'}, {a: 92.0, d: 0.95, kind: 'rise'}, {a: 101.45, d: 0.85, kind: 'irisPM'}, {a: 119.1, d: 0.9, kind: 'wipeF'}];
// 直播结束后的《花神诞祭》轮播（合成 huashen；用户 10-26："直接复用轮播的就可以了"；看完第一版静帧："可以都用上呀……素材都可以用，网页版的预告视频也可以作为轮播的一部分"）
//   动态主视觉 16 → 会场宣传片 124.7（B 站版 125.6 秒放完）→ 互动会场 11（不放码）→ 花神诞祭全程 211.3（局部 0 = 原片 0.8 秒，淡入已完；窗口 ↔ 全屏见 Huashen.tsx PUSH）→ 抬头沉浸 18 ＝ 381 秒
//   视频段的长度 = 片长 − skip − LEAD − 0.45：出去的转场擦完时视频正好放到最后一帧
//   用户 10-26 又加："这个互动会场轮播和线下活动回顾一起"——主视觉之后先放线下回顾：照片墙 12（满屏，底条收起）→ 回顾视频 57.8（58.7 秒放完）→ 再接会场宣传片……，一轮 450.8 秒（7:31）
const SEGSH: Seg[] = [
  {t0: 0, t1: 16, label: null, c: 5},
  {t0: 16, t1: 28, label: null, c: 11},
  {t0: 28, t1: 85.8, label: '线下回顾', c: 12},
  {t0: 85.8, t1: 210.5, label: '会场宣传片', c: 10},
  {t0: 210.5, t1: 221.5, label: '互动会场', c: 1},
  {t0: 221.5, t1: 432.8, label: '花神诞祭', c: 9},
  {t0: 432.8, t1: 450.8, label: null, c: 7},
];
// 照片墙 → 回顾视频用「信封滑入」那个（整张照片从下面斜着滑上来盖住照片墙，遮挡接），其余叶尖擦屏各换一个方向
const TRANSH: Tr[] = [{a: 15.55, d: 0.9, kind: 'wipeE'}, {a: 27.5, d: 0.95, kind: 'rise'}, {a: 85.35, d: 0.9, kind: 'wipeD'}, {a: 210.05, d: 0.9, kind: 'wipeA'}, {a: 221.05, d: 0.9, kind: 'wipeB'}, {a: 432.35, d: 0.9, kind: 'wipeC'}, {a: 449.9, d: 0.9, kind: 'wipeF'}];
// 最后一个转场（抬头 → 主视觉）正好在 450.8 擦完：文件第 0 帧是干净的主视觉第一帧，不是擦到一半（直播间第一次放就从干净的画面开始，循环时照样无缝）
// 直播后轮播五块版（合成 afterlive，10-26 傍晚；用户："按照之前线下轮播视频的模式……需要做的精良一些"）：花神诞祭那版（huashen）原样留着
//   ① 网页会场：宣传片 → 互动会场入口 → 花神诞祭全程（三屏一个页签）② 线下回顾：照片墙 → 回顾视频 ③ 联动同人文活动：历届封面 → 第一届文集 → 历届作者 → 本届摘录 → 联动那屏
//   ④ 生日会周边（不出现淘宝搜索框）⑤ 正片已发布；前后是动态主视觉和抬头沉浸。一轮 598.8 秒（9:59）
//   c：13 历届、14 第一届文集、15 历届作者、16 本届目录、17 正片已发布、18–20 三篇选读（Afterlive.tsx）
// 10-26 晚妲文素材到了，妲文一块加到 201 秒（历届 27 → 实体文集 11 → 历届作者 15 → 本届目录 16 → 三篇选读各 40 → 联动那屏 12）。
// 10-26 夜用户："互动会场的部分其实很枯燥的，不要直接用之前的介绍视频。但后面节目中可以提醒大家互动会场活动正在进行中。
//   不要出现前往xxxx查看入口的引导。直接提醒互动会场正在进行中之类的就好。现在再优化一下整体时间线设计"
//   又说"这个可以用下面的滚动播报，或者类似春晚那种角落的弹出提醒，做好动效"
//   → 宣传片和入口说明那屏拿掉；互动会场靠跑马灯和右上角弹窗提醒（LiveToast，一轮弹三次，弹窗里小窗放花车巡游）。
//   随后又说"互动会场的动画还是需要的哦"→ 花神诞祭全程（剪短的三段 136.3 秒，窗口和全屏来回推拉）放回来，地址栏和全屏胶囊改写「正在进行」。
//   顺序：正片已发布 → 线下回顾 → 联动同人文活动 → 互动会场（花神诞祭）→ 生日会周边；看视频的块和看字的块隔开。一轮 512 秒（8:32）
const SEGSA: Seg[] = [
  {t0: 0, t1: 16, label: null, c: 5},
  {t0: 16, t1: 76, label: '正片发布', c: 17},
  {t0: 76, t1: 88, label: null, c: 11},
  {t0: 88, t1: 145.8, label: '线下回顾', c: 12},
  {t0: 145.8, t1: 172.8, label: '联动同人文活动', c: 13},
  {t0: 172.8, t1: 183.8, label: '联动同人文活动', c: 14},
  {t0: 183.8, t1: 198.8, label: '联动同人文活动', c: 15},
  {t0: 198.8, t1: 214.8, label: '联动同人文活动', c: 16},
  {t0: 214.8, t1: 254.8, label: '联动同人文活动', c: 18},
  {t0: 254.8, t1: 294.8, label: '联动同人文活动', c: 19},
  {t0: 294.8, t1: 334.8, label: '联动同人文活动', c: 20},
  {t0: 334.8, t1: 346.8, label: '联动同人文活动', c: 3},
  {t0: 346.8, t1: 483.1, label: '互动会场', c: 9},          // 剪短后 137.2 秒（原片 0.8–72、129–152、170–213），减 LEAD 和转场各 0.45
  {t0: 483.1, t1: 493.1, label: '生日会周边', c: 2},
  {t0: 493.1, t1: 512, label: null, c: 7},          // 抬头 18.9 秒：一轮凑成 512 秒（4 秒的整数倍），见下
];
// 一轮必须是 4 秒的整数倍：动态主视觉的人物序列帧（240 帧一圈）和身体摇摆（4 秒一圈）按全局时间 T 走，循环接缝两边是同一屏主视觉；
//   511.1 秒那版首尾帧人物姿势对不上（10-27 查首尾帧发现），抬头加 0.9 秒凑成 512 秒（30720 帧 = 128 圈）
// 互动会场进行中的角落弹窗：挑右上角空着（或者是可以压一压的视频）的时候弹——回顾视频中段、历届第一站、联动那屏
export const TOASTA = [104, 151.5, 337.6];
// 联动那屏 → 花神诞祭从邮戳开圆洞，照片墙 → 回顾视频、选读第三篇 → 联动那屏用信封滑入，其余叶尖擦屏各换方向
const TRANSA: Tr[] = [{a: 15.55, d: 0.9, kind: 'wipeE'}, {a: 75.55, d: 0.9, kind: 'wipeC'}, {a: 87.5, d: 0.95, kind: 'rise'}, {a: 145.35, d: 0.9, kind: 'wipeD'},
  {a: 172.35, d: 0.9, kind: 'wipeB'}, {a: 183.35, d: 0.9, kind: 'wipeA'}, {a: 198.35, d: 0.9, kind: 'wipeC'}, {a: 214.35, d: 0.9, kind: 'wipeE'},
  {a: 254.35, d: 0.9, kind: 'wipeF'}, {a: 294.35, d: 0.9, kind: 'wipeB'}, {a: 334.3, d: 0.95, kind: 'rise'}, {a: 346.4, d: 0.85, kind: 'irisPM'},
  {a: 482.65, d: 0.9, kind: 'wipeA'}, {a: 492.65, d: 0.9, kind: 'wipeD'}, {a: 511.1, d: 0.9, kind: 'wipeF'}];
let SEGS = SEGS4, TRANS = TRANS4, CITY = '', HS = false, AL = false;
export const durFor = (city?: string) => (city === 'afterlive' ? 512 : city === 'huashen' ? 450.8 : city ? 120 : 40);
function configure(city?: string) {
  CITY = city || '';
  AL = city === 'afterlive';
  HS = city === 'huashen' || AL;          // 不放码、入口写账号主页、视频段比半轮长这些，五块版和花神诞祭那版一样
  setHsCuts(AL);          // 五块版的全程剪短
  DUR = durFor(city);
  SEGS = AL ? SEGSA : HS ? SEGSH : city ? SEGSC : SEGS4;
  TRANS = AL ? TRANSA : HS ? TRANSH : city ? TRANSC : TRANS4;
}
// 本段的局部时间：原片那段比半轮还长，不能用 wrapd（会把后半段绕成负数）——花神诞祭轮播只在接缝前后各 2 秒内绕一圈
const segT = (T: number, sg: Seg) => {
  if (!HS) return wrapd(T - sg.t0);
  const x = T - sg.t0;
  return x > sg.t1 - sg.t0 + 2 ? x - DUR : x < -2 ? x + DUR : x;
};
const segAt = (T: number) => Math.max(0, SEGS.findIndex((s) => T >= s.t0 && T < s.t1));
// 页签按块：相邻几段同一个 label 只占一个页签（五块版一块里有好几屏），进度条走整块
const tabsOf = () => SEGS.filter((s, i) => s.label && SEGS.findIndex((o) => o.label === s.label) === i);
const blockOf = (si: number) => {
  const sg = SEGS[si], bl = SEGS.filter((o) => o.label === sg.label);
  return {t0: bl[0].t0, t1: bl[bl.length - 1].t1};
};
const wrapd = (x: number) => (x < -DUR / 2 ? x + DUR : x > DUR / 2 ? x - DUR : x);

// ---- 缓动和物理 -------------------------------------------------------------------------------------------------
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
export const E_IN = Easing.bezier(0.25, 0.7, 0.2, 1);          // 入场：开头带一点加速、长拖尾（大屏 v2 用户认可的那条）
export const E_WIPE = Easing.bezier(0.62, 0, 0.32, 1);
export const E_SOFT = Easing.bezier(0.45, 0, 0.55, 1);
export const ramp = (t: number, a: number, d: number, e: (x: number) => number = E_IN) => e(clamp01((t - a) / d));
// 欠阻尼弹簧（从 0 到 1）：ζ .6 回弹约 9%（规范：回弹 ≤ 10%）；2.6 秒后直接取 1，静止时一点不抖
export function spring(t: number, a: number, f = 1.8, z = 0.6) {
  const u = t - a;
  if (u <= 0) return 0;
  if (u > 2.6) return 1;
  const w = 2 * Math.PI * f, wd = w * Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * w * u) * (Math.cos(wd * u) + ((z * w) / wd) * Math.sin(wd * u));
}
// 涟漪：落点 (x0, y0) 在 t0 时刻砸下，波以 v px/s 走开；每个元素只起伏一次（往外让一点、浮起、微微放大），越远越弱
export type Rip = {t: number; x: number; y: number; v?: number; amp?: number};
export function rip(t: number, r: Rip | null, x: number, y: number) {
  if (!r) return {dx: 0, dy: 0, s: 1};
  const d = Math.hypot(x - r.x, y - r.y), v = r.v ?? 1300, u = (t - r.t - d / v) / 0.46;
  if (u <= 0 || u >= 1) return {dx: 0, dy: 0, s: 1};
  const b = Math.sin(Math.PI * u) * Math.exp(-d / 650) * (r.amp ?? 1), ux = d ? (x - r.x) / d : 0, uy = d ? (y - r.y) / d : 0;
  return {dx: ux * 12 * b, dy: uy * 12 * b - 9 * b, s: 1 + 0.045 * b};
}
export const ripT = (t: number, r: Rip | null, x: number, y: number) => {
  const q = rip(t, r, x, y);
  return `translate(${q.dx}px, ${q.dy}px) scale(${q.s})`;
};
export function mixHex(a: string, b: string, k: number) {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return `rgb(${pa.map((v, i) => Math.round(lerp(v, pb[i], k))).join(',')})`;
}
function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let x = s;
    x = Math.imul(x ^ (x >>> 15), x | 1);
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// ---- 小零件 ----------------------------------------------------------------------------------------------------
// 贴纸大字（照海报 sticker_title）：一字一个 SVG，方圆体；green = 字里上浅下深的绿 + 奶白宽描边 + 柔投影；cream = 奶白字 + 深绿边 + 错开的平涂影（压在饱和绿上）
export const Sticker: React.FC<{text: string; size: number; t: number; a: number; step?: number; variant?: 'green' | 'cream'; gap?: number; style?: React.CSSProperties}> = ({
  text, size, t, a, step = 0.055, variant = 'green', gap = -0.02, style,          // gap：字间距（字号的倍数）
}) => {
  const chars = Array.from(text);
  const id = 'sg' + size + variant;
  return (
    <div style={{display: 'flex', ...style, filter: variant === 'green' ? `drop-shadow(0 ${size * 0.06}px ${size * 0.07}px rgba(70,104,12,.26))` : undefined}}>
      {chars.map((ch, i) => {
        const ai = a + i * step, s = spring(t, ai, 1.9, 0.58), o = ramp(t, ai, 0.16);
        const tf = `translateY(${(1 - s) * size * 0.32}px) scale(${0.55 + 0.45 * s}) rotate(${(1 - s) * (i % 2 ? 7 : -7)}deg)`;
        const cw = '，。、'.includes(ch) ? size * 0.72 : ch === '·' ? size * 0.5 : size;          // 全角标点墨迹在左下，只给七成宽（字形位置不变）；间隔号「·」在字身正中，给半格并居中
        const tx = ch === '·' ? cw / 2 : size / 2;
        return (
          <svg key={i} width={cw} height={size * 1.18} viewBox={`0 0 ${cw} ${size * 1.18}`} style={{overflow: 'visible', marginRight: i < chars.length - 1 ? size * gap : 0, opacity: o, transform: tf, transformOrigin: '50% 70%'}}>
            <defs>
              <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
                <stop offset=".1" stopColor="#9acb10" />
                <stop offset=".95" stopColor="#6c9f03" />
              </linearGradient>
            </defs>
            {variant === 'green' ? (
              <text x={tx} y={size * 0.92} textAnchor="middle" style={{...FY, fontSize: size, paintOrder: 'stroke', stroke: '#fbfdf0', strokeWidth: size * 0.24, strokeLinejoin: 'round', fill: `url(#${id})`}}>{ch}</text>
            ) : (
              <>
                <text x={tx + size * 0.045} y={size * 0.92 + size * 0.07} textAnchor="middle" style={{...FY, fontSize: size, paintOrder: 'stroke', stroke: G0, strokeWidth: size * 0.1, strokeLinejoin: 'round', fill: G0}}>{ch}</text>
                <text x={tx} y={size * 0.92} textAnchor="middle" style={{...FY, fontSize: size, paintOrder: 'stroke', stroke: G0, strokeWidth: size * 0.1, strokeLinejoin: 'round', fill: PAPER}}>{ch}</text>
              </>
            )}
          </svg>
        );
      })}
    </div>
  );
};

// 逐字打出来（搜索框里的关键词），打完后光标 1 Hz 闪
const Typed: React.FC<{text: string; t: number; a: number; cps?: number; size: number; color?: string; caret?: string}> = ({text, t, a, cps = 7, size, color = DARK, caret = G}) => {
  const chars = Array.from(text), n = Math.max(0, Math.min(chars.length, Math.floor((t - a) * cps) + 1)), done = t - a > chars.length / cps;
  const on = t >= a && (!done || Math.floor((t - a) * 2) % 2 === 0);
  return (
    <span style={{display: 'inline-flex', alignItems: 'center', fontSize: size, color, whiteSpace: 'nowrap'}}>
      {t >= a ? chars.slice(0, n).join('') : ''}
      <span style={{display: 'inline-block', width: Math.max(2, size * 0.08), height: size * 1.05, marginLeft: size * 0.06, background: caret, borderRadius: 2, opacity: on ? 1 : 0}} />
    </span>
  );
};

const Mag: React.FC<{px: number; col?: string}> = ({px, col = G}) => (
  <svg width={px} height={px} viewBox="0 0 20 20" style={{flex: 'none'}}>
    <circle cx="8.5" cy="8.5" r="6" fill="none" stroke={col} strokeWidth="2.6" />
    <path d="M13 13 L18 18" stroke={col} strokeWidth="2.8" strokeLinecap="round" />
  </svg>
);
export const Leaf: React.FC<{px: number; style?: React.CSSProperties}> = ({px, style}) => <Img src={img('leaf.svg')} style={{width: px, height: px, ...style}} />;
export const Spark: React.FC<{x: number; y: number; r: number; col?: string; rot?: number; o?: number}> = ({x, y, r, col = CREAM, rot = 0, o = 1}) => (
  <path transform={`translate(${x} ${y}) rotate(${rot}) scale(${r})`} opacity={o} fill={col} d="M0,-1 C.12,-.28 .28,-.12 1,0 C.28,.12 .12,.28 0,1 C-.12,.28 -.28,.12 -1,0 C-.28,-.12 -.12,-.28 0,-1 Z" />
);

// 胶囊搜索框（三屏共用一套：妲站 App 卡里的搜索栏 / 淘宝搜周边合作店铺 / B 站搜联动同人文社团）
const SearchPill: React.FC<{w: number; h: number; prefix?: React.ReactNode; kw: React.ReactNode; go?: string; press?: number; t: number}> = ({w, h, prefix, kw, go = '搜索', press = 1e9, t}) => {
  const k = h / 100, pr = t - press, dip = pr > 0 && pr < 0.5 ? Math.sin((Math.PI * pr) / 0.5) : 0;
  return (
    <div style={{width: w, height: h, borderRadius: 999, border: `${4 * k}px solid ${G}`, background: '#fff', display: 'flex', alignItems: 'center', padding: `0 ${8 * k}px 0 ${30 * k}px`, gap: 18 * k, boxShadow: '0 8px 22px rgba(70,110,10,.16)'}}>
      <Mag px={40 * k} />
      {prefix ? <span style={{display: 'flex', alignItems: 'center', paddingRight: 20 * k, borderRight: `${3 * k}px solid ${LINE}`, height: 52 * k}}>{prefix}</span> : null}
      <span style={{flex: 1, display: 'flex', alignItems: 'center'}}>{kw}</span>
      <span style={{background: G, color: CREAM, borderRadius: 999, height: 76 * k, padding: `0 ${34 * k}px`, display: 'flex', alignItems: 'center', fontSize: 34 * k, letterSpacing: '.08em', transform: `scale(${1 - 0.08 * dip})`, boxShadow: dip ? `0 0 0 ${10 * k * dip}px rgba(132,180,3,${0.25 * dip})` : undefined}}>{go}</span>
    </div>
  );
};

// 低对比图案底（大屏 A 镜头那套：四叶印、叶子、圆环、波浪、菱形、纸飞机，整片慢慢平移；40 秒刚好走整数格，循环无缝）
export const TileBg: React.FC<{T: number}> = ({T}) => {
  const ox = ((T * 26 * 3) / DUR) % 26, oy = ((T * 26 * 2) / DUR) % 26;
  return (
    <svg width={W} height={H} viewBox="0 0 177.78 100" preserveAspectRatio="xMidYMid slice" style={{position: 'absolute', left: 0, top: 0}}>
      <defs dangerouslySetInnerHTML={{__html: parts.tile.replace('patternUnits="userSpaceOnUse"', `patternUnits="userSpaceOnUse" patternTransform="translate(${-ox} ${oy})"`)}} />
      <rect width="177.78" height="100" fill="url(#tile)" />
    </svg>
  );
};
// 须弥菱格（海报那套实心块，块间露底色），奶白屏用；同样 40 秒走整数格
export const LatticeBg: React.FC<{T: number; fill?: string; gap?: string; op?: number}> = ({T, fill = '#eef5d8', gap = BG, op = 1}) => {
  const L = parts.lattice, ox = ((T * L.w * 2) / DUR) % L.w, oy = ((T * L.h) / DUR) % L.h;
  return (
    <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, opacity: op}}>
      <path d={L.d} transform={`translate(${-ox} ${-oy})`} fill={fill} stroke={gap} strokeWidth={5} />
    </svg>
  );
};

// 二维码（海报 qr_real 的画法：圆点码元、圆角定位角和校正块、中间挖 7×7 放四叶印、四周留 3 格白）。
// 入场：码元从中心往外一圈圈弹出来；2.6 秒后完全静止、和海报上扫过的码一模一样
const QR: React.FC<{px: number; t: number; a: number; dark?: string}> = ({px, t, a, dark = '#3b6304'}) => {
  const m = parts.qr as number[][], n = m.length, qz = 3, q = n + 2 * qz, c0 = Math.floor(n / 2);
  const inF = (x: number, y: number) => [[0, 0], [n - 7, 0], [0, n - 7]].some(([fx, fy]) => x >= fx && x < fx + 7 && y >= fy && y < fy + 7);
  const al = [[n - 7, n - 7]];
  const inA = (x: number, y: number) => al.some(([ax, ay]) => Math.abs(x - ax) <= 2 && Math.abs(y - ay) <= 2);
  const inL = (x: number, y: number) => Math.abs(x - c0) <= 3 && Math.abs(y - c0) <= 3;
  const dots: React.ReactNode[] = [];
  for (let y = 0; y < n; y++)
    for (let x = 0; x < n; x++) {
      if (!m[y][x] || inF(x, y) || inA(x, y) || inL(x, y)) continue;
      const d = Math.hypot(x - c0, y - c0) / (n * 0.72), s = Math.max(0, spring(t, a + 0.15 + d * 0.55, 2.6, 0.62));
      if (s > 0.01) dots.push(<circle key={x + '_' + y} cx={x + qz + 0.5} cy={y + qz + 0.5} r={0.44 * s} />);
    }
  const fs = spring(t, a, 2.0, 0.6), ls = spring(t, a + 0.75, 2.2, 0.55);
  return (
    <svg width={px} height={px} viewBox={`0 0 ${q} ${q}`} style={{display: 'block'}}>
      <rect width={q} height={q} rx={2.6} fill="#fff" />
      <g fill={dark}>{dots}</g>
      {[[0, 0], [n - 7, 0], [0, n - 7]].map(([fx, fy], i) => {
        const cx = fx + qz + 3.5, cy = fy + qz + 3.5;
        return (
          <g key={i} transform={`translate(${cx} ${cy}) scale(${fs}) translate(${-cx} ${-cy})`}>
            <rect x={fx + qz + 0.5} y={fy + qz + 0.5} width={6} height={6} rx={1.9} fill="none" stroke={dark} strokeWidth={1} />
            <rect x={fx + qz + 2} y={fy + qz + 2} width={3} height={3} rx={0.9} fill={dark} />
          </g>
        );
      })}
      {al.map(([ax, ay], i) => (
        <g key={i} opacity={clamp01(fs)}>
          <rect x={ax - 2 + qz + 0.5} y={ay - 2 + qz + 0.5} width={4} height={4} rx={1.2} fill="none" stroke={dark} strokeWidth={1} />
          <circle cx={ax + qz + 0.5} cy={ay + qz + 0.5} r={0.55} fill={dark} />
        </g>
      ))}
      <g transform={`translate(${q / 2} ${q / 2}) scale(${ls}) rotate(${(1 - ls) * -90})`}>
        <rect x={-3.2} y={-3.2} width={6.4} height={6.4} rx={1.8} fill="#fff" />
        <image href={img('leaf.svg')} x={-2.5} y={-2.5} width={5} height={5} />
      </g>
    </svg>
  );
};

// 油墨不足（海报第二十五轮 ink_filter）：细颗粒 + 大块噪声混合后卡阈值当遮罩
export const InkFilter: React.FC<{id: string; cut: number; seed: number}> = ({id, cut, seed}) => (
  <filter id={id} x="-20%" y="-20%" width="140%" height="140%" colorInterpolationFilters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves={1} seed={seed} result="fine" />
    <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves={2} seed={seed + 4} result="coarse" />
    <feComposite in="fine" in2="coarse" operator="arithmetic" k2={0.5} k3={0.5} result="mix" />
    <feColorMatrix in="mix" type="matrix" values={`0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  7.5 0 0 0 -${cut}`} result="mask" />
    <feComposite in="SourceGraphic" in2="mask" operator="in" />
  </filter>
);
// 邮戳落下：先放大、半透明，0.16 秒内砸到位（带一点过冲），墨色随后稳定
export function stampK(t: number, a: number) {
  const u = t - a;
  if (u < 0) return {s: 1.7, o: 0};
  const k = clamp01(u / 0.16), s = k < 1 ? lerp(1.7, 0.94, Easing.in(Easing.quad)(k)) : 1 - 0.06 * Math.exp(-(u - 0.16) * 14) * Math.cos((u - 0.16) * 30);
  return {s, o: clamp01(u / 0.08)};
}
// 注销线：n 道往左拖的波浪线，长短、起点各不同，从邮戳往外画出来
export function waves(n: number, L: number, gap: number, amp: number, wl: number) {
  const starts = [0, 14, 5, 22], phases = [0, 1.1, 2.3, 0.5], bows = [-6, -2, 2, 6], lens = [1, 0.85, 0.72, 0.58];
  return Array.from({length: n}, (_, k) => {
    const y0 = (k - (n - 1) / 2) * gap, len = L * lens[k], pts: string[] = [];
    for (let i = 0; i <= len; i += 2) {
      const tt = i / len;
      pts.push(`${-starts[k] - i},${y0 + amp * (1 - 0.35 * tt) * Math.sin((2 * Math.PI * i) / wl + phases[k]) + bows[k] * tt * tt}`);
    }
    return 'M' + pts.join(' L');
  });
}

// 纸飞机：沿一条轻微起伏的弧从左飞到右（贴上沿，不压字），身后的虚线跟着画出来再淡掉
const PaperPlane: React.FC<{t: number; a: number; y0?: number}> = ({t, a, y0 = 62}) => {
  const u = (t - a) / 2.1;
  if (u <= 0 || u >= 1.25) return null;
  const path = (k: number) => ({x: lerp(-120, W + 140, k), y: y0 + 26 * Math.sin(k * Math.PI * 1.6) - 18 * k});
  const k = E_SOFT(clamp01(u)), p = path(k), q = path(Math.min(1, k + 0.01)), ang = (Math.atan2(q.y - p.y, q.x - p.x) * 180) / Math.PI;
  const pts: string[] = [];
  for (let i = 0; i <= 60; i++) {
    const kk = Math.max(0, k - 0.32 + (0.32 * i) / 60), pp = path(kk);
    pts.push(`${pp.x.toFixed(1)},${(pp.y + 6).toFixed(1)}`);
  }
  return (
    <svg width={W} height={240} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}>
      <defs>
        <linearGradient id="ppTrail" gradientUnits="userSpaceOnUse" x1={path(Math.max(0, k - 0.32)).x} y1="0" x2={p.x} y2="0">
          <stop offset="0" stopColor={G} stopOpacity="0" />
          <stop offset="1" stopColor={G} stopOpacity=".55" />
        </linearGradient>
      </defs>
      <polyline points={pts.join(' ')} fill="none" stroke="url(#ppTrail)" strokeWidth={3} strokeDasharray="10 9" strokeLinecap="round" opacity={1 - clamp01((u - 0.9) / 0.35)} />
      <g transform={`translate(${p.x} ${p.y}) rotate(${ang}) scale(13)`}>
        <path d="M2.6,0 L-2.6,-1.6 L-1.2,.1 L-1.6,1.6 Z" fill={G} />
        <path d="M2.6,0 L-1.2,.1" stroke={CREAM} strokeWidth={0.16} fill="none" />
      </g>
    </svg>
  );
};

// ---- 底部 HUD：妲站标 + 四个页签（当前页一枚奶白胶囊，里面一条进度慢慢走满）+ 跑马灯落款 -------------------------------
const TAB_X0 = 196, TAB_GAP = 10;
const TABW: Record<string, number> = {'线下回顾': 178, '会场宣传片': 214, '花神诞祭': 178, '主办与制作': 214, '线上生日会': 214, '互动会场': 178, '生日会周边': 214, '联动同人文活动': 214, '网页会场': 178, '正片发布': 178};
const tabW = () => tabsOf().map((s) => TABW[s.label as string] ?? 214);
const tabX = () => tabW().map((_, i) => TAB_X0 + tabW().slice(0, i).reduce((s, w) => s + w + TAB_GAP, 0));
const TICKER = '插画 @主视觉画师　✦　第四届纳西妲生日会制作组 出品　✦　物料 周边合作店铺　✦　「旅叶知微」2026 第四届纳西妲生日会　✦　本活动为同人企划，与《原神》官方无关；《原神》素材的权利归米哈游所有，其他内容的相关权利、利益均归各自所有者享有。　✦　';
const TICKER_HS = '网页互动会场《花间同游》　' + ENTRY + '　✦　「花神诞祭」花车巡游　✦　插画 @主视觉画师　✦　第四届纳西妲生日会制作组 出品　✦　「旅叶知微」2026 第四届纳西妲生日会　✦　本活动为同人企划，与《原神》官方无关；《原神》素材的权利归米哈游所有，其他内容的相关权利、利益均归各自所有者享有。　✦　';
// 五块版：正片已发布、互动会场进行中都在跑马灯里（中途进直播间的人不用等一整轮）；用户 10-26 夜："不要出现前往xxxx查看入口的引导"
const TICKER_AL = '正片《旅叶知微》已发布　✦　网页互动会场《花间同游》进行中　✦　「花神诞祭」花车巡游　✦　插画 @主视觉画师　✦　第四届纳西妲生日会制作组 出品　✦　「旅叶知微」2026 第四届纳西妲生日会　✦　本活动为同人企划，与《原神》官方无关；《原神》素材的权利归米哈游所有，其他内容的相关权利、利益均归各自所有者享有。　✦　';
const URL_PILL = 520;         // 全程推成全屏时底部条右端的入口胶囊宽（窗口里地址栏写着，不放）
const Rail: React.FC<{T: number}> = ({T}) => {
  // 胶囊位置：停留时在当前页；转场期间跟着擦屏滑到下一页（最后一页 → 第 1 页时往回滑）
  const TABS = tabsOf(), N = TABS.length, TAB_W = tabW(), TAB_X = tabX(), TICK_X = TAB_X[N - 1] + TAB_W[N - 1] + 40;
  const tabOf = (si: number) => (SEGS[si].label ? TABS.findIndex((s) => s.label === SEGS[si].label) : -1);
  const si = segAt(T), blk = blockOf(si);
  let pos = Math.max(0, tabOf(si)), prog = (T - blk.t0) / (blk.t1 - blk.t0), hide = SEGS[si].label ? 0 : 1;
  TRANS.forEach((tr, i) => {
    const u = wrapd(T - tr.a);
    if (u >= 0 && u < tr.d) {
      const e = E_WIPE(u / tr.d), j = (i + 1) % SEGS.length, ta = tabOf(i), tb = tabOf(j);
      if (ta >= 0 && ta === tb) return;          // 同一块里换屏：胶囊不动，进度接着走
      if (ta >= 0 && tb >= 0) { pos = ta + e; prog = e < 0.5 ? 1 : 0; hide = 0; }          // 页签 → 页签：胶囊滑过去
      else if (ta >= 0) { pos = ta; prog = 1; hide = e; }          // 进满屏画面：底部条往下收
      else if (tb >= 0) { pos = tb; prog = 0; hide = 1 - e; }          // 从满屏画面出来：底部条升上来
    }
  });
  const iHS = HS ? SEGS.findIndex((sg) => sg.c === 9) : -1, tHS = iHS >= 0 ? segT(T, SEGS[iHS]) + LEAD[9] : 0;
  if (iHS >= 0 && HS_V === 'full') {          // 锁成全屏时（出对照静帧用）：片尾插画卡下沿有「画师：…」署名（y 1015–1035），这一段底部条收下去，擦到下一屏时再升上来
    const tr = TRANS[iHS], u = wrapd(T - tr.a), oHS = hsOrig(tHS);
    if (oHS > HS_ILLU - 1 && u < tr.d) hide = Math.max(hide, ramp(oHS, HS_ILLU - 0.6, 0.6, E_WIPE) * (1 - ramp(u, 0, tr.d, E_WIPE)));
  }
  // 全程推成全屏时，地址栏跟着窗口出画，底部条右端亮出网址胶囊：推的前 35% 跑马灯右沿先让开，之后胶囊再淡入（拉回时倒过来），两样不叠在一起
  const urlK = iHS >= 0 && segAt(T) === iHS ? hsFullK(tHS) : 0, tickK = clamp01(urlK / 0.35), pillK = clamp01((urlK - 0.35) / 0.65), TK = AL ? TICKER_AL : HS ? TICKER_HS : TICKER;
  const a = Math.floor(pos) % N, b = (a + 1) % N, e = pos - Math.floor(pos);
  const px = b === 0 ? lerp(TAB_X[a], TAB_X[0], e) : lerp(TAB_X[a], TAB_X[b], e), pw = lerp(TAB_W[a], TAB_W[b], e);
  const act = (k: number) => clamp01(1 - Math.abs((k === 0 && pos > N - 1 ? N : k) - pos));
  // 跑马灯：量出一段的宽，40 秒刚好走整数段
  const ref = useRef<HTMLSpanElement>(null);
  const [uw, setUw] = useState<number | null>(null);
  const [hd] = useState(() => delayRender('ticker'));
  useLayoutEffect(() => {
    if (ref.current) setUw(ref.current.getBoundingClientRect().width);
    continueRender(hd);
  }, [hd]);
  const k = uw ? Math.max(1, Math.round((DUR * 46) / uw)) : 1, off = uw ? -(((T / DUR) * k * uw) % uw) : 0;
  return (
    <div style={{position: 'absolute', left: 0, top: CH, width: W, height: RAIL, background: G1, borderTop: `4px solid ${LIGHT}`, display: 'flex', alignItems: 'center', color: CREAM, transform: `translateY(${hide * (RAIL + 8)}px)`}}>
      <Img src={img('dz_w.png')} style={{position: 'absolute', left: 52, top: 18, height: 36}} />
      <div style={{position: 'absolute', left: 168, top: 16, width: 2, height: 40, background: 'rgba(247,252,232,.35)'}} />
      <div style={{position: 'absolute', left: px, top: 13, width: pw, height: 46, borderRadius: 999, background: CREAM, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: `${clamp01(prog) * 100}%`, background: L2}} />
      </div>
      {TABS.map((s, i) => {
        const k_ = act(i), col = k_ > 0.5 ? G0 : CREAM;
        return (
          <div key={i} style={{position: 'absolute', left: TAB_X[i], top: 13, width: TAB_W[i], height: 46, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 25, color: col, opacity: 0.62 + 0.38 * k_}}>
            <span style={{width: 28, height: 28, borderRadius: 99, border: `2.5px solid ${col}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 16, letterSpacing: 0}}>{i + 1}</span>
            {s.label}
          </div>
        );
      })}
      {pillK > 0 ? (
        <div style={{position: 'absolute', right: 40, top: 13, width: URL_PILL, height: 46, borderRadius: 999, background: CREAM, color: G0, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 22, letterSpacing: '.03em', opacity: pillK, transform: `translateX(${(1 - pillK) * 30}px)`}}>
          {AL ? <LiveDot px={13} T={T} col={G0} /> : <Home px={22} col={G0} />}{hsAddr()}
        </div>
      ) : null}
      <div style={{position: 'absolute', left: TICK_X, right: 40 + (URL_PILL + 24) * tickK, top: 0, height: RAIL - 4, overflow: 'hidden', display: 'flex', alignItems: 'center', WebkitMaskImage: 'linear-gradient(90deg,transparent 0,#000 60px,#000 calc(100% - 60px),transparent 100%)'}}>
        <div style={{display: 'flex', transform: `translateX(${off}px)`, whiteSpace: 'nowrap', fontSize: 21, opacity: 0.88, letterSpacing: '.04em'}}>
          <span ref={ref}>{TK}</span>
          <span>{TK}</span>
          <span>{TK}</span>
        </div>
      </div>
    </div>
  );
};

// ==== ① 线上生日会 ＋ 关注妲站 ==============================================================================
// 左：邮戳圆窗（里面是旅行箱原画的草地背景，外圈环字慢转）+ 旅行箱的她（大屏烘的原画分层摇摆序列，带贴纸白边，头和箱子出窗）；
// 右：活动名胶囊 / 贴纸大字「下一站，线上见」/ 登机牌（左：B站首播·同步直播、10月27日、20:00、节目单；票根：三个平台 → 搜「纳西妲相关收集站」→ 关注）。
// 动作：打字搜索 → 结果行出来 → 点「关注」变「已关注」（涟漪）→ 登机牌盖 10.27 邮戳（涟漪）
const S1: React.FC<{t: number; T: number}> = ({t, T}) => {
  const CX = 430, CY = 600, R = 440, RB = 58;          // 批注：角色放大 → 圆窗跟着放大，被下沿裁
  const win = ramp(t, 0.05, 0.9), ringR = ramp(t, 0.0, 1.1);
  const fig = spring(t, 0.3, 1.25, 0.72), figO = ramp(t, 0.3, 0.3);
  const frame = Math.floor(((T * FPS) % 240 + 240) % 240);
  const ring = 'NAHIDA FES 2026 ✦ 下一站，线上见 ✦ ONLINE BIRTHDAY PARTY ✦ 10.27 20:00 ✦ ';
  // 动作时刻
  const tType = 1.95, tRes = 3.2, tTap = 4.15;          // 批注"这个地方信息太多，太乱，没有层级感"：去掉了登机牌上的 10.27 邮戳（盖章留给妲文那屏）
  const ripTap: Rip = {t: tTap, x: 1610, y: 850, v: 1100, amp: 0.8};
  const rr = (x: number, y: number) => ripT(t, ripTap, x, y);
  const tk = spring(t, 0.85, 1.35, 0.68), tkO = ramp(t, 0.85, 0.25);
  const up = (a: number, d = 24) => ({opacity: ramp(t, a, 0.3), transform: `translateY(${(1 - ramp(t, a, 0.55)) * d}px)`});
  const followed = t > tTap + 0.12, tapK = t - tTap, dip = tapK > 0 && tapK < 0.36 ? Math.sin((Math.PI * tapK) / 0.36) : 0;
  const r1 = rng(7), bars: React.ReactNode[] = [];
  for (let y = 0; y < 150; ) {
    const w_ = [1.8, 1.8, 3.6, 5.4][Math.floor(r1() * 4)];
    bars.push(<rect key={y} x={0} y={y} width={30} height={w_} />);
    y += w_ + [1.8, 3.6, 5.4][Math.floor(r1() * 3)];
  }
  const bob = Math.sin((2 * Math.PI * T) / 4) * 5;
  return (
    <AbsoluteFill style={{background: BG}}>
      <LatticeBg T={T} op={0.9} />
      {/* 圆窗 + 环 */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <defs>
          <clipPath id="s1win"><circle cx={CX} cy={CY} r={R * win} /></clipPath>
          <path id="s1ring" d={`M${CX - (R + RB / 2)},${CY} a${R + RB / 2},${R + RB / 2} 0 1 1 ${2 * (R + RB / 2)},0 a${R + RB / 2},${R + RB / 2} 0 1 1 ${-2 * (R + RB / 2)},0`} />
        </defs>
        <g clipPath="url(#s1win)">
          <image href={img('hero_bg.jpg')} x={CX - R - 40} y={CY - R - 40} width={2 * R + 80} height={2 * R + 80} preserveAspectRatio="xMidYMid slice" transform={`rotate(${6 * Math.sin((2 * Math.PI * T) / DUR)} ${CX} ${CY}) scale(1)`} style={{transformOrigin: `${CX}px ${CY}px`}} />
          <circle cx={CX} cy={CY} r={R} fill="rgba(132,180,3,.16)" />
        </g>
        <g transform={`translate(${CX} ${CY}) scale(${0.86 + 0.14 * ringR}) rotate(${-40 * (1 - ringR) + (T * 360) / DUR}) translate(${-CX} ${-CY})`} opacity={ramp(t, 0, 0.3)}>
          <circle cx={CX} cy={CY} r={R + RB / 2} fill="none" stroke={G} strokeWidth={RB} />
          <circle cx={CX} cy={CY} r={R + 3} fill="none" stroke={CREAM} strokeWidth={3} strokeDasharray="2 9" strokeLinecap="round" />
          <text style={{...FY, fontSize: 25, fill: CREAM, letterSpacing: 2}} dy={9}>
            <textPath href="#s1ring" textLength={2 * Math.PI * (R + RB / 2) - 8} lengthAdjust="spacing">{ring}</textPath>
          </text>
        </g>
      </svg>
      {/* 蝴蝶（原画分层里的，慢慢飘） */}
      {[[0, 850, 150, 78], [1, 70, 300, 58]].map(([i, x, y, s]) => (
        <Img key={i} src={img(i ? 'bf3.png' : 'bf2.png')} style={{position: 'absolute', left: x + Math.sin(T * 0.55 + i * 2) * 7, top: y + Math.cos(T * 0.8 + i) * 5, width: s, opacity: ramp(t, 1.0 + i * 0.2, 0.5) * 0.95, transform: `rotate(${Math.sin(T * 1.0 + i) * 4 + (i ? -20 : 15)}deg) scaleX(${0.88 + 0.12 * Math.cos(T * 2 * Math.PI * 0.85 + i)})`}} />
      ))}
      {/* 人物 */}
      <Img src={staticFile(`seq/xl/${String(frame).padStart(4, '0')}.webp`)} style={{position: 'absolute', left: -90, top: 76, width: 1210, opacity: figO, transform: `translateY(${(1 - fig) * 300 + bob}px) rotate(${(1 - fig) * -5}deg)`, transformOrigin: '40% 100%'}} />
      {/* 停留段的小事件：6.9 秒起一架纸飞机贴上沿飞过，身后拖一道虚线（大屏停留段的做法） */}
      <PaperPlane t={t} a={6.9} />
      {/* 右栏 */}
      <div style={{position: 'absolute', left: 888, width: 952, top: 108, display: 'flex', justifyContent: 'center', ...up(0.45, 18)}}>
        <div style={{display: 'inline-flex', alignItems: 'center', background: 'rgba(255,255,255,.78)', border: '2.5px solid rgba(132,180,3,.4)', borderRadius: 999, padding: '9px 28px 10px', fontSize: 30, color: MID, letterSpacing: '.04em', whiteSpace: 'nowrap'}}>「旅叶知微」2026第四届纳西妲生日会</div>
      </div>
      <Sticker text="下一站，线上见" size={120} t={t} a={0.55} style={{position: 'absolute', left: 888, width: 952, top: 192, justifyContent: 'center'}} />
      {/* 登机牌 */}
      <div style={{position: 'absolute', left: 888, top: 380, width: 952, height: 520, opacity: tkO, transform: `translate(${(1 - tk) * 140}px, ${(1 - tk) * 160}px) rotate(${-1.3 - (1 - tk) * 7}deg)`, filter: 'drop-shadow(0 12px 22px rgba(70,110,10,.22))'}}>
        <div style={{position: 'relative', width: '100%', height: '100%', background: PAPER, borderRadius: 26, overflow: 'hidden', WebkitMask: 'radial-gradient(circle 20px at 500px 0,#0000 97%,#000) top/100% 51% no-repeat,radial-gradient(circle 20px at 500px 100%,#0000 97%,#000) bottom/100% 51% no-repeat'}}>
          <div style={{position: 'absolute', left: 0, top: 0, right: 0, height: 64, background: G, color: CREAM, display: 'flex', alignItems: 'center', fontSize: 31, letterSpacing: '.08em'}}>
            <div style={{width: 500, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 34px'}}>线上生日会<span style={{fontSize: 16, letterSpacing: '.3em', opacity: 0.62}}>BOARDING PASS</span></div>
            <div style={{flex: 1, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 30px'}}>关注妲站<span style={{fontSize: 16, letterSpacing: '.3em', opacity: 0.62}}>FOLLOW</span></div>
          </div>
          {/* 左：线上生日会 */}
          <div style={{position: 'absolute', left: 0, top: 64, width: 500, bottom: 0, padding: '34px 36px 0'}}>
            <div style={{transform: rr(1050, 470), fontSize: 31, color: MID, letterSpacing: '.04em'}}>B站首播·同步直播</div>
            <div style={{display: 'flex', alignItems: 'baseline', marginTop: 10, color: G, lineHeight: 1, transform: rr(1080, 560)}}>
              <span style={{fontSize: 104}}>10</span><span style={{fontSize: 50, margin: '0 6px 0 4px'}}>月</span><span style={{fontSize: 104}}>27</span><span style={{fontSize: 50, marginLeft: 4}}>日</span>
            </div>
            <div style={{display: 'flex', alignItems: 'baseline', marginTop: 8, color: MID, lineHeight: 1, transform: rr(1060, 650)}}>
              <span style={{fontSize: 96}}>20:00</span><span style={{fontSize: 30, marginLeft: 14, color: MUTED}}>开播</span>
            </div>
            {/* 节目单降一级：虚线隔开，浅色小标 + 一行字（原来五个胶囊 + 邮戳挤在一起，没有层级） */}
            <div style={{marginTop: 20, paddingTop: 14, borderTop: `2.4px dashed ${LINE}`, width: 428, transform: rr(1100, 760)}}>
              <div style={{fontSize: 17, letterSpacing: '.3em', color: '#a6c94c'}}>节目单</div>
              <div style={{fontSize: 22, color: DARK, marginTop: 6, whiteSpace: 'nowrap'}}>开场曲·主线剧情·单品·来信展示·大合唱</div>
            </div>
            <div style={{position: 'absolute', left: 36, bottom: 22, display: 'flex', gap: 26, fontSize: 16, color: '#b9d47a', letterSpacing: '.06em', whiteSpace: 'nowrap'}}>
              {[['FLIGHT', 'NHDFES 2026'], ['ROUTE', 'ERT → ONLINE']].map(([k, v]) => <span key={k}><span style={{fontSize: 12, letterSpacing: '.18em', marginRight: 6}}>{k}</span>{v}</span>)}
            </div>
            <svg width={30} height={150} fill="#d6e8a8" style={{position: 'absolute', right: 26, top: 26}}>{bars}</svg>
          </div>
          {/* 票根：关注妲站。三个平台 → 搜索栏（打字）→ 搜出来的账号卡 → 整行「关注」按钮（点一下变「已关注」）；底部一行浅色装饰字段和左边对齐 */}
          <div style={{position: 'absolute', left: 500, top: 64, right: 0, bottom: 0, borderLeft: `3px dashed ${LINE}`, padding: '30px 24px 0'}}>
            <div style={{display: 'flex', gap: 10}}>
              {[['bili_t.png', 30], ['douyin_t.png', 36], ['xhs_t.png', 30]].map(([f, h_], i) => (          // 批注"平台logo稍微大一点"：裁掉透明边后按墨迹定高
                <span key={i} style={{flex: 1, height: 68, display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#fff', border: '2.5px solid #dcebb3', borderRadius: 999, transform: rr(1460 + i * 110, 520)}}>
                  <Img src={img(f as string)} style={{height: h_ as number}} />
                </span>
              ))}
            </div>
            <div style={{marginTop: 18, background: '#fff', borderRadius: 24, boxShadow: '0 5px 16px rgba(70,110,10,.16)', padding: 14, height: 266}}>
              <div style={{height: 62, borderRadius: 999, background: '#eef6d6', display: 'flex', alignItems: 'center', gap: 8, padding: '0 16px 0 18px', transform: rr(1600, 650)}}>
                <Mag px={25} />
                <Typed text="纳西妲相关收集站" t={t} a={tType} cps={7.5} size={29} />
                <span style={{marginLeft: 'auto', fontSize: 20, color: G, letterSpacing: '.08em', whiteSpace: 'nowrap'}}>搜索</span>
              </div>
              <div style={{opacity: ramp(t, tRes, 0.25), transform: `translateY(${(1 - ramp(t, tRes, 0.45)) * 26}px)`}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 16, marginTop: 14, padding: '0 6px', transform: rr(1560, 760)}}>
                  <Img src={img('avatar.jpg')} style={{width: 76, height: 76, borderRadius: 99, border: `3px solid ${L2}`, flex: 'none'}} />
                  <div style={{fontSize: 27, color: DARK, whiteSpace: 'nowrap'}}>公告·直播·回放</div>
                </div>
                <div style={{position: 'relative', marginTop: 14, height: 64, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 28, letterSpacing: '.1em', whiteSpace: 'nowrap', background: followed ? L2 : G, color: followed ? MID : CREAM, transform: `scale(${1 - 0.06 * dip})`}}>
                  <svg width={22} height={22} viewBox="0 0 10 10" style={{flex: 'none'}}>
                    {followed ? <path d="M1.6 5.3 L4 7.6 L8.6 2.6" stroke={MID} strokeWidth={1.7} fill="none" strokeLinecap="round" strokeLinejoin="round" /> : <path d="M5 1.2 V8.8 M1.2 5 H8.8" stroke={CREAM} strokeWidth={1.9} strokeLinecap="round" />}
                  </svg>
                  {followed ? '已关注' : '关注'}
                  {/* 点按的一圈 + 迸出四颗小星 */}
                  {tapK > 0 && tapK < 0.9 ? (
                    <svg width={420} height={200} viewBox="-210 -100 420 200" style={{position: 'absolute', left: '50%', top: '50%', marginLeft: -210, marginTop: -100, overflow: 'visible', pointerEvents: 'none'}}>
                      <circle r={26 + 80 * E_IN(clamp01(tapK / 0.6))} fill="none" stroke={G} strokeWidth={3} opacity={1 - clamp01(tapK / 0.6)} />
                      {[[-1, -1], [1, -1], [1.2, 0.6], [-1.2, 0.5]].map(([dx, dy], i) => {
                        const k_ = E_IN(clamp01((tapK - 0.04) / 0.7));
                        return <Spark key={i} x={dx * (110 + 50 * k_)} y={dy * (26 + 30 * k_)} r={11 * (1 - k_) + 2} col={i % 2 ? LIGHT : '#ffe57a'} rot={45 * k_} o={1 - clamp01((tapK - 0.45) / 0.4)} />;
                      })}
                    </svg>
                  ) : null}
                </div>
              </div>
            </div>
            <div style={{position: 'absolute', left: 26, bottom: 22, display: 'flex', gap: 22, fontSize: 16, color: '#b9d47a', letterSpacing: '.06em', whiteSpace: 'nowrap'}}>
              {[['PLATFORM', 'BILI · DOUYIN · XHS'], ['SEAT', 'ALL']].map(([k, v]) => <span key={k}><span style={{fontSize: 12, letterSpacing: '.18em', marginRight: 6}}>{k}</span>{v}</span>)}
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ==== ② 线上互动会场 =======================================================================================
// 会场截图带网页界面原样用（用户 10-23："我说的是截图带UI直接用"）。两种排法，S2_V 选（出静帧时用环境变量 S2=bleed / card 切）：
//   bleed：截图铺满整屏（左上是它自己的花间同游 logo，所以不再贴我们的贴纸）；标题放在它的 logo 右边的天空上；右边奶白「入场券」压在登录按钮下面
//   card ：截图整张（不裁）放进一个浏览器窗口卡片（地址栏 <活动网站地址>），右上角贴花间同游贴纸；饱和绿底 + 图标平铺
const S2_V: string = (getInputProps() as {s2?: string}).s2 || 'card';          // 用户选了 card（浏览器窗口）
const S2: React.FC<{t: number; T: number}> = ({t, T}) => {
  const up2 = (a: number) => ({opacity: ramp(t, a, 0.3), transform: `translateY(${(1 - ramp(t, a, 0.5)) * 16}px)`});
  const tSlap = 1.0, slap = spring(t, tSlap, 2.2, 0.5), slapO = ramp(t, tSlap, 0.08);
  const qa = spring(t, 0.6, 1.4, 0.75), qaO = ramp(t, 0.6, 0.2);
  const tQR = 1.05, vf = spring(t, 2.15, 2.0, 0.55), breathe = t > 2.8 ? Math.sin((2 * Math.PI * (t - 2.8)) / 2.2) : 0;
  const QPX = 372, QX = 54, QY = 148;          // 码在入场券中间那段白色（96–572）里上下左右都居中；批注"现在大的有些吓人……可以稍微小一些"：432 → 372
  const tag = spring(t, 0.75, 2.2, 0.6);
  let top: React.ReactNode;
  if (S2_V === 'bleed') {
    const ripS: Rip = {t: 0.75, x: 420, y: 250, v: 1200};
    const zoom = 1 + 0.05 * (1 - ramp(t, 0, 1.6)) + 0.025 * clamp01((t - 1.6) / 9.5);          // 原图 2286×1292 缩到 1920 宽（0.84），整张铺；最下面一条（备案号末行）压在 HUD 下面
    top = (
      <>
        <Img src={img('venue_ui.jpg')} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1085, maxWidth: 'none', transformOrigin: '960px 420px', transform: `scale(${zoom})`}} />
        <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse 760px 380px at 34% 13%, rgba(92,146,8,.5), rgba(92,146,8,0) 100%)'}} />
        <div style={{position: 'absolute', left: 300, top: 50, fontSize: 22, letterSpacing: '.36em', color: CREAM, opacity: 0.85 * ramp(t, 0.25, 0.4)}}>ONLINE VENUE</div>
        <Sticker text="线上互动会场" size={100} t={t} a={0.3} variant="cream" style={{position: 'absolute', left: 290, top: 84, transform: ripT(t, ripS, 600, 140)}} />
        <div style={{position: 'absolute', left: 298, top: 222, opacity: ramp(t, 0.75, 0.15), transform: `scale(${0.6 + 0.4 * tag})`, transformOrigin: '0 50%'}}>
          <span style={{display: 'inline-block', background: G, color: CREAM, fontSize: 32, padding: '8px 28px 10px', borderRadius: 999, whiteSpace: 'nowrap', letterSpacing: '.08em', border: `5px solid ${PAPER}`, boxShadow: '0 6px 14px rgba(40,70,5,.25)'}}>多人网页游戏</span>
        </div>
      </>
    );
  } else {
    const card = spring(t, 0.35, 1.3, 0.7), cardO = ramp(t, 0.35, 0.25), ripS: Rip = {t: 1.25, x: 194, y: 434, v: 1200};
    // 花间同游贴纸（用户：Logo 的位置可以优化）：压在截图里网站自己那枚小 logo 上——入场时从小 logo 的位置（随窗口转 -2° 后约 (175, 415)）蹦出来放大，盖住那枚小 logo、略探出窗口左边（不压地址栏）
    const pop = spring(t, 1.15, 1.7, 0.55), popO = ramp(t, 1.12, 0.08), px_ = lerp(173, 194, pop), py_ = lerp(395, 434, pop);
    const CWd = 1040, SH = CWd / (2286 / 1292), BAR = 54;
    top = (
      <>
        <TileBg T={T} />
        <div style={{position: 'absolute', left: 1080, top: -100, width: 1000, height: 1100, background: 'radial-gradient(closest-side, rgba(226,240,170,.42), rgba(226,240,170,0))'}} />
        <div style={{position: 'absolute', left: 112, top: 80, fontSize: 22, letterSpacing: '.36em', color: CREAM, opacity: 0.7 * ramp(t, 0.25, 0.4)}}>ONLINE VENUE</div>
        <Sticker text="线上互动会场" size={100} t={t} a={0.3} variant="cream" style={{position: 'absolute', left: 100, top: 112, transform: ripT(t, ripS, 400, 170)}} />
        {/* 浏览器窗口：奶白标题栏（三个圆点 + 地址栏）+ 整张截图 */}
        <div style={{position: 'absolute', left: 96, top: 262, width: CWd + 20, opacity: cardO, transform: `translate(${(1 - card) * -180}px, ${(1 - card) * 120}px) rotate(${-2 + (1 - card) * -8}deg) ${ripT(t, ripS, 620, 600)}`, filter: 'drop-shadow(0 16px 26px rgba(40,70,5,.32))'}}>
          <div style={{background: PAPER, borderRadius: 20, padding: '0 10px 10px'}}>
            <div style={{height: BAR, display: 'flex', alignItems: 'center', gap: 10, padding: '0 10px'}}>
              {[LIGHT, '#b9d47a', G].map((c, i) => <span key={i} style={{width: 16, height: 16, borderRadius: 99, background: c}} />)}
              <span style={{marginLeft: 18, flex: 1, height: 34, borderRadius: 999, background: '#eef6d6', display: 'flex', alignItems: 'center', gap: 10, padding: '0 18px', fontSize: 21, color: MID, letterSpacing: '.03em'}}>
                {HS ? <><Home px={18} />{ENTRY}</> : <><svg width={16} height={18} viewBox="0 0 16 18"><rect x="1.5" y="8" width="13" height="9" rx="2.4" fill={G} /><path d="M4.5 8 V5.5 a3.5 3.5 0 0 1 7 0 V8" fill="none" stroke={G} strokeWidth="2" /></svg><活动网站地址>
              </span>
            </div>
            <div style={{width: CWd, height: SH, borderRadius: 10, overflow: 'hidden', position: 'relative'}}>
              <Img src={img('venue_ui.jpg')} style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', transform: `scale(${1 + 0.02 * clamp01(t / 11)})`}} />
            </div>
          </div>
          <span style={{position: 'absolute', left: '50%', bottom: -26, transform: `translateX(-50%) scale(${0.6 + 0.4 * tag})`, opacity: ramp(t, 0.75, 0.15), background: G, color: CREAM, fontSize: 32, padding: '9px 30px 11px', borderRadius: 999, whiteSpace: 'nowrap', letterSpacing: '.08em', border: `5px solid ${PAPER}`}}>多人网页游戏</span>
        </div>
        <Img src={img('hjty.png')} style={{position: 'absolute', left: px_ - 130, top: py_ - 98, width: 260, opacity: popO, transform: `scale(${lerp(0.37, 1, pop)}) rotate(${lerp(-2, -8, pop) + Math.sin(T * 1.4) * 1.5}deg)`, filter: `drop-shadow(0 ${3 + 8 * clamp01(pop)}px ${4 + 9 * clamp01(pop)}px rgba(40,70,5,.32))`}} />
      </>
    );
  }
  return (
    <AbsoluteFill style={{background: '#dcefd8'}}>
      {top}
      {/* 入场券：深绿抬头 / 码（白色中段居中）/ 网址票根，段与段之间虚线 + 两侧缺口 */}
      <div style={{position: 'absolute', left: 1300, top: 171, width: 480, height: 662, opacity: qaO, transform: `perspective(1600px) rotateY(${(1 - qa) * -70}deg) translateY(${(1 - qa) * 40}px)`, transformOrigin: '100% 50%', filter: 'drop-shadow(0 18px 30px rgba(40,70,5,.34))'}}>
        <div style={{position: 'relative', width: '100%', height: '100%', background: PAPER, borderRadius: 26, overflow: 'hidden', WebkitMask: 'radial-gradient(circle 17px at 0 96px,#0000 97%,#000) left top/51% 334px no-repeat,radial-gradient(circle 17px at 100% 96px,#0000 97%,#000) right top/51% 334px no-repeat,radial-gradient(circle 17px at 0 238px,#0000 97%,#000) left bottom/51% 328px no-repeat,radial-gradient(circle 17px at 100% 238px,#0000 97%,#000) right bottom/51% 328px no-repeat'}}>
          <div style={{position: 'absolute', left: 0, top: 0, right: 0, height: 96, background: G1, color: CREAM, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, fontSize: 42, letterSpacing: '.1em'}}>
            <Leaf px={30} style={{filter: 'brightness(0) invert(1)', opacity: 0.9}} />{HS ? '这样进入会场' : '扫码进入会场'}
          </div>
          <div style={{position: 'absolute', left: 28, right: 28, top: 96, borderTop: `3px dashed ${LINE}`}} />
          <div style={{position: 'absolute', left: 28, right: 28, top: 571, borderTop: `3px dashed ${LINE}`}} />
          {HS ? (
            <>
              {/* 直播间画面不放二维码、也不写网址（用户 10-26："前往「纳西妲相关收集站」账号主页查看入口"）：码的位置换成 妲站标 → 搜索框里逐字打出「纳西妲相关收集站」→「账号主页查看入口」，中段 96–571 里上下居中 */}
              <Img src={img('dz_g.png')} style={{position: 'absolute', left: (480 - 320) / 2, top: 187 - 30, width: 320, opacity: ramp(t, tQR, 0.2), transform: `scale(${0.7 + 0.3 * spring(t, tQR, 2.0, 0.6)})`}} />
              <div style={{position: 'absolute', left: 34, right: 34, top: 331, height: 76, borderRadius: 999, border: `4px solid ${G}`, background: '#fff', display: 'flex', alignItems: 'center', gap: 12, padding: '0 22px', opacity: ramp(t, tQR + 0.3, 0.2), boxShadow: '0 8px 18px rgba(70,110,10,.14)'}}>
                <Mag px={30} />
                <Typed text="纳西妲相关收集站" t={t} a={tQR + 0.55} cps={9} size={32} />
              </div>
              <div style={{position: 'absolute', left: 0, right: 0, top: 437, height: 44, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 34, color: DARK, letterSpacing: '.06em', ...up2(tQR + 1.6)}}>
                <Home px={30} col={G} />账号主页查看入口
              </div>
            </>
          ) : (
            <div style={{position: 'absolute', left: QX, top: QY}}>
              <QR px={QPX} t={t} a={tQR} />
            </div>
          )}
          {/* 取景角：码拼好之后从外往里合上，然后轻轻呼吸 */}
          <svg width={480} height={662} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', display: HS ? 'none' : undefined}}>
            {[[0, 0], [1, 0], [0, 1], [1, 1]].map(([sx, sy], i) => {
              const g = lerp(56, 14, vf) + 3 * breathe, a_ = 42, x = sx ? QX + QPX + g : QX - g, y = sy ? QY + QPX + g : QY - g, dx = sx ? -1 : 1, dy = sy ? -1 : 1;
              return <path key={i} d={`M${x} ${y + dy * a_} V${y} H${x + dx * a_}`} fill="none" stroke={G} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" opacity={ramp(t, 2.15, 0.2)} />;
            })}
          </svg>
          <div style={{position: 'absolute', left: 0, right: 0, top: 574, height: 88, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 28, color: MID, letterSpacing: '.04em', opacity: ramp(t, 2.3, 0.35), transform: `translateY(${(1 - ramp(t, 2.3, 0.5)) * 14}px)`}}>{HS ? '网页互动会场《花间同游》' : '<活动网站地址>'}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ==== ③ 生日会周边 ========================================================================================
// 奶白底；左上标题；右上周边合作店铺吊牌（挂在屏幕上沿，掉下来后按阻尼摆晃）；中间四张实物照片卡像发牌一样从右边飞进来；底部淘宝搜索「周边合作店铺」
const GOODS = [
  {f: 'goods1.jpg', name: '2026 生日会纪念吧唧', rot: -3},
  {f: 'goods2.jpg', name: '纳西妲主题立牌', rot: 2},
  {f: 'goods3.jpg', name: '「月草赐慧」NFC卡', rot: -2},
  {f: 'goods4.jpg', name: '纳西妲主题钥匙扣', rot: 3},
];
const S3: React.FC<{t: number; T: number}> = ({t, T}) => {
  // 吊牌：先从上面掉下来（0.25–0.75 秒），然后阻尼摆（周期约 1.5 秒），之后只剩很小的风摆
  const drop = spring(t, 0.25, 1.4, 0.75), sw = t > 0.55 ? 15 * Math.exp(-(t - 0.55) * 0.9) * Math.sin(2 * Math.PI * (t - 0.55) / 1.5) : 15 * clamp01(t / 0.55);
  const tagRot = sw + 1.4 * Math.sin((2 * Math.PI * T) / 3.3);
  const CW = 372, GAP = 48, X0 = (W - (4 * CW + 3 * GAP)) / 2, TOP = AL ? 344 : 300;          // 方形原图整张放（用户：四个周边产品用方形原图，尽量不要裁切）；五块版没有搜索框，整排往下挪到上下居中
  const tSheen = 4.6;
  return (
    <AbsoluteFill style={{background: BG}}>
      <LatticeBg T={T} op={0.9} />
      <div style={{position: 'absolute', left: 112, top: 92, fontSize: 22, letterSpacing: '.36em', color: '#a6c94c', opacity: ramp(t, 0.25, 0.4)}}>OFFICIAL STORE</div>
      <Sticker text="生日会周边" size={104} t={t} a={0.3} style={{position: 'absolute', left: 100, top: 128}} />
      {/* 吊牌：切角牌面（主绿描边 + 里圈奶白虚线缝线）+ 铜扣 + 绳子，挂在屏幕上沿外 */}
      <div style={{position: 'absolute', left: 1540, top: -100, width: 250, height: 380, transformOrigin: '125px 0px', transform: `translateY(${(1 - drop) * -400}px) rotate(${tagRot}deg)`, filter: 'drop-shadow(0 12px 18px rgba(70,110,10,.22))'}}>
        <svg width={250} height={380} viewBox="0 -120 250 380" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <path d="M125 -120 C 121 -70, 129 -20, 125 26" stroke="#a9cc4f" strokeWidth={4} fill="none" strokeLinecap="round" />
          <path d="M52 2 H198 L248 44 V238 Q248 258 228 258 H22 Q2 258 2 238 V44 Z" fill={PAPER} stroke={G} strokeWidth={4} strokeLinejoin="round" />
          <path d="M57 14 H193 L236 50 V232 Q236 246 222 246 H28 Q14 246 14 232 V50 Z" fill="none" stroke={LINE} strokeWidth={2} strokeDasharray="5 5" strokeLinejoin="round" />
          <circle cx={125} cy={26} r={12} fill={L2} stroke={G} strokeWidth={3.5} />
          <circle cx={125} cy={26} r={4.5} fill={PAPER} stroke={G} strokeWidth={1.5} />
        </svg>
        <Img src={img('yc_logo.png')} style={{position: 'absolute', left: 35, top: 168, width: 180}} />
      </div>
      {/* 四张实物照片卡（名字不跟卡片转角，统一排在一条水平线上） */}
      {GOODS.map((g, i) => {
        const a = 0.55 + i * 0.13, s = spring(t, a, 1.35, 0.7), o = ramp(t, a, 0.15);
        const fl = Math.sin((2 * Math.PI * (T + i * 0.7)) / 3.6) * 5;
        // 光泽：每张依次轻轻侧转一下，反光跟着转角走
        const u = clamp01((t - tSheen - i * 0.16) / 0.9), tilt = Math.sin(Math.PI * u) * 9;
        const x = X0 + i * (CW + GAP);
        return (
          <React.Fragment key={i}>
            <div style={{position: 'absolute', left: x, top: TOP + (i % 2 ? 18 : 0), width: CW, opacity: o, transform: `translate(${(1 - s) * (W - x + 200)}px, ${(1 - s) * -160 + fl}px) rotate(${g.rot + (1 - s) * 24}deg)`}}>
              <div style={{width: CW, height: CW, background: '#fff', borderRadius: 16, padding: 14, boxShadow: '0 14px 26px rgba(70,110,10,.2)', transform: `perspective(900px) rotateY(${tilt}deg)`, position: 'relative', overflow: 'hidden'}}>
                <Img src={img(g.f)} style={{width: '100%', height: '100%', borderRadius: 10, display: 'block'}} />
                <div style={{position: 'absolute', inset: 0, background: `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-30, 110, u) - 18}%, rgba(255,255,255,.5) ${lerp(-30, 110, u)}%, rgba(255,255,255,0) ${lerp(-30, 110, u) + 18}%)`, opacity: Math.sin(Math.PI * u)}} />
              </div>
            </div>
            <div style={{position: 'absolute', left: x - 30, width: CW + 60, top: TOP + CW + 44, textAlign: 'center', fontSize: 32, color: DARK, whiteSpace: 'nowrap', opacity: ramp(t, a + 0.45, 0.3), transform: `translateY(${(1 - ramp(t, a + 0.45, 0.5)) * 12}px)`}}>{g.name}</div>
          </React.Fragment>
        );
      })}
      {/* 淘宝搜索（五块版不放：用户 10-26 "淘宝店方面的宣传……引流向的可能得谨慎一些"，直播间里不往站外店铺引） */}
      <div style={{display: AL ? 'none' : undefined, position: 'absolute', left: (W - 820) / 2, top: 826, opacity: ramp(t, 1.45, 0.2), transform: `scaleX(${0.4 + 0.6 * spring(t, 1.45, 1.6, 0.75)})`}}>
        <SearchPill w={820} h={96} t={t} press={3.15} prefix={<span style={{fontSize: 32, color: G, letterSpacing: '.08em'}}>淘宝</span>} kw={<Typed text="周边合作店铺" t={t} a={2.2} cps={5.5} size={44} />} />
      </div>
    </AbsoluteFill>
  );
};

// ==== ④ 联动同人文活动 ========================================================================================
// 整屏一封航空信（斜纹边）；左上「联动活动」；左栏：联动同人文活动 / 副题 / 时间 + B站搜「联动同人文社团」；
// 右栏：纪念票贴在邮票位 + 邮戳砸下（油墨不足 + 四道注销线）；报关单抬头「参与可以获得专属周边！」，作者、读者两行勾选
export const PMX = 1196, PMY = 480, PMX0 = PMX, PMY0 = PMY;          // 信封里整组上下居中（联动活动胶囊挪进纸面后整体下移 44）
const S4: React.FC<{t: number; T: number}> = ({t, T}) => {
  const tStamp = 0.95, pm = stampK(t, tStamp), ripP: Rip = {t: tStamp, x: PMX, y: PMY, v: 1100};
  const tk = spring(t, 0.2, 1.3, 0.7), tab = spring(t, 0.05, 2.0, 0.55);
  const rule = (_a: number) => ({borderBottom: `3px dashed #d3e6a4`});          // 信封上印好的：跟着整封信一起进来
  const wv = waves(4, 160, 15, 4.6, 24), draw = ramp(t, tStamp + 0.08, 0.55, E_SOFT);
  // 直播后（AL）：用户 10-26 晚"联动那屏的信息需要更新。主专栏那个时候应该已经发布了。已经不接受生日会投稿了，但日常投稿可以"
  //   抽奖照联动同人文社团 10-24 动态的置顶评论：转发该动态参与，11 月 5 日开奖，三份（奖品是周边合作店铺在售商品任选，不写店名平台）
  const rows = AL ? [
    {who: '读者', act: '转发抽奖动态', ic: 'ticket', get: '抽 3 份周边'},
    {who: '作者', act: '日常投稿', ic: 'gift', get: '随时欢迎'},
  ] : [
    {who: '作者', act: '投稿你的创作', ic: 'gift', get: '创作者限定礼盒'},
    {who: '读者', act: '关注账号动态', ic: 'ticket', get: '抽奖'},
  ];
  const head = AL ? '现在还可以参与！' : '参与可以获得专属周边！';
  const sheenU = clamp01((t - 5.2) / 1.1);
  // 专属周边的「提醒」（批注：专属周边可以有微动画效果作为提醒）：每隔约 2.4 秒，抬头那句逐字浮起一道波、字色闪暖黄、一道光扫过抬头、「！」旁迸两颗小星；纪念票小签同时轻跳一下
  const REMIND = [2.9, 5.3, 7.7];
  const pulse = (d: number, dur: number) => REMIND.reduce((acc, t0) => {
    const u = (t - t0 - d) / dur;
    return acc + (u > 0 && u < 1 ? Math.sin(Math.PI * u) : 0);
  }, 0);
  const sweepU = REMIND.map((t0) => (t - t0 + 0.05) / 0.8).find((u) => u > 0 && u < 1) ?? -1;
  return (
    <AbsoluteFill style={{background: G}}>
      <div style={{position: 'absolute', left: 36, top: 34, width: W - 72, height: CH - 68, borderRadius: 34, background: `repeating-linear-gradient(-45deg, ${G} 0 26px, ${PAPER} 26px 42px, #c6dc8e 42px 68px, ${PAPER} 68px 84px)`, boxShadow: '0 10px 30px rgba(40,70,5,.25)'}}>
        <div style={{position: 'absolute', inset: 22, borderRadius: 18, background: PAPER}} />
      </div>
      {/* 联动活动：放进信封纸面、压在大字左上方（用户：联动活动那个胶囊太靠上了；原来贴着屏幕上沿） */}
      <div style={{position: 'absolute', left: 124, top: 140, opacity: ramp(t, 0.05, 0.12), transform: `rotate(${-2 + (1 - tab) * -12}deg) scale(${0.6 + 0.4 * tab})`, transformOrigin: '20% 50%', filter: 'drop-shadow(0 6px 10px rgba(60,100,8,.3))'}}>
        <div style={{background: 'linear-gradient(180deg,#9bcc12,#79aa02)', borderRadius: 999, padding: 5}}>
          <div style={{display: 'flex', alignItems: 'center', border: '2.4px dashed rgba(247,252,232,.75)', borderRadius: 999, padding: '6px 28px 7px 7px', gap: 14}}>
            <span style={{width: 44, height: 44, borderRadius: 99, background: CREAM, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Leaf px={28} /></span>
            <span style={{fontSize: 31, color: CREAM, letterSpacing: '.14em'}}>联动活动</span>
            <span style={{width: 2.4, height: 26, background: 'rgba(247,252,232,.5)'}} />
            <span style={{fontSize: 17, color: CREAM, letterSpacing: '.26em', opacity: 0.8}}>COLLAB</span>
          </div>
        </div>
      </div>
      {/* 左栏 */}
      <Sticker text="联动同人文活动" size={176} t={t} a={-10} step={0.06} style={{position: 'absolute', left: 120, top: 260, transform: ripT(t, ripP, 560, 354)}} />
      <div style={{position: 'absolute', left: 132, top: 482, width: 780}}>          {/* 批注：两行稍微下移，让上（到大字）下（到搜索框）间距差不多 */}
        <div style={{height: 88, display: 'flex', alignItems: 'center', paddingLeft: 4, ...rule(0), fontSize: 38, color: MUTED, whiteSpace: 'nowrap', transform: ripT(t, ripP, 500, 470)}}>{AL ? '本届主题「驿路行笺」' : '创刊第四年的文字同人创作与作者扶持企划'}</div>
        <div style={{height: 88, display: 'flex', alignItems: 'center', paddingLeft: 4, ...rule(0), fontSize: 44, color: DARK, whiteSpace: 'nowrap', transform: ripT(t, ripP, 500, 560)}}>{AL ? '主专栏已发布·共 21 篇' : '10月27日全天 · B站专栏陆续发布'}</div>
      </div>
      <div style={{position: 'absolute', left: 132, top: 724, transform: ripT(t, ripP, 560, 784)}}>
        <SearchPill w={860} h={116} t={t} press={3.25} prefix={<Img src={img('bili.png')} style={{height: 46}} />} kw={<Typed text="联动同人文社团" t={t} a={2.25} cps={6} size={54} />} />
      </div>
      {/* 右栏：纪念票 */}
      <div style={{position: 'absolute', left: 1188, top: 274, width: 612, opacity: ramp(t, 0.2, 0.2), transform: `translate(${(1 - tk) * 520}px, ${(1 - tk) * -60}px) rotate(${2 + (1 - tk) * 14}deg) ${ripT(t, ripP, 1490, 330)}`, transformOrigin: '50% 50%'}}>
        <div style={{position: 'relative', transform: `perspective(1200px) rotateY(${Math.sin(Math.PI * sheenU) * -7}deg)`}}>
          <Img src={img('ticket.png')} style={{width: 612, display: 'block', filter: 'drop-shadow(0 8px 14px rgba(70,110,10,.26))'}} />
          <div style={{position: 'absolute', inset: 0, WebkitMaskImage: `url(${img('ticket.png')})`, WebkitMaskSize: '100% 100%', background: `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-20, 120, sheenU) - 14}%, rgba(255,255,255,.55) ${lerp(-20, 120, sheenU)}%, rgba(255,255,255,0) ${lerp(-20, 120, sheenU) + 14}%)`, opacity: Math.sin(Math.PI * sheenU)}} />
        </div>
        <span style={{position: 'absolute', left: '50%', bottom: -22, transform: `translateX(-50%) scale(${(0.6 + 0.4 * spring(t, 0.7, 2.2, 0.6)) * (1 + 0.1 * pulse(0.3, 0.4))}) translateY(${-5 * pulse(0.3, 0.4)}px)`, opacity: ramp(t, 0.7, 0.15), background: G, color: CREAM, fontSize: 25, padding: '6px 20px 8px', borderRadius: 999, whiteSpace: 'nowrap', letterSpacing: '.08em'}}>{AL ? '妲文纪念票' : '专属纪念票'}</span>
      </div>
      {/* 邮戳 + 注销线 */}
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}>
        <defs>
          <InkFilter id="inkW" cut={2.6} seed={7} />
          <InkFilter id="inkP" cut={2.05} seed={8} />
        </defs>
        <g filter="url(#inkW)" transform={`translate(${PMX - 100} ${PMY}) rotate(-12)`} opacity={0.9 * pm.o}>
          {wv.map((d, i) => (
            <path key={i} d={d} fill="none" stroke="#6f9d0c" strokeWidth={3.6 - i * 0.5} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - clamp01(draw * 1.15 - i * 0.05)} />
          ))}
        </g>
        <g filter="url(#inkP)" opacity={0.92 * pm.o} transform={`translate(${PMX} ${PMY}) scale(${0.9 * pm.s}) rotate(-12)`} dangerouslySetInnerHTML={{__html: parts.pm_dw}} />
      </svg>
      {/* 报关单 */}
      <div style={{position: 'absolute', left: 1090, top: 592, width: 730, transform: ripT(t, ripP, 1450, 684)}}>
        <svg width={730} height={100} style={{position: 'absolute', left: 0, top: -20, overflow: 'visible', zIndex: 2, pointerEvents: 'none'}}>
          {[[448, 14, 11, 0.42], [474, 44, 7, 0.5]].map(([x, y, r, d], i) => {
            const k = pulse(d, 0.5);
            return k > 0.01 ? <Spark key={i} x={x} y={y} r={r * k} col={i ? CREAM : '#ffe57a'} rot={45 * k} o={k} /> : null;
          })}
        </svg>
        <div style={{background: '#fff', border: `3px solid ${G}`, borderRadius: 12, overflow: 'hidden', boxShadow: '0 10px 22px rgba(70,110,10,.14)'}}>
          <div style={{position: 'relative', height: 82, background: G, color: CREAM, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 26px', fontSize: 37, letterSpacing: '.02em'}}>
            <span style={{display: 'flex'}}>
              {Array.from(head).map((ch, i) => {
                const b = pulse(i * 0.045, 0.42);
                return <span key={i} style={{display: 'inline-block', transform: `translateY(${-7 * b}px) scale(${1 + 0.08 * b})`, color: mixHex(CREAM, '#ffe57a', clamp01(b * 1.4))}}>{ch}</span>;
              })}
            </span>
            <Img src={img('cnf_w.png')} style={{height: 36}} />
            {sweepU >= 0 ? <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', background: `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-20, 120, sweepU) - 12}%, rgba(255,255,255,.32) ${lerp(-20, 120, sweepU)}%, rgba(255,255,255,0) ${lerp(-20, 120, sweepU) + 12}%)`}} /> : null}
          </div>
          {rows.map((r, i) => {
            const ta = 1.5 + i * 0.36, chk = ramp(t, ta, 0.35, E_SOFT), ic = spring(t, ta + 0.2, 2.2, 0.55);
            return (
              <div key={i} style={{height: 82, display: 'flex', alignItems: 'center', gap: 12, padding: '0 22px', borderTop: i ? `2.4px dashed ${LINE}` : undefined}}>
                <svg width={38} height={38} viewBox="0 0 13 13" style={{flex: 'none'}}>
                  <rect x=".8" y=".8" width="11.4" height="11.4" rx="2.4" fill="#fff" stroke={G} strokeWidth={1.4} />
                  <path d="M3.4 6.8 L5.6 9 L9.8 4.2" fill="none" stroke={G} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - chk} />
                </svg>
                <span style={{fontSize: 26, color: MID, background: L2, borderRadius: 8, padding: '3px 12px 5px', flex: 'none'}}>{r.who}</span>
                <span style={{fontSize: 29, color: '#7b9a3a', whiteSpace: 'nowrap'}}>{r.act}</span>
                <svg width={28} height={28} viewBox="0 0 24 24" style={{flex: 'none'}} dangerouslySetInnerHTML={{__html: parts.arrow}} />
                <span style={{marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8}}>
                  <svg width={44} height={44} viewBox="0 0 24 24" style={{flex: 'none', transform: `scale(${ic})`}} dangerouslySetInnerHTML={{__html: (parts.icons as Record<string, {fill: string; line: string}>)[r.ic].fill + (parts.icons as Record<string, {fill: string; line: string}>)[r.ic].line}} />
                  <span style={{fontSize: 33, color: '#6fa300', whiteSpace: 'nowrap'}}>{r.get}</span>
                </span>
              </div>
            );
          })}
        </div>
        {AL ? <div style={{marginTop: 18, paddingLeft: 6, fontSize: 27, color: MUTED, whiteSpace: 'nowrap', opacity: ramp(t, 2.3, 0.3)}}>抽奖动态在「联动同人文社团」主页·11月5日开奖</div> : null}
      </div>
    </AbsoluteFill>
  );
};

// ---- 转场 ------------------------------------------------------------------------------------------------------
// 叶尖擦屏（大屏 v2 用户认可的那种又快又薄的擦法）：最前一道深绿细带、一道浅绿细带，后面跟着下一屏；边缘是一排叶尖
function leafEdge(n: [number, number], s: number, tw = 128, th = 50) {
  const m = [-n[1], n[0]], L = 2600, P = (a: number, u: number) => `${(a * n[0] + u * m[0]).toFixed(1)},${(a * n[1] + u * m[1]).toFixed(1)}`;
  let d = `M${P(s - 6000, -L)} L${P(s, -L)}`;
  for (let u = -L; u < L; u += tw)
    d += ` C${P(s + th * 0.72, u + tw * 0.04)} ${P(s + th * 0.96, u + tw * 0.34)} ${P(s + th, u + tw / 2)} C${P(s + th * 0.96, u + tw * 0.66)} ${P(s + th * 0.72, u + tw * 0.96)} ${P(s, u + tw)}`;
  return d + ` L${P(s - 6000, L)} Z`;
}
const Wipe: React.FC<{p: number; dir: [number, number]; children: React.ReactNode}> = ({p, dir, children}) => {
  const l = Math.hypot(dir[0], dir[1]), n: [number, number] = [dir[0] / l, dir[1] / l];
  const proj = [[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => x * n[0] + y * n[1]);
  const s = lerp(Math.min(...proj) - 160, Math.max(...proj) + 10, E_WIPE(p));
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: G0, clipPath: `path('${leafEdge(n, s + 46)}')`}} />
      <div style={{position: 'absolute', inset: 0, background: LIGHT, clipPath: `path('${leafEdge(n, s + 22)}')`}} />
      <div style={{position: 'absolute', inset: 0, clipPath: `path('${leafEdge(n, s)}')`}}>{children}</div>
    </>
  );
};
// 信封滑入：整封信从下面斜着滑上来、落定（遮挡接）
const Rise: React.FC<{p: number; children: React.ReactNode}> = ({p, children}) => {
  const e = Easing.bezier(0.3, 0.9, 0.3, 1)(p);
  return <div style={{position: 'absolute', inset: 0, transform: `translateY(${(1 - e) * 1160}px) rotate(${(1 - e) * 6}deg)`, transformOrigin: '30% 100%', filter: p < 1 ? 'drop-shadow(0 -14px 30px rgba(40,70,5,.3))' : undefined}}>{children}</div>;
};
// 邮戳圆洞：从邮戳中心开一个圆洞，下一屏（第一屏）在洞里，洞边深绿、浅绿两道环 + 一圈虚线涟漪（同物接：邮戳的圆）
const Iris: React.FC<{p: number; cx?: number; cy?: number; children: React.ReactNode}> = ({p, cx: PMX = PMX0, cy: PMY = PMY0, children}) => {
  const Rmax = Math.max(...[[0, 0], [W, 0], [0, H], [W, H]].map(([x, y]) => Math.hypot(x - PMX, y - PMY))) + 90;
  const r = Rmax * Easing.bezier(0.55, 0, 0.3, 1)(p);
  return (
    <>
      <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
        <circle cx={PMX} cy={PMY} r={r + 70 + 60 * p} fill="none" stroke={G} strokeWidth={3} strokeDasharray="10 12" opacity={0.6 * (1 - p)} />
        <circle cx={PMX} cy={PMY} r={r + 34} fill="none" stroke={G0} strokeWidth={22} />
        <circle cx={PMX} cy={PMY} r={r + 12} fill="none" stroke={LIGHT} strokeWidth={22} />
      </svg>
      <div style={{position: 'absolute', inset: 0, clipPath: `circle(${r}px at ${PMX}px ${PMY}px)`}}>{children}</div>
    </>
  );
};

const S5: React.FC<{t: number; T: number}> = ({t, T}) => <CreditsScreen t={t} T={T} city={CITY} />;
const S6: React.FC<{t: number; T: number}> = ({t, T}) => <KVScreen t={t} T={T} />;
const S7: React.FC<{t: number; T: number}> = () => <DPScreen startFrame={Math.round(((SEGS.find((s) => s.c === 6)?.t0 ?? 0) - 0.5) * FPS)} />;          // 大屏视频从转场开始那一刻起播
const S8: React.FC<{t: number; T: number}> = ({t, T}) => <TTScreen t={t} T={T} />;
const S9: React.FC<{t: number; T: number}> = ({t, T}) => <WelcomeScreen t={t} T={T} city={CITY} />;
const S10: React.FC<{t: number; T: number}> = ({t, T}) => <HuashenScreen t={t} T={T} />;
const S11: React.FC<{t: number; T: number}> = ({t, T}) => <PVScreen t={t} T={T} />;
const S12: React.FC<{t: number; T: number}> = ({t, T}) => <RecapWall t={t} T={T} />;
const S13: React.FC<{t: number; T: number}> = ({t, T}) => <RecapVideo t={t} T={T} />;
const SCREEN_C = [S1, S2, S3, S4, S5, S6, S7, S8, S9, S10, S11, S12, S13, DawenRoute, DawenBook, DawenNames, DawenToc, FilmOut, DawenPick0, DawenPick1, DawenPick2];
const LEAD = [0.45, 0.35, 0.6, 0, 0.4, 0.0, 0, 0.1, 0.3, 0.45, 0.45, 0.3, 0.45, 0.4, 0.4, 0.4, 0.4, 0.45, 0.4, 0.4, 0.4];          // 主视觉 LEAD 0：转场在 7.81 秒交接，转场结束（8.8 秒）时主视觉 t≈0.8，网点在 0.9 接手          // 下一屏的元素跟着擦屏 / 圆洞一起进来，转场中不留空屏（第四屏的字印在信封上，跟着信一起滑进来）
const Screen: React.FC<{i: number; T: number}> = ({i, T}) => {
  const sg = SEGS[i], C = SCREEN_C[sg.c];
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <C t={segT(T, sg) + LEAD[sg.c]} T={T} />
    </AbsoluteFill>
  );
};
const WIPE_DIR: Record<string, [number, number]> = {wipeA: [1, -0.62], wipeB: [-1, 0.18], wipeC: [0.4, 1], wipeD: [-0.45, -1], wipeE: [1, 0.3], wipeF: [0.85, 0.7]};

export const Carousel: React.FC<{city?: string}> = ({city}) => {
  configure(city);
  const T = useCurrentFrame() / FPS, N = SEGS.length;
  let body: React.ReactNode = null;
  const k = TRANS.findIndex((tr) => {
    const u = wrapd(T - tr.a);
    return u >= 0 && u < tr.d;
  });
  if (k >= 0) {
    const j = (k + 1) % N, p = clamp01(wrapd(T - TRANS[k].a) / TRANS[k].d), inc = <Screen i={j} T={T} />, ic = city ? creditsIris(city) : null;
    body = TRANS[k].kind === 'zoomdots' ? (
      <>
        {p < ZOOM_SPLIT ? <AbsoluteFill style={zoomInStyle(p)}><Screen i={k} T={T} /></AbsoluteFill>
          : <AbsoluteFill style={{transformOrigin: '1150px 470px', transform: `scale(${zoomPull(p)})`}}>{inc}</AbsoluteFill>}          {/* 后段：主视觉所有图层一起往后拉（不只拉背景） */}
        <ZoomDots p={p} />
      </>
    ) : TRANS[k].kind === 'dots' ? (
      <>
        {p < 0.5 ? <Screen i={k} T={T} /> : inc}
        <DotsWipe p={p} />
      </>
    ) : (
      <>
        <Screen i={k} T={T} />
        {(() => {
          const kd = TRANS[k].kind;
          if (WIPE_DIR[kd]) return <Wipe p={p} dir={WIPE_DIR[kd]}>{inc}</Wipe>;          // 叶尖擦屏（妲文 → 致谢从上往下，大屏 → 主视觉从下往上）
          if (kd === 'rise') return <Rise p={p}>{inc}</Rise>;
          if (kd === 'irisCR' && ic) return <Iris p={p} cx={ic.x} cy={ic.y}>{inc}</Iris>;          // 致谢 → 大屏：从城市邮戳中心开圆洞
          return <Iris p={p}>{inc}</Iris>;
        })()}
      </>
    );
  } else body = <Screen i={segAt(T)} T={T} />;
  return (
    <AbsoluteFill style={{background: BG, ...FY, color: DARK}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: W, height: H, overflow: 'hidden'}}>{body}</div>          {/* 满屏待机画面要用到 1080；信息页的底部 76 被底部条盖住 */}
      {AL ? <LiveToast T={T} times={TOASTA} /> : null}
      <Rail T={T} />
    </AbsoluteFill>
  );
};
