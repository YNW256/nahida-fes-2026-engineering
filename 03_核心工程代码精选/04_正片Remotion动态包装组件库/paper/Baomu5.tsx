// 检查点 5·报幕卡第五版（合成 V5-<节目 id>，480 帧）。旧的 T1（BaomuT.tsx）原样留着。
// 和 T1 的区别：
//   - 卡入场、出场带透视和纵深（Card3D.ts，统一参数），停稳后极轻地呼吸；
//   - 出票机长在背景里：售票机、热敏打印机、值机机跟着背景的慢漂镜头走，带投影；出票口上唇压票、下唇在票下；
//   - 不再推进封面、不白闪：最后 48 帧卡往左、往远处转走，最后 8 帧只剩背景（转入节目交给 transit 的转场库）；
//   - 卧铺牌挂在横杆的 S 钩上沿杆滑进来，减速时自己摆，停稳了章才落。
import React from 'react';
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {EASE, V, kf, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {TravelBack, TravelFront, TravelSpaceProps, subjectStyle} from '../bg/TravelSpace';
import {NearKind} from '../bg/near';
import {RippleSrc} from '../../travel/Security';
import {card} from './data';
import {seedOf} from './Baomu';
import {BG_OF} from './BaomuT';
import {Body5, BR_HOLE, R5, r5Of} from './Ride5';
import {KIOSK_DEF, MachineDef, PRINTER_DEF, TVM_DEF} from './Machines';
import {CheckinHall} from '../svg/CheckinHall';
import {ConcertBack, ScreenWipe} from './ConcertScene';
import {PERSP, Pose3, REST, breathe, enter3, exit3, mix3, spring, tf3} from './Card3D';
import {IN_FRAMES, InKind, ProgIn, progFrame} from '../transit/Trans';
import {Aff, PaperClip, PhotoPrint, about, angleOf, ap, clipSwing, css, inv, mul, printSize, rot, sc, scaleOf, tr} from './ClipPhoto';
import {CoverBox} from './Kinds';
import {slowCam} from '../bg/TravelSpace';
import black from './covers/prog-placeholder-black.jpg';
import {CD_D, CloudDive, diveLower} from './CloudDive';
import {HsFarView} from './HsFarView';
import {FROM_DARK, FROM_LETTER, LL_D, LetterLower, TN_D, TunnelOut} from './Openings';

/** 节目还没交的，转场的首尾帧先用占位（黑：多数节目本来就是从黑淡入、淡出到黑）。
 *  节目到了：把 <id>_first.jpg / _last.jpg / _lastlit.jpg 放进 public/v3x/prog/，再删掉这里那一行 */
export const PROG_PH: Record<string, {first: string; last: string; lit: string}> = {
  // 10-26：《MinecraftDa's travel》交了最终定稿，首尾帧放进 public/v3x/prog/pend-doudou_*.jpg，占位这行删了
};

/** 转入节目用 transit 转场库的哪一种（同一种别连着用，收卡的转出接下一张报幕卡的转入也算连着；节目第一帧是黑的别用舷窗、盖章）。
 *  检查点 6：双份月亮从屏蔽门换成盖章（10 报站屏自己开头就是车门）；单品作者D接翻牌（高铁站的翻牌信息牌），节目没交之前用占位帧 */
export const TRANS_IN: Record<string, InKind | undefined> = {
  'item-shuangfen': 'stamp', 'pend-doudou': 'flap', 'item-zuikeai': undefined, 'item-xukong': 'tear', 'item-mitang': 'stamp', 'item-huayushu': undefined,
  'item-huashenyinyou': undefined, 'item-yiqiannian': undefined, 'item-hongshi': 'flap', 'item-renshimao': 'stamp',
  'pend-senlin': undefined,                                // 10-26：森林之梦不用转场库，见 CLOUD_IN（穿云）
};

/** 第七轮（17，用户：「不知道为什么使用了一个类似飞机舷窗的转场，这是非常不合适的。封面图可以再包装一下……加边框用回形针夹在左下角」）：
 *  封面是一张回形针夹在票身左下角的照片；转入 = 镜头推进这张照片（不用转场库，照片的位置只有这里知道） */
const CLIP_IN = new Set(['item-zuikeai']);
/** 第七轮（31）：摄影展门票不用翻牌（和摄影展无关），照 17 的做法推进票左边的封面——封面中间一条 16:9 就是窗，一道光扫过、里面换成节目第一帧，推到铺满 */
const PHOTO_IN: Record<string, {local: Aff; pw: number}> = {'item-huayushu': {local: tr(0, (660 - 560 * 9 / 16) / 2), pw: 560}};
const CLIP_D = 60;                                    // 推进照片用多少帧
/** 第七轮（42，用户：从中间撕开「是不是不适合」）：卧铺车厢夜里熄灯——顶灯一排排灭掉（每灭一排闪一下），只剩牌子上一点夜灯，
 *  最后黑下去；一千年以后第一帧本来就是黑的，正好接上。牌子不走 */
const LIGHTS_OUT = new Set(['item-yiqiannian']);
const LO_D = 64;
// 第九轮（用户 42：「后面那个渐黑转场怎么感觉上是一顿一顿的？」）：原来是三排顶灯一排排灭（分档跳），看着像卡顿；改成一条平滑的渐黑
// （先慢后快、最后几帧收住），第 LO_D − 8 帧全黑
const lightsDark = (t: number) => Math.min(1, Math.max(0, bez(.42, 0, .58, 1)(Math.max(0, Math.min(1, t / (LO_D - 8))))));
/** 照片在票上的位置（票的局部坐标，索道票 1440 × 720）：外框左上 (X0, Y0)，左边伸出票边 14 px，让回形针能同时夹住照片和票 */
const CP = (() => {
  const w = 440, {h, b} = printSize(w), X0 = -14, Y0 = 404;
  const pivot = {x: 0, y: Y0 + 70};                   // 回形针夹在票的左边沿
  return {w, h, b, X0, Y0, pivot, rest: -3, arm: [X0 + b + w / 2 - pivot.x, Y0 + b + h / 2 - pivot.y] as [number, number]};
})();
/** 照片在票上的局部变换：绕回形针转 deg（含静止角）。photoOuter 管外框（含白边，DOM 用），photoLocal 管画面（w × h，算推进用） */
const photoOuter = (deg: number): Aff => mul(about(CP.pivot.x, CP.pivot.y, rot(deg)), tr(CP.X0, CP.Y0));
const photoLocal = (deg: number): Aff => mul(photoOuter(deg), tr(CP.b, CP.b));

/** 10-26：BaomuT 的 BG_OF 以后新加的卡，背景记在这里（BaomuT 是旧版 T1，不再动）。
 *  森林之梦：黄山这一章第 0 机位（长卷最左段），远景层换成 HsFarView（长卷的山丘、宏村、水面只画到 x ≈ 2100，
 *  第 1–3 机位和这一镜推镜头时都会露出右端那道竖边——用户 10-26：「右边背景有截断」） */
const BG5: Record<string, Omit<TravelSpaceProps, 'f' | 'total'>> = {'pend-senlin': {chapter: 'huangshan', shot: 0}};
/** 背景库的天空层在慢漂镜头的两头没铺满（第 0 帧画面最左约 14 px、最后几帧最右约 8 px 露出底色，已验收的 55 也有）：
 *  新做的卡把背景层整体放大一点盖住，已验收的卡不动 */
const OVERSCAN: Record<string, number> = {'pend-senlin': 1.025};

export const V5_TOTAL = 480;
/** 第九轮回看（用户 05：「卡片等待时间缩短1秒」）：双份月亮这一张停的时间短 60 帧（转场照旧挂在末尾，前面停着读的那段变短） */
export const v5Len = (id: string) => V5_TOTAL - (id === 'item-shuangfen' ? 60 : 0);
const HOVER = 6, SLAM = 4, EXIT = 40, TAIL = 8;
const MACHINE: Partial<Record<R5['id'], MachineDef>> = {metro: TVM_DEF, board: KIOSK_DEF, meal: PRINTER_DEF};
const SUN_AT: Partial<Record<R5['id'], [number, number]>> = {board: [1205, 128], berth: [1760, 336]};
const MACHINE_BOX: Partial<Record<R5['id'], {x: number; y: number; w: number; h: number}>> = {metro: {x: 40, y: 100, w: 1750, h: 860}, board: {x: 130, y: 100, w: 1760, h: 860}, meal: {x: 130, y: 100, w: 1590, h: 930}};

/** 步进电机走纸：a 帧加速、b 帧减速，中间匀速 */
const trap = (t: number, T: number, a: number, b: number) => {
  if (t <= 0) return 0;
  if (t >= T) return 1;
  const v = 1 / (T - a / 2 - b / 2);
  if (t < a) return (v * t * t) / (2 * a);
  if (t < T - b) return v * (a / 2 + t - a);
  const r = T - t;
  return 1 - (v * r * r) / (2 * b);
};

/** 各种入场的时间点：吐票 / 飞出来 / 停稳（S0 = 章开始悬停） */
const EJ = {feed0: 10, feed: 62, fly0: 84, fly: 46};
const FD = {feed0: 16, feed: 190};
/** 第九轮回看（用户 28：「单据需要一段一段吐出来，模拟机械的打印感。有一点节奏感」）：热敏打印机走纸是一格一格的——
 *  分 FEED_N 段，每段先快速走一截（前 45%，先快后慢地停住）、再停一下（打下一行），节奏均匀；最后一段走完正好到位 */
const FEED_N = 9;
const feedSteps = (t: number) => {
  if (t <= 0) return 0;
  if (t >= FD.feed) return 1;
  const per = FD.feed / FEED_N, i = Math.floor(t / per), u = Math.min(1, (t - i * per) / (per * .45));
  return (i + (1 - (1 - u) ** 3)) / FEED_N;
};
const HG = {slide: 76, settle: 150};
export const times5 = (k: R5) => {
  const S0 = k.mode === 'hand' ? 50 : k.mode === 'eject' ? EJ.fly0 + 44 : k.mode === 'feed' ? FD.feed0 + FD.feed + 8 : HG.settle;
  return {S0, HIT: S0 + HOVER + SLAM};
};

/** 卧铺牌：挂钩沿横杆的位置（画面 x）。入场减速滑到正中，出场往左加速滑走 */
const hookX = (k: R5, f: number, exitAt: number) => {
  const cx = k.rest.x + BR_HOLE.x;
  const inn = spring(f, HG.slide, .9), out = bez(.5, 0, .82, .45)(prog(f, exitAt, EXIT));
  return cx + (1 - inn) * 1250 - 2100 * out;
};
/** 牌子绕挂孔的摆角（度）：钩子的加速度推着它摆，阻尼 .16，周期约 64 帧。逐帧积分（每帧从 0 算起，结果确定） */
const swing = (k: R5, f: number, exitAt: number) => {
  const w0 = (Math.PI * 2) / 64, z = .16, Lp = 300;
  let th = 0, om = 0;
  for (let t = 1; t <= f; t++) {
    const a = hookX(k, t + 1, exitAt) - 2 * hookX(k, t, exitAt) + hookX(k, t - 1, exitAt);
    om += -w0 * w0 * th - 2 * z * w0 * om - (.22 * a) / Lp;    // 耦合打折：最大摆角约 8°
    th += om;
  }
  return (th * 180) / Math.PI;
};

/** 票这一帧的姿态（相对停稳位置的 3D 偏移）。eject：吐票时转 90°（短边朝下）、缩到出票口的宽 */
const pose5 = (k: R5, f: number, exitAt: number, m?: MachineDef): {p: Pose3; inSlot: boolean} => {
  const {S0} = times5(k);
  const out = prog(f, exitAt, EXIT);
  let p: Pose3 = REST, inSlot = false;
  if (k.mode === 'hand') p = enter3(f - 4, 44);
  else if (k.mode === 'eject' && m) {
    const se = (m.slot.w - 34) / k.TH, L = k.TW * se, e = (L - 52) * trap(f - EJ.feed0, EJ.feed, 4, 8);
    const cx = k.rest.x + k.TW / 2, cy = k.rest.y + k.TH / 2;
    const a: Pose3 = {x: m.slot.x - cx, y: m.slot.y + e - L / 2 - cy, z: 0, rx: 0, ry: 0, rz: 90, s: se};
    // 第七轮（47，用户：登机牌「太软」）：登机牌是硬卡纸，飞到位不回弹、不扭（原来弹簧过冲 + 绕两轴扭，像一张软纸）
    const stiff = k.id === 'board';
    const q = stiff ? bez(.3, 0, .2, 1)(Math.min(1, Math.max(0, (f - EJ.fly0) / EJ.fly))) : spring(f - EJ.fly0, EJ.fly, .8), b = Math.sin(Math.PI * Math.min(1.2, Math.max(0, q)));
    p = mix3(a, {...REST, rz: -1.5}, q);
    p = {...p, ry: p.ry + (stiff ? 4 : 15) * b, rx: p.rx - (stiff ? 2 : 8) * b, z: p.z + 160 * b};
    inSlot = f < EJ.fly0 + 2;
  } else if (k.mode === 'feed' && m) {
    const vis = k.TH - 36, e = vis * feedSteps(f - FD.feed0);      // 检查点 6：多留 6 px 在打印机里，店名离画面上边 ≥ 120；第九轮回看：一段一段地吐
    p = {...REST, y: vis - e};
    inSlot = out <= 0;
  }
  if (k.mode !== 'hang') {
    const br = f > S0 - 20 ? breathe(f, S0 - 20) : {rx: 0, ry: 0};
    p = {...p, rx: p.rx + br.rx, ry: p.ry + br.ry};
    if (out > 0) p = exit3(out, p, k.rest.x + k.TW * 1.25 + 500);   // 走到整张出画（往远处去会往画面中心缩，所以多走一截）
  }
  return {p, inSlot};
};

/** 第七轮（47，用户：前景放了茶桌茶椅，「在那种喝茶的地方就值机嘛，这是不可能的呀……场景还是要和票据有一定的适配度」）：
 *  登机牌这一镜不用成都的长卷，换成 svg 会话画的成都天府机场 T2 出发大厅（三角折板屋顶、两座值机岛和航显屏、近处排队隔离带）。
 *  三层跟着慢漂镜头错开：远的幕墙几乎不动、值机岛中间、隔离带最快（和背景库同一套慢漂）。近景层带着整片地面，所以三层都在票和值机机后面（登机牌拿在手里，比隔离带近） */
const HALL = new Set(['item-hongshi']);
/** 第七轮（36）：花神音游祭的演出票放在演唱会舞台前；结尾放下票、镜头推进大屏，大屏里换成节目第一帧（见 ConcertScene.tsx） */
const STAGE_IN = new Set(['item-huashenyinyou']);
/** 10-26（57 森林之梦，黄山风景区门票）：不用转场库（前一张人是猫用了盖章；这一镜在黄山云海前，节目第一帧是亮的银杏叶）——
 *  最后 CD_D 帧票放下、镜头往前往下扎进云海，在云里穿出来就是节目第一帧（CloudDive.tsx） */
const CLOUD_IN = new Set(['pend-senlin']);
const STAGE_D = 72;
const HallLayer: React.FC<{f: number; total: number; layer: 'far' | 'mid' | 'near'; k: number}> = ({f, total, layer, k}) => {
  const s = slowCam({f, total});
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible', transformOrigin: '960px 560px', transform: `translate(${-s.pan * k}px, 0px) scale(${1.04 + s.zoom * k})`}}>
      <CheckinHall layers={[layer]} />
    </svg>
  );
};

