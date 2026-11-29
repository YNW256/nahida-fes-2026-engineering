// 屏与导视 · 第 3 项：LED 点阵屏。参考出处和取舍见 04_视觉/视觉语言/v3/延伸/屏/记录.md
//
// 版式照火车站候车厅的点阵大屏（济南站、上海站）和重庆轨道 10 号线车头的快速车点阵牌：
//   字是固定格子的点阵字：用本机装的 Fusion Pixel 12px（开源像素字体，OFL），一个字体像素对一颗灯（点对点）：
//   汉字 12 × 12，字母数字半角 6 × 12；大字是把每个像素放大成 2 × 2 颗灯（点阵屏的倍高倍宽）。没亮的灯也看得见。
//   一栏一种灯色（济南站：车次黄、终到站绿、候车室红）；两个字的站名拉开占满三格（「北　京」）。
// 动法也照真屏：整屏从上往下刷亮；「正在检票」一秒闪一次；中文页和英文页轮流显示，换页时每行往上滚一格；
//   最下面一行通知从右往左一格一格地跑（跑马灯），不是平滑移动。
// 字体没放进 public/，靠系统已安装的字体；换机器要先装 Fusion Pixel 12px Mono zh-Hans。
import React, {useLayoutEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, useCurrentFrame} from 'remotion';
import {Ogee, V} from '../../travel/kit';

// ───────── 点阵字 ─────────
const FONT = '"Fusion Pixel 12px Mono zh-Hans"';
const PX = 12, BASE = 10;          // 字号 12px：上 10 像素在基线上、下 2 像素在基线下（ascent 1000 / 1200）
const isWide = (ch: string) => /[⺀-￿]/.test(ch) && ch !== '·';

/** 系统字体不用载入；这里只是让第一帧之前 document.fonts 就绪 */
const useFontReady = () => {
  const [handle] = useState(() => delayRender('led-font'));
  const [ready, setReady] = useState(false);
  useLayoutEffect(() => {
    document.fonts.load(`${PX}px ${FONT}`).then(() => { setReady(true); continueRender(handle); });
  }, [handle]);
  return ready;
};

type Glyph = {w: number; h: number; bits: Uint8Array};
const cache = new Map<string, Glyph>();
/** 一个字取成点阵：画在 12px 的整数格上，每个像素就是一颗灯（像素字体的轮廓都落在整像素上，所以没有灰边） */
const glyph = (ch: string): Glyph => {
  const hit = cache.get(ch);
  if (hit) return hit;
  const w = isWide(ch) ? PX : PX / 2, h = PX;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d')!;
  ctx.font = `${PX}px ${FONT}`;
  ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = '#000';
  ctx.fillText(ch, 0, BASE);
  const data = ctx.getImageData(0, 0, w, h).data;
  const bits = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) bits[i] = data[i * 4 + 3] > 127 ? 1 : 0;
  const g = {w, h, bits};
  cache.set(ch, g);
  return g;
};

/** 一行字的点阵宽度（点） */
export const dotWidth = (s: string, k = 1) => [...s].reduce((a, ch) => a + (isWide(ch) ? PX : PX / 2) * k, 0);

// ───────── 帧缓冲：每格 0 = 灭，1/2 = 两种灯色 ─────────
export type Buf = {cols: number; rows: number; px: Uint8Array};
export const newBuf = (cols: number, rows: number): Buf => ({cols, rows, px: new Uint8Array(cols * rows)});
/** 把一行字画进缓冲。k = 放大倍数（每个像素画成 k × k 颗灯）；clip = 只在这个矩形（点）里显示（跑马灯、换页滚动用） */
const put = (b: Buf, s: string, x: number, y: number, color: number, k = 1, clip?: [number, number, number, number]) => {
  let cx = x;
  for (const ch of s) {
    const g = glyph(ch);
    if (ch !== ' ' && ch !== '　') {
      for (let j = 0; j < g.h; j++) for (let i = 0; i < g.w; i++) {
        if (!g.bits[j * g.w + i]) continue;
        for (let dy = 0; dy < k; dy++) for (let dx = 0; dx < k; dx++) {
          const X = cx + i * k + dx, Y = y + j * k + dy;
          if (X < 0 || Y < 0 || X >= b.cols || Y >= b.rows) continue;
          if (clip && (X < clip[0] || Y < clip[1] || X >= clip[0] + clip[2] || Y >= clip[1] + clip[3])) continue;
          b.px[Y * b.cols + X] = color;
        }
      }
    }
    cx += g.w * k;
  }
};

/** 两个字的站名拉开占满三格（候车厅大屏的排法） */
const spread = (s: string) => ([...s].length === 2 ? `${[...s][0]}　${[...s][1]}` : s);

