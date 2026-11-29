import React from 'react';
import {Composition} from 'remotion';
import {Scene, Screen} from './Screen';
import {Scene2, Screen2, Strip, StripSpec} from './Screen2';
import guojin from '../public/guojin/scene.json';
import guomei from '../public/guomei/scene.json';
import v2guojin from '../public/v2_guojin/scene.json';
import v3 from '../public/v3/manifest.json';          // 多比例 / 长卷（引擎/ratios.py 导出）

// v4（已交付的 4K 版）用 Screen；第二版分镜用 Screen2（引擎/shots_v2.py 整段导出）
const SCENES: Record<string, Scene> = {guojin: guojin as unknown as Scene, guomei: guomei as unknown as Scene};
const SCENES2: Record<string, Scene2> = {v2_guojin: v2guojin as unknown as Scene2};
const even = (w: number) => (Math.abs(w - 3840) <= 4 ? 3840 : w + (w % 2));

export const Root: React.FC = () => (
  <>
    {Object.entries(SCENES).map(([slug, sc]) => (
      <Composition key={slug} id={slug} component={Screen} durationInFrames={Math.round(sc.dur * sc.fps)} fps={sc.fps}
        width={even(sc.W_px)} height={sc.H_px % 2 ? sc.H_px + 1 : sc.H_px} defaultProps={{scene: sc, slug}} />
    ))}
    {Object.entries(SCENES2).map(([slug, sc]) => (
      <Composition key={slug} id={slug.replace('_', '')} component={Screen2} durationInFrames={Math.round(sc.dur * sc.fps)} fps={sc.fps}
        width={even(sc.W_px)} height={sc.H_px % 2 ? sc.H_px + 1 : sc.H_px} defaultProps={{scene: sc, slug}} />
    ))}
    {(v3 as unknown as StripSpec[]).map((sp) => (
      <Composition key={sp.id} id={sp.id} component={Strip} durationInFrames={Math.round(sp.dur * sp.fps)} fps={sp.fps}
        width={sp.W_px + (sp.W_px % 2)} height={sp.H_px + (sp.H_px % 2)} defaultProps={{spec: sp}} />
    ))}
  </>
);