/** noFront：不画近景和出票口前沿（查字时和正常那一帧比像素，看字有没有被盖住） */
export const Baomu5: React.FC<{id: string; total?: number; at?: number; trans?: InKind | null; noFront?: boolean}> = ({id, total = V5_TOTAL, at, trans: tr, noFront}) => {
  const cur = useCurrentFrame();
  const f = at ?? cur;
  // 接了转入就不自己出场：卡停着，最后 IN_FRAMES 帧交给转场库；没接的往左转走、最后 8 帧只剩背景
  const trans = tr === null ? undefined : tr ?? TRANS_IN[id];
  const clipIn = (CLIP_IN.has(id) || !!PHOTO_IN[id]) && tr !== null;
  const lightsOut = LIGHTS_OUT.has(id) && tr !== null;
  const stageIn = STAGE_IN.has(id) && tr !== null;
  const cloudIn = CLOUD_IN.has(id) && tr !== null;
  const exitAt = trans || clipIn || lightsOut || stageIn || cloudIn ? 1e9 : total - EXIT - TAIL;
  const T0 = total - CLIP_D;
  const c = card(id), k = r5Of(c), sd = seedOf(c), bg = BG_OF[id] ?? BG5[id], m = MACHINE[k.id];
  const {S0, HIT} = times5(k);
  const hover = prog(f, S0, HOVER, bez(.33, 1, .68, 1)), slam = prog(f, S0 + HOVER, SLAM, EASE.inAccel);
  const seal = f < S0 ? {s: 1.25, o: 0} : f < S0 + HOVER ? {s: 1.25, o: hover * .25} : {s: 1.25 - .25 * slam, o: .25 + .67 * slam};
  const press = f >= HIT ? Math.exp(-(f - HIT) * .35) : 0;
  const rp: RippleSrc = {f, at: HIT, x: k.seal.x, y: k.seal.y};
  const ps = pose5(k, f, exitAt, m), inSlot = ps.inSlot;
  let p = ps.p;
  // 推进照片之前把呼吸收掉（照片在屏幕上的位置要算得准，最后一帧照片正好铺满 = 节目第一帧）
  if (clipIn) { const q = 1 - prog(f, T0 - 40, 36, EASE.sineInOut); p = {...p, rx: p.rx * q, ry: p.ry * q}; }
  // 回形针照片：绕夹子的摆角（票入场时被甩一下，之后慢慢停）
  let clipPhoto: React.ReactNode = null;
  if (CLIP_IN.has(id)) {
    const drive = (t: number) => {
      const q = pose5(k, t, exitAt, m).p, [x, y] = ap(rot(q.rz), CP.pivot.x - k.TW / 2, CP.pivot.y - k.TH / 2);
      return {x: q.x + x, y: q.y + y, a: q.rz};
    };
    const th = clipSwing(drive, 0, Math.min(f, T0 - 20), CP.arm, {gain: .8});
    clipPhoto = (
      <>
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0, transformOrigin: '0 0', transform: css(photoOuter(CP.rest + th))}}>
          <PhotoPrint w={CP.w}><CoverBox c={c} w={CP.w} h={CP.h} /></PhotoPrint>
        </div>
        <div style={{position: 'absolute', left: CP.pivot.x - 22, top: CP.pivot.y}}><PaperClip len={176} wd={40} id={`clip-${id}`} /></div>
      </>
    );
  }
  // 近景（背景库 TravelFront）最多压进卡边 50 px；票上的字离边 44–56 px，所以框往外放 28 px：近景只遮卡边、不遮字
  const subject = {x: k.rest.x - 28, y: k.rest.y - 28, w: k.TW + 56, h: k.TH + 56};
  const cam = subjectStyle({f, total});
  const clip = m && inSlot ? (m.slot.dir === 'down' ? `inset(${m.slot.y}px -600px -600px -600px)` : `inset(-600px -600px ${1080 - m.slot.y}px -600px)`) : undefined;
  const body = <Body5 k={k} c={c} f={f} rp={rp} seal={seal} sd={sd} mainExtra={clipPhoto} />;
  let ticket: React.ReactNode;
  if (k.mode === 'hang') {
    const hx = hookX(k, f, exitAt), th = swing(k, f, exitAt), br = breathe(f, HG.settle);
    const ox = hx - (k.rest.x + BR_HOLE.x), py = k.rest.y + BR_HOLE.y;
    // 第十一轮（用户 42：「钩子与挂孔之间还可以优化」）：原来钩子整根画在牌子前面、钩底落在孔的下沿。改成照实物：
    //   牌子的重量压在孔的上沿，所以钩底贴着孔的上沿；钩身从前面下来、在孔上沿穿到牌子背后，钩尖往上翘的那截藏在牌子后面，
    //   从孔里只看得到钩底那一小段弯。前后两段分开画：后段画在牌子下面（透过镂空的孔露出来），前段画在牌子上面
    const R = BR_HOLE.r, top = py - R;
    const hookBack = `M${hx},${top - 4} C${hx},${top + 9} ${hx + 24},${top + 9} ${hx + 25},${top - 16}`;
    const hookFront = `M${hx + 18},${RAIL.y + 14} C${hx + 22},${RAIL.y - 34} ${hx - 26},${RAIL.y - 34} ${hx - 20},${RAIL.y + 2} C${hx - 14},${RAIL.y + 40} ${hx},${top - 60} ${hx},${top - 2}`;
    ticket = (
      <>
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <path d={hookBack} stroke={V.light} strokeWidth={9} fill="none" strokeLinecap="round" />
        </svg>
        <div style={{position: 'absolute', left: k.rest.x + ox, top: k.rest.y, width: k.TW, height: k.TH, transformOrigin: `${BR_HOLE.x}px ${BR_HOLE.y}px`, transform: `perspective(${PERSP}px) rotateY(${br.ry}deg) rotateZ(${th}deg) scale(${1 - press * .007})`}}>
          {body}
          <svg width={80} height={80} style={{position: 'absolute', left: BR_HOLE.x - 40, top: BR_HOLE.y - 40}}><circle cx={40} cy={40} r={BR_HOLE.r + 5} fill="none" stroke={V.mid} strokeWidth={9} /><circle cx={40} cy={40} r={BR_HOLE.r + 5} fill="none" stroke={V.shadow} strokeWidth={2.5} /></svg>
        </div>
        {/* S 钩前段：上头挂在横杆上，钩身下来到孔的上沿 */}
        <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <path d={hookFront} stroke={V.cream} strokeWidth={9} fill="none" strokeLinecap="round" />
        </svg>
      </>
    );
  } else {
    ticket = (
      <div style={{position: 'absolute', inset: 0, perspective: PERSP, perspectiveOrigin: '960px 540px', clipPath: clip}}>
        <div style={{position: 'absolute', left: k.rest.x, top: k.rest.y, width: k.TW, height: k.TH, transformOrigin: '50% 50%', transform: `${tf3(p)} scale(${1 - press * .007})`}}>{body}</div>
      </div>
    );
  }
  // 太阳要么完整、要么不出现：值机机挡住了右上角，卧铺的横杆穿过右上角——这两镜把日盘挪到空处
  const sun = SUN_AT[k.id];
  const hide = id === 'item-mitang' ? (['light'] as const) : id === 'pend-senlin' ? (['far'] as const) : undefined;      // 小吃店的霓虹灯箱是暖色焦点，这一镜不放日盘
  // 集章卡底边是机读码带：近景不压卡的下边（背景库第六轮的 nearIn，其余三边照旧）
  const nearIn = k.id === 'visa' ? {b: 0} : k.id === 'scenic' ? {b: 0, l: 40} : undefined;      // 门票底下一行是画师名单
  // 第七轮：近景按这一镜的票换——05 北京第 1 机位左上角的胡同灯笼挡住了售票机的标志，只留右下的汉白玉栏杆；
  // 31 摄影展在外滩，原来右下那张长椅挡在票前面很莫名其妙（用户），换成外滩的铸铁路灯和江边栏杆
  // 第九轮（28，用户：「你的这个小票机和霓虹灯牌都在一个栏杆的后面，这个看起来就很奇怪……要么把栏杆去掉」）：蜜糖这一镜去掉江边栏杆，只留左上的铸铁路灯
  // 10-26 森林之梦：第 0 机位的近景是徽派门罩和一整块马头墙（方块像断口），换成左上迎客松的枝、右下一簇峰
  const nearK = ({'item-shuangfen': ['svgMarbleBR'], 'item-huayushu': ['svgLampTL', 'sh_balustrade'], 'item-mitang': ['svgLampTL'], 'pend-senlin': ['hs_pine', 'hsPeaks']} as Record<string, NearKind[]>)[id];
  // 31（用户：动态层次感不足）：背景的慢漂走得多一点（卡不变），远中近拉得开
  const drift = id === 'item-huayushu' ? 190 : undefined;
  // 36：最后 STAGE_D 帧放下票、推进大屏（最后一帧 u = 1，大屏铺满）
  const stageU = stageIn ? bez(.4, 0, .55, 1)(prog(f, total - STAGE_D, STAGE_D - 1)) : 0;
  const lower = cloudIn ? diveLower(f - (total - CD_D)) : null;
  // 有机器的镜头：近景要躲开的框 = 票和机器合起来那一块
  const subj = m ? MACHINE_BOX[k.id] ?? subject : subject;
  const scene = (
    <AbsoluteFill style={{background: V.g, overflow: 'hidden'}}>
      {STAGE_IN.has(id) ? <ConcertBack f={f} total={total} u={stageU} screen={<ScreenWipe from={c.cover ? <Img src={c.cover} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} /> : null} to={PROG_PH[id]?.first ?? progFrame(id, 'first')} e={prog(f, total - STAGE_D + 8, 30, EASE.sineInOut)} />} />
        : HALL.has(id) ? <><HallLayer f={f} total={total} layer="far" k={.35} /><HallLayer f={f} total={total} layer="mid" k={.6} /><HallLayer f={f} total={total} layer="near" k={1} /></>
        : bg && (OVERSCAN[id]
          ? <div style={{position: 'absolute', inset: 0, transform: `scale(${OVERSCAN[id]})`}}><TravelBack {...bg} f={f} total={total} calmAt={HIT} subject={subj} sun={sun} hide={hide ? [...hide] : undefined} nearIn={nearIn} near={nearK} drift={drift} />{id === 'pend-senlin' && <HsFarView f={f} total={total} />}</div>
          : <TravelBack {...bg} f={f} total={total} calmAt={HIT} subject={subj} sun={sun} hide={hide ? [...hide] : undefined} nearIn={nearIn} near={nearK} drift={drift} />)}
      {(id === 'item-renshimao' || id === 'pend-senlin') && <HsDrift f={f} />}
      <div style={{position: 'absolute', inset: 0, ...cam, ...(stageU > 0 ? {transform: `${cam.transform} translateY(${1150 * Math.pow(stageU, 1.6)}px)`} : lower && lower.y > 0 ? {transform: `${cam.transform} translateY(${lower.y}px) rotate(${lower.rot}deg)`} : {})}}>
        {k.mode === 'hang' && <Rail />}
        {m && <m.Back c={c} f={f} />}
        {m && !inSlot && <m.Front c={c} f={f} />}
        {ticket}
        {m && inSlot && !noFront && <m.Front c={c} f={f} />}
      </div>
      {HALL.has(id) || STAGE_IN.has(id) ? null
        : bg && !noFront && <TravelFront {...bg} f={f} total={total} calmAt={HIT} subject={subj} hide={hide ? [...hide] : undefined} nearIn={nearIn} near={nearK} drift={drift} />}
    </AbsoluteFill>
  );
  if (lightsOut && f >= total - LO_D) {
    const d = lightsDark(f - (total - LO_D));
    return (
      <AbsoluteFill>
        {scene}
        <AbsoluteFill style={{background: '#0b1100', opacity: d}} />
        {/* 熄灯以后牌子上还有一点夜灯（暖色、很弱），最后也灭掉 */}
        {d > .3 && d < 1 && <AbsoluteFill style={{background: `radial-gradient(ellipse 640px 360px at 960px 520px, rgba(242,209,107,${.16 * (1 - Math.max(0, (d - .76) / .24))}), transparent 70%)`}} />}
      </AbsoluteFill>
    );
  }
  if (cloudIn && f >= total - CD_D) return <CloudDive t={f - (total - CD_D)} first={PROG_PH[id]?.first ?? progFrame(id, 'first')}>{scene}</CloudDive>;
  if (clipIn && f >= T0) return <ClipPush f={f} T0={T0} total={total} k={k} first={PROG_PH[id]?.first ?? progFrame(id, 'first')} local={PHOTO_IN[id]?.local} pw={PHOTO_IN[id]?.pw} fade={!!PHOTO_IN[id]}>{scene}</ClipPush>;
  // 第九轮：30 蜜糖收卡删掉以后，31 花与书报幕卡直接接蜜糖节目的最后一帧：前 24 帧那一帧模糊着淡掉
  const prevLast = FROM_PREV[id];
  // 10-26：来信接过来的五张、黑场接过来的五张，开头一两秒见 Openings.tsx（后面不动）
  const nLetter = tr !== null ? FROM_LETTER[id] : undefined, dark = tr !== null ? FROM_DARK[id] : undefined;
  const opened = nLetter && f < LL_D ? <LetterLower f={f} n={nLetter}>{scene}</LetterLower> : dark && f < TN_D ? <TunnelOut f={f} tod={dark}>{scene}</TunnelOut> : null;
  const withPrev = opened ?? (prevLast && f < 24 ? (
    <AbsoluteFill>
      {scene}
      <Img src={prevLast} style={{position: 'absolute', inset: 0, width: 1920, height: 1080, opacity: 1 - EASE.sineInOut(f / 24), filter: `blur(${14 * EASE.sineInOut(f / 24)}px)`}} />
    </AbsoluteFill>
  ) : scene);
  return trans ? <ProgIn kind={trans} prog={id} src={PROG_PH[id]?.first} f={f} at={total - IN_FRAMES[trans]}>{withPrev}</ProgIn> : withPrev;
};
const FROM_PREV: Record<string, string> = {'item-huayushu': staticFile('v3x/prog/item-mitang_last.jpg')};
/** 第九轮回看（用户 55：「再多加点背景效果？有好点子吗」）：黄山的云海流起来——两层扁平薄云（Codex 第十轮的扁平云）在峰林中间，
 *  远的一层慢、近的一层快、错开方向漂；两行小鸟从票两边露出来的天上斜着飞过（翅膀一扇一扇）。都在票后面，不压字 */