// ───────── 画点 ─────────
/** rc / rh：每种灯色的灯芯、光晕半径（点距的几倍），不给就是 .38 / .62 */
export type LedPal = {panel: string; off: string; on: string[]; halo: string[]; rc?: number[]; rh?: number[]};
export const LED_GREEN: LedPal = {panel: V.g, off: 'rgba(60,96,2,.30)', on: ['', V.cream, V.mid], halo: ['', 'rgba(247,252,232,.30)', 'rgba(201,222,147,.30)']};
/** 墨绿底板（全片点阵屏统一用这一套，10-25 报站屏定的）：底板不和主绿的天同色，灯芯奶白（1 = 亮、2 = 暗一档） */
export const LED_DEEP: LedPal = {panel: V.deep, off: 'rgba(30,58,0,.34)', on: ['', V.cream, V.mid], halo: ['', 'rgba(247,252,232,.30)', 'rgba(201,222,147,.26)']};

/** 用 canvas 把缓冲画成一颗颗灯：没亮的是暗点，亮的先垫一圈淡光晕再画灯芯 */
export const Dots: React.FC<{b: Buf; pitch: number; pal: LedPal}> = ({b, pitch, pal}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const W = b.cols * pitch, H = b.rows * pitch;
  useLayoutEffect(() => {
    const ctx = ref.current!.getContext('2d')!;
    ctx.clearRect(0, 0, W, H);
    const dot = (color: string, r: number, pick: (v: number) => boolean) => {
      ctx.fillStyle = color;
      ctx.beginPath();
      for (let y = 0; y < b.rows; y++) for (let x = 0; x < b.cols; x++) {
        if (!pick(b.px[y * b.cols + x])) continue;
        const cx = (x + .5) * pitch, cy = (y + .5) * pitch;
        ctx.moveTo(cx + r, cy); ctx.arc(cx, cy, r, 0, Math.PI * 2);
      }
      ctx.fill();
    };
    dot(pal.off, pitch * .3, (v) => v === 0);
    for (let c = 1; c < pal.on.length; c++) dot(pal.halo[c], pitch * (pal.rh?.[c] ?? .62), (v) => v === c);
    for (let c = 1; c < pal.on.length; c++) dot(pal.on[c], pitch * (pal.rc?.[c] ?? .38), (v) => v === c);
  });
  return <canvas ref={ref} width={W} height={H} style={{position: 'absolute', inset: 0}} />;
};

// ───────── 候车厅大屏 ─────────
const COLS = 240, ROWS = 124;
const P = 7;                         // 点距 7 px，整屏 1680 × 868
const ROW_Y = [4, 24, 40, 56, 72, 88];          // 表头 + 五行（点），每行 12 点、行距 4 点
const TICKER_Y = 108;
const COLX = [4, 36, 100, 140, 186];          // 车次 / 终到站（英文 CHONGQING 要 54 点）/ 开点 / 检票口 / 状态（正在检票 48 点）
const HEAD_CN = ['车次', '终到站', '开点', '检票口', '状态'];
const HEAD_EN = ['TRAIN', 'TO', 'DEP', 'GATE', 'STATUS'];
const TRAINS = [
  ['NH01', '重庆', 'CHONGQING', '19:03', '1A'],
  ['NH02', '成都', 'CHENGDU', '19:22', '2B'],
  ['NH03', '北京', 'BEIJING', '19:37', '3A'],
  ['NH04', '上海', 'SHANGHAI', '19:51', '4B'],
  ['NH05', '黄山', 'HUANGSHAN', '20:09', '5A'],
];
const TICKER = '旅客们请注意：开往重庆方向的 NH01 次列车开始检票了，请到 1A 检票口检票上车。　　　Attention please: train NH01 to CHONGQING is now boarding at gate 1A.　　　';

export const LED_FRAMES = 480;
const T_EN = 228, T_CN = 408;        // 换英文页、换回中文页

/** 一页的内容（lang = 'cn' | 'en'）画进缓冲；dy = 换页滚动时这一页往上挪了几点 */
const page = (b: Buf, lang: 'cn' | 'en', dy: number, f: number) => {
  const head = lang === 'cn' ? HEAD_CN : HEAD_EN;
  head.forEach((h, i) => put(b, h, COLX[i], ROW_Y[0] + dy, 2, 1, [0, ROW_Y[0], COLS, 12]));
  TRAINS.forEach((t, r) => {
    const y = ROW_Y[r + 1], clip: [number, number, number, number] = [0, y, COLS, 12];
    const blink = r === 0 && Math.floor(f / 30) % 2 === 1;
    const status = r === 0 ? (lang === 'cn' ? '正在检票' : 'BOARDING') : (lang === 'cn' ? '候车' : 'WAITING');
    put(b, t[0], COLX[0], y + dy, 1, 1, clip);
    put(b, lang === 'cn' ? spread(t[1]) : t[2], COLX[1], y + dy, 1, 1, clip);
    put(b, t[3], COLX[2], y + dy, 1, 1, clip);
    put(b, t[4], COLX[3] + 12, y + dy, 1, 1, clip);
    if (!blink) put(b, status, COLX[4], y + dy, r === 0 ? 1 : 2, 1, clip);
  });
};

