// 动效工具：关键帧插值、拆解里测出的缓动曲线（参数出处见 01_拆解）
import {Easing, interpolate} from 'remotion';

export type EaseFn = (t: number) => number;

export const bez = (x1: number, y1: number, x2: number, y2: number): EaseFn => Easing.bezier(x1, y1, x2, y2);

// 拆解里反复出现的几条曲线
export const EASE = {
  /** 入场：强缓出、长拖尾、不回弹（A-03 拟合 easeOutExpo） */
  outExpo: bez(0.16, 1, 0.3, 1),
  /** 出场：纯加速（D 离场 0.69,0,1.01,0.74 的近似） */
  inAccel: bez(0.69, 0, 1, 0.74),
  /** 擦屏：快速缓入缓出（A-02 进） */
  wipeIn: bez(0.13, 0, 0.95, 1),
  /** 擦屏退场（A-02 退） */
  wipeOut: bez(0.2, 0, 0.63, 0.91),
  /** 位移：H5 常用（D-15） */
  move: bez(0.3, 0, 0.3, 1),
  /** 起跳：对称缓入缓出（A-01） */
  jump: bez(0.26, 0, 0.72, 1),
  /** 重力下坠（A-04 旧照片） */
  fall: bez(0.6, 0.02, 0.84, 0.14),
  /** 待机往返（D-08） */
  idle: bez(0.33, 0, 0.67, 1),
  linear: (t: number) => t,
  sineInOut: (t: number) => -(Math.cos(Math.PI * t) - 1) / 2,
};

/** 多段关键帧：frames 递增，values 同长，eases 比段数少一，缺省线性 */
export const kf = (f: number, frames: number[], values: number[], eases: (EaseFn | undefined)[] = []) => {
  if (f <= frames[0]) return values[0];
  for (let i = 0; i < frames.length - 1; i++) {
    if (f <= frames[i + 1]) {
      return interpolate(f, [frames[i], frames[i + 1]], [values[i], values[i + 1]], {
        easing: eases[i] ?? EASE.linear,
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
      });
    }
  }
  return values[values.length - 1];
};

/** 0→1 的进度，带缓动 */
export const prog = (f: number, start: number, dur: number, ease: EaseFn = EASE.linear) =>
  interpolate(f, [start, start + dur], [0, 1], {easing: ease, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

/** 确定性的伪随机（同一个种子每帧结果一样） */
export const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