const HsDrift: React.FC<{f: number}> = ({f}) => {
  const L = (y: number, h: number, v: number, o: number, flip: boolean, k: string) => {
    const x = ((f * v) % 1920 + 1920) % 1920;
    return [0, 1].map((i) => <Img key={k + i} src={staticFile('v3x/switch8/clouds_thin.png')} style={{position: 'absolute', left: 0, top: y, width: 1920, height: h, opacity: o, transform: `translateX(${x - 1920 * i}px)${flip ? ' scaleX(-1)' : ''}`}} />);
  };
  // 鸟走票两边露出来的天（票占 340–1580）：右边一行三只斜着往左上飞，过一会儿左边两只往右上飞
  const FLOCKS = [{t0: 30, d: 330, a: [1990, 380], b: [1590, 170], n: 3}, {t0: 210, d: 300, a: [-70, 330], b: [330, 150], n: 2}];
  const birds = FLOCKS.flatMap((F, fi) => Array.from({length: F.n}, (_, i) => {
    const t = (f - F.t0 - i * 10) / F.d;
    if (t <= 0 || t >= 1) return null;
    const dir = Math.sign(F.b[0] - F.a[0]), x = F.a[0] + (F.b[0] - F.a[0]) * t - dir * i * 40, y = F.a[1] + (F.b[1] - F.a[1]) * t + i * 16 + 6 * Math.sin(t * 7 + i);
    const fl = Math.sin(f / 4 + i * 1.3 + fi), o = .75 * Math.min(1, t * 6, (1 - t) * 6);
    return <path key={`${fi}-${i}`} d={`M${x - 14},${y - 5 * fl} Q${x - 6},${y - 2} ${x},${y + 2} Q${x + 6},${y - 2} ${x + 14},${y - 5 * fl}`} fill="none" stroke={V.deep} strokeWidth={3} strokeLinecap="round" opacity={o} />;
  }));
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {L(470, 520, .35, .55, false, 'a')}
      {L(560, 600, -.7, .7, true, 'b')}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>{birds}</svg>
    </AbsoluteFill>
  );
};

