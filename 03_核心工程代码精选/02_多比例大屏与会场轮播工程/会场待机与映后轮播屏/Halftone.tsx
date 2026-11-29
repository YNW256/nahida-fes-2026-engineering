// 逐帧画的半调网点（canvas）：用户 10-23："主视觉图的背景波点风格如果能动起来的话会不会更帅？"
// 网格同用户主视觉宣发图（30° 方格，成片里间距 12.65 px）；每个点的大小 = 覆盖率 cov(x, y)（宣发图量出来的，或者函数），再乘上动效（入场、波纹、流动）。
// 点的颜色：给 fill 颜色就是实色；给 img（原画背景）就是用 source-in 让点里透出原画——和宣发图一样，网点就是背景本身。
import React, {useLayoutEffect, useRef, useState} from 'react';
import {delayRender, continueRender, staticFile} from 'remotion';

// 四叶印：素材库 03平面素材/四叶印/四叶印（宽瓣，矢量）.svg 原样（69.638 × 69.636，镂空用 evenodd）。用户 10-23："四叶印需要使用比较规范的矢量素材哦……不要随便画啦"
export const SEAL_D = 'M69.638,0.681C69.452,15.065 66.872,30.095 59.475,35.067C66.772,40.186 69.054,55.251 68.955,69.636C54.571,69.45 39.542,66.869 34.569,59.472C29.451,66.769 14.385,69.051 0,68.953C0.187,54.568 2.77,39.541 10.167,34.569C2.87,29.45 0.588,14.385 0.686,0C15.07,0.186 30.1,2.767 35.072,10.164C40.191,2.867 55.253,0.581 69.638,0.681ZM34.207,44.539C34.556,43.672 34.902,43.658 35.224,44.507C36.355,47.492 39.424,54.535 44.074,57.305C52.082,62.076 60.415,60.92 60.415,60.92C60.415,60.92 61.737,52.611 57.125,44.51C54.414,39.746 47.289,36.522 44.393,35.371C43.615,35.061 43.609,34.754 44.379,34.465C47.282,33.378 54.498,30.29 57.311,25.57C62.082,17.561 60.925,9.228 60.925,9.228C60.925,9.228 52.617,7.906 44.515,12.518C39.812,15.195 36.607,22.171 35.417,25.133C35.077,25.978 34.738,25.979 34.419,25.136C33.291,22.158 30.223,15.104 25.567,12.33C17.559,7.559 9.226,8.716 9.226,8.716C9.226,8.716 7.904,17.024 12.516,25.126C15.159,29.769 21.995,32.949 25.021,34.174C25.933,34.543 25.912,34.92 24.968,35.282C21.899,36.458 15.053,39.497 12.331,44.066C7.56,52.075 8.716,60.408 8.716,60.408C8.716,60.408 17.025,61.729 25.126,57.118C29.808,54.452 33.005,47.524 34.207,44.539Z', SEAL_W = 69.638;
// 以 (x, y) 为中心、宽 w、转 a 弧度的四叶印加进 path
export function addSeal(path: Path2D, x: number, y: number, w: number, a: number) {
  const k = w / SEAL_W, c = Math.cos(a) * k, s_ = Math.sin(a) * k, o = SEAL_W / 2;
  path.addPath(new Path2D(SEAL_D), new DOMMatrix([c, s_, -s_, c, x - (c * o - s_ * o), y - (s_ * o + c * o)]));
}

export type CovFn = (x: number, y: number) => number;
type Props = {
  w?: number; h?: number; pitch: number; theta: number; ou?: number; ov?: number;
  drift?: [number, number];          // 网格沿自身两个方向平移多少（px）；点的大小仍按所在位置的覆盖率算，看起来是网点在密度场里流动
  cov: CovFn; mod?: (x: number, y: number) => number;          // mod：动效系数（入场、波纹）
  fill?: string; imgSrc?: string; covSrc?: string;          // covSrc：覆盖率灰度图（任意尺寸，拉满画布）
  maxR?: number;          // 点最大半径（相对间距）：0.64 留宣发图那种白色四角星缝；≥ 0.71 就连成实心
  preload?: string[];          // 另外要用到的图（post 里 covFromImage 读的）
  post?: (c: number, x: number, y: number) => number;          // 覆盖率后处理（彩蛋：藏字）
  seal?: (i: number, j: number, c: number, x: number, y: number) => number | null;          // 返回角度（弧度）= 这颗点画成四叶印
  style?: React.CSSProperties;
};

