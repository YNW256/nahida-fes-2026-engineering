// 换站 T1 · 重庆 → 成都（动车）。规矩和交接见 04_视觉/视觉语言/v3/延伸/transit/记录.md
//
// 来信 1 最后一帧 → 一列动车贴着镜头往右开过去（屏与导视的涂装车，Livery.Train）→ 车身挡满画面的那一拍换成线路图 →
// 车尾擦出，线路图上的车从重庆开到成都（屏与导视的 RailNet3 换站段）→ 到站留 20 帧，硬切成都站名卡。
// 线路图原来的车走的是很重的缓入缓出；这里用 Freeze 改了它的时间：车匀速，两头各 8% 加减速（交通工具的规矩）。
// 镜头仍是 RailNet3 自己的跟拍（对准最近半秒的平均位置，慢半拍）。
import React from 'react';
import {AbsoluteFill, Freeze, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {V} from '../../travel/kit';
import {program} from '../../pack/program';
import {L, SPEED, Train} from '../screen/Livery';
import {LineMap3, hopFrames} from '../screen/RailNet3';
import {LetterEnd, TransitProps, cruise} from './common';

const K = 0;                                        // program.stations 的第 0 → 1 站
const D = hopFrames(K) - 90;                        // 线路图里这段车开多少帧（RailNet3：停 40 + 开 D + 停 50）
const T_TR = 4;                                     // 车头鼻尖进画面
const T_SWAP = T_TR + Math.ceil((1920 + L) / 2 / SPEED);   // 车身挡满画面的正中换成线路图
const T_DEP = 64;                                   // 线路图上的车出发（车尾刚擦出去一大半）
const TAIL = 20;
const DM = 120;                                     // 我们这边车开多少帧（比线路图原来的 D 慢一点，整段凑到镜头表的 3.4 秒）
export const T1_FRAMES = T_DEP + DM + TAIL;

const legE = bez(.45, 0, .55, 1);
const inv = (y: number) => { let a = 0, b = 1; for (let i = 0; i < 32; i++) { const m = (a + b) / 2; if (legE(m) < y) a = m; else b = m; } return (a + b) / 2; };
/** 我们的帧 → RailNet3 换站段里的帧：出发前、到站后照常走；开车那段按匀速反算 */
const mapFrame = (f: number) => (f < T_DEP ? 40 - (T_DEP - f) : f < T_DEP + DM ? 40 + D * inv(cruise((f - T_DEP) / DM)) : 40 + D + (f - T_DEP - DM));

export const T1Rail: React.FC<TransitProps> = ({under}) => {
  const f = useCurrentFrame();
  const tip = SPEED * (f - T_TR);                   // 往右开：车头鼻尖的屏幕 x
  const trainOn = tip > 0 && tip - L < 1920;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      {f < T_SWAP
        ? <LetterEnd n={K + 1} under={under} />
        : <Freeze frame={mapFrame(f)}><LineMap3 part="hop" from={program.stations[K]} to={program.stations[K + 1]} /></Freeze>}
      {/* 把往左开的涂装车左右镜像（车头车尾对称、没有字），和站名卡出站那列车同一个方向 */}
      {trainOn && <AbsoluteFill style={{transform: 'scaleX(-1)'}}><Train x={1920 - tip} id="t1-tr" /></AbsoluteFill>}
    </AbsoluteFill>
  );
};