/** 推进回形针照片：镜头往照片推、同时转正，照片中心移到画面中心；推到一半一道光从左往右扫过照片，扫过的地方换成节目第一帧；
 *  最后一帧照片的画面正好 1:1 铺满整屏（= 节目第一帧），硬切节目。照片在屏幕上的位置照这一帧的慢漂镜头、票的停稳姿态、照片的摆角一层层算出来 */
/** local / pw：要推进的那块画面（16:9、宽 pw）在票上的局部变换；默认是 17 回形针夹着的照片（31 摄影展用票左边封面中间的一条 16:9） */
/** fade（第九轮，31 花与书，用户：「转场不行」「粘在一起的东西就让它粘在一起，不要让他们之间发生平移」）：不扫光、不把节目画面贴上去滑，
 *  镜头整体推向票上封面那一条（票和封面一起放大，没有相对运动），推到后半段封面那一条模糊渐变成节目第一帧，最后一帧正好铺满 */
const ClipPush: React.FC<{f: number; T0: number; total: number; k: R5; first: string; children: React.ReactNode; local?: Aff; pw?: number; fade?: boolean}> = ({f, T0, total, k, first, children, local, pw = CP.w, fade}) => {
  const t = Math.min(1, (f - T0) / (CLIP_D - 1));
  const s = slowCam({f, total}), K = .85;
  const SUBJ = about(960, 540, mul(tr(-s.pan * K, 0), sc(1 + s.zoom * K)));
  const TF = mul(about(960, 540, rot(-1.5)), tr(k.rest.x, k.rest.y));      // 票停稳：绕中心转 −1.5°（enter3 的 tilt）
  const A = mul(SUBJ, mul(TF, local ?? photoLocal(CP.rest)));              // 照片画面（w × h 的局部坐标）→ 屏幕
  const M = mul(sc(1920 / pw), inv(A));                                     // 最后一帧的镜头：照片画面 → 整屏
  const P0 = ap(A, pw / 2, (pw * 9) / 16 / 2);
  const es = Math.pow(t, 1.75), er = t < .85 ? (t / .85) ** 2 * (3 - 2 * t / .85) : 1, et = t < .8 ? (t / .8) ** 2 * (3 - 2 * t / .8) : 1;
  const sNow = Math.exp(Math.log(scaleOf(M)) * es), aNow = angleOf(M) * er;
  const Q: [number, number] = [P0[0] + (960 - P0[0]) * et, P0[1] + (540 - P0[1]) * et];
  const Cam = mul(tr(Q[0], Q[1]), mul(sc(sNow), mul(rot(aNow), tr(-P0[0], -P0[1]))));
  const Over = mul(Cam, mul(A, sc(pw / 1920)));                           // 节目第一帧（整屏坐标）贴到照片画面上
  // 扫光：斜 28°，从左往右，扫过的地方是节目第一帧
  const wipe = prog(t, .22, .46, EASE.sineInOut), tan = Math.tan((28 * Math.PI) / 180);
  const xb = -1080 * tan - 160 + (1920 + 1080 * tan + 320) * wipe;
  const xl = (y: number) => xb + (1080 - y) * tan;
  if (t >= 1) return <AbsoluteFill><Img src={first} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} /></AbsoluteFill>;
  if (fade) {
    const x = prog(t, .5, .5, EASE.sineInOut);
    return (
      <AbsoluteFill style={{overflow: 'hidden', background: V.g}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: '0 0', transform: css(Cam), filter: x > 0 ? `blur(${10 * x}px)` : undefined}}>{children}</div>
        {x > 0 && (
          <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: '0 0', transform: css(Over), opacity: x, filter: x < 1 ? `blur(${10 * (1 - x)}px)` : undefined}}>
            <Img src={first} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
          </div>
        )}
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: V.g}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: '0 0', transform: css(Cam)}}>{children}</div>
      {wipe > 0 && (
        <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: '0 0', transform: css(Over), clipPath: `polygon(-3000px -3000px, ${xl(-3000)}px -3000px, ${xl(4000)}px 4000px, -3000px 4000px)`}}>
          <Img src={first} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
        </div>
      )}
      {wipe > 0 && wipe < 1 && (
        <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: '0 0', transform: css(Over), clipPath: 'inset(0 0 0 0)'}}>
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
            {[[0, .1], [.16, .035]].map(([d, w], i) => {
              const a = xb - d * 1920 - w * 1920, b = a + w * 1920;
              return <path key={i} d={`M${a},1100 L${b},1100 L${b + 1120 * tan},-20 L${a + 1120 * tan},-20 Z`} fill={V.cream} opacity={.55} />;
            })}
          </svg>
        </div>
      )}
    </AbsoluteFill>
  );
};