export const cache: Record<string, HTMLImageElement> = {};
export function useImages(srcs: string[]) {
  const [ready, setReady] = useState(() => srcs.every((s) => cache[s]?.complete));
  const [hd] = useState(() => (ready ? null : delayRender('halftone images')));
  useLayoutEffect(() => {
    if (ready) return;
    let n = 0;
    srcs.forEach((s) => {
      const im = cache[s] || (cache[s] = new Image());
      const done = () => { n += 1; if (n === srcs.length) { setReady(true); if (hd !== null) continueRender(hd); } };
      if (im.complete && im.naturalWidth) done(); else { im.addEventListener('load', done, {once: true}); im.addEventListener('error', done, {once: true}); if (!im.src) im.src = s; }          // 多个组件同时等同一张图：用 addEventListener，别互相覆盖 onload
    });
  }, []);          // eslint-disable-line
  return ready;
}
const covData: Record<string, {d: Uint8ClampedArray; w: number; h: number}> = {};
export function covFromImage(src: string, W: number, H: number): CovFn {
  const c = covData[src];
  if (!c) {
    const im = cache[src]; if (!im) return () => 0;
    const cv = document.createElement('canvas'); cv.width = im.naturalWidth; cv.height = im.naturalHeight;
    const g = cv.getContext('2d')!; g.drawImage(im, 0, 0); covData[src] = {d: g.getImageData(0, 0, cv.width, cv.height).data, w: cv.width, h: cv.height};
    return covFromImage(src, W, H);
  }
  return (x, y) => {
    const u = Math.min(c.w - 1, Math.max(0, Math.round((x / W) * c.w))), v = Math.min(c.h - 1, Math.max(0, Math.round((y / H) * c.h)));
    return c.d[(v * c.w + u) * 4] / 255;
  };
}

export const Halftone: React.FC<Props> = ({w = 1920, h = 1080, pitch: s, theta, ou = 0, ov = 0, drift = [0, 0], cov, mod, fill, imgSrc, covSrc, maxR = 0.64, preload = [], post, seal, style}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const srcs = [imgSrc, covSrc, ...preload].filter(Boolean).map((x) => staticFile(x as string));
  const ready = useImages(srcs);
  useLayoutEffect(() => {
    const cv = ref.current; if (!cv || !ready) return;
    const g = cv.getContext('2d')!; g.clearRect(0, 0, w, h);
    const C = covSrc ? covFromImage(staticFile(covSrc), w, h) : cov;
    const cs = Math.cos(theta), sn = Math.sin(theta), R = Math.ceil(Math.hypot(w, h) / s) + 3;
    const ux = ((drift[0] % s) + s) % s, vy = ((drift[1] % s) + s) % s;
    const k4 = Math.PI / 4;
    g.beginPath(); const seals = new Path2D();
    for (let i = -R; i <= R; i++) {
      for (let j = -R; j <= R; j++) {
        const u = (i + ou) * s + ux, v = (j + ov) * s + vy;
        const x = u * cs - v * sn, y = u * sn + v * cs;
        if (x < -s || x > w + s || y < -s || y > h + s) continue;
        let c = covSrc ? C(x, y) * (cov ? cov(x, y) : 1) : cov(x, y);
        if (mod) c *= mod(x, y);
        if (post) c = post(c, x, y);
        if (c < 0.015) continue;
        const r = c < k4 ? s * Math.sqrt(c / Math.PI) : s * (0.5 + (maxR - 0.5) * Math.min(1, (c - k4) / (0.97 - k4)));
        const sa = seal ? seal(i, j, c, x, y) : null;
        if (sa !== null) addSeal(seals, x, y, Math.max(r * 3.2, s * 1.25), sa);          // 这颗点换成规范的四叶印（比圆点大一圈，镂空的瓣要看得出）
        else { g.moveTo(x + r, y); g.arc(x, y, r, 0, Math.PI * 2); }
      }
    }
    if (imgSrc) {
      g.fillStyle = '#000'; g.fill();
      g.globalCompositeOperation = 'source-in'; g.drawImage(cache[staticFile(imgSrc)], 0, 0, w, h); g.globalCompositeOperation = 'source-over';
      g.fillStyle = '#5f9a0b'; g.fill(seals, 'evenodd');          // 四叶印用实色深一档的绿，在取色网点里认得出
    } else { g.fillStyle = fill || '#84b403'; g.fill(); g.fill(seals, 'evenodd'); }
  });
  return <canvas ref={ref} width={w} height={h} style={{position: 'absolute', left: 0, top: 0, width: w, height: h, ...style}} />;
};