export const LedBoard: React.FC<{still?: 'cn' | 'en'}> = ({still}) => {
  const f = useCurrentFrame();
  const ready = useFontReady();
  const b = useMemo(() => {
    const buf = newBuf(COLS, ROWS);
    if (!ready) return buf;
    // 换页：旧页往上滚出、新页从下面滚进，每帧一格，13 帧滚完
    const roll = (t: number) => Math.max(0, Math.min(13, f - t));
    if (still) page(buf, still, 0, f);
    else if (f < T_EN) page(buf, 'cn', 0, f);
    else if (f < T_EN + 13) { page(buf, 'cn', -roll(T_EN), f); page(buf, 'en', 13 - roll(T_EN), f); }
    else if (f < T_CN) page(buf, 'en', 0, f);
    else if (f < T_CN + 13) { page(buf, 'en', -roll(T_CN), f); page(buf, 'cn', 13 - roll(T_CN), f); }
    else page(buf, 'cn', 0, f);
    // 跑马灯：每 2 帧往左走一格
    const tw = dotWidth(TICKER);
    const off = still ? 120 : Math.floor(f / 2) % tw;
    for (let k = -1; k < 2; k++) put(buf, TICKER, COLS - off + k * tw - 60, TICKER_Y, 2, 1, [0, TICKER_Y, COLS, 12]);
    // 开屏：从上往下刷亮（每帧 6 行）
    if (!still) { const lit = f * 6; if (lit < ROWS) buf.px.fill(0, lit * COLS); }
    return buf;
  }, [f, ready, still]);
  const pw = COLS * P, ph = ROWS * P;
  const x0 = (1920 - pw) / 2, y0 = (1080 - ph) / 2;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      <Ogee w={1920} h={1080} ground={V.cream} line={V.crd} id="led-field" />
      <div style={{position: 'absolute', left: x0 - 12, top: y0 - 6, width: pw + 24, height: ph + 24, background: V.shadow, borderRadius: 18}} />
      <div style={{position: 'absolute', left: x0 - 6, top: y0 - 12, width: pw + 24, height: ph + 24, background: LED_GREEN.panel, borderRadius: 18}} />
      <div style={{position: 'absolute', left: x0 + 6, top: y0, width: pw, height: ph}}>
        <Dots b={b} pitch={P} pal={LED_GREEN} />
        {/* 表头下、跑马灯上各一道分隔线（印在面板上的细线） */}
        <div style={{position: 'absolute', left: 0, right: 0, top: (ROW_Y[0] + 14) * P, height: 3, background: V.mid, opacity: .5}} />
        <div style={{position: 'absolute', left: 0, right: 0, top: (TICKER_Y - 4) * P, height: 3, background: V.mid, opacity: .5}} />
      </div>
    </AbsoluteFill>
  );
};

// ───────── 报幕用的大字点阵屏：上一行小字、中间放大两倍的大字、下面一行跑署名 ─────────
const BP = 10;                       // 点距
const BC = 168, BR = 72;             // 1680 × 720 px
export const LedTitle: React.FC<{label?: string; title?: string; credits?: string}> = ({
  label = '下一个节目 NEXT', title = '虚空终端', credits = '动画　制作：单品作者L、单品作者C、大合唱协力、单品作者E、作者、单品作者F、评审组同伴　　　',
}) => {
  const f = useCurrentFrame();
  const ready = useFontReady();
  const b = useMemo(() => {
    const buf = newBuf(BC, BR);
    if (!ready) return buf;
    put(buf, label, 6, 5, 2);
    put(buf, title, Math.round((BC - dotWidth(title, 2)) / 2), 24, 1, 2);
    const tw = dotWidth(credits);
    const off = Math.floor(f / 3) % tw + 30;
    for (let k = -1; k < 2; k++) put(buf, credits, BC - off + k * tw, 56, 2, 1, [0, 56, BC, 12]);
    return buf;
  }, [f, ready, label, title, credits]);
  const pw = BC * BP, ph = BR * BP;
  const x0 = (1920 - pw) / 2, y0 = (1080 - ph) / 2;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      <Ogee w={1920} h={1080} ground={V.cream} line={V.crd} id="ledt-field" />
      <div style={{position: 'absolute', left: x0 - 12, top: y0 - 6, width: pw + 24, height: ph + 24, background: V.shadow, borderRadius: 18}} />
      <div style={{position: 'absolute', left: x0 - 6, top: y0 - 12, width: pw + 24, height: ph + 24, background: LED_GREEN.panel, borderRadius: 18}} />
      <div style={{position: 'absolute', left: x0 + 6, top: y0, width: pw, height: ph}}><Dots b={b} pitch={BP} pal={LED_GREEN} /></div>
    </AbsoluteFill>
  );
};