/** 卧铺车厢里挂牌的横杆（左右出画） */
const RAIL = {y: 162};
const Rail: React.FC = () => (
  <div style={{position: 'absolute', left: -100, top: RAIL.y - 12, width: 2120, height: 24, borderRadius: 12, background: V.ink, filter: 'drop-shadow(-4px 10px 8px rgba(40,60,0,.3))'}}>
    <div style={{position: 'absolute', left: 0, right: 0, top: 4, height: 5, borderRadius: 3, background: V.deep}} />
  </div>
);

/** 出静帧用：第 i 帧 = 第 i 张停在章落下以后 after 帧 */
export const Baomu5Stills: React.FC<{ids: string[]; after?: number; frames?: number[]; noFront?: boolean}> = ({ids, after = 40, frames, noFront}) => {
  const i = useCurrentFrame(), id = ids[Math.min(i, ids.length - 1)];
  return <Baomu5 id={id} noFront={noFront} at={frames ? frames[Math.min(i, frames.length - 1)] : times5(r5Of(card(id))).HIT + after} />;
};
export const Baomu5Reel: React.FC<{ids: string[]; total?: number}> = ({ids, total = V5_TOTAL}) => (
  <AbsoluteFill style={{background: V.g}}>
    {ids.map((id, i) => <Sequence key={id} from={i * total} durationInFrames={total}><Baomu5 id={id} total={total} /></Sequence>)}
  </AbsoluteFill>
);
export {kf};
