// 全片共用的规格、颜色、字体。颜色只用素材库的三档绿加奶白（见视觉手册）。

export const W = 1920;
export const H = 1080;
export const FPS = 60;

/** 秒 → 帧（动画一律按秒写，换帧率不用改） */
export const sec = (s: number) => Math.round(s * FPS);

export const C = {
  green: '#84b403', // 主绿
  greenDeep: '#539108', // 深一档
  ink: '#4a6301', // 只用在小字、条码
  greenPale: '#e2ecc6', // 浅绿
  cream: '#f7fce8', // 奶白
  paper: '#fbfdf3', // 纸面（奶白再提一点亮度，用于明信片/信纸底）
};

/**
 * 主要字体一律阿里妈妈方圆体 Bold Round（用户 10-22 定；早期视觉手册作废）。
 * 可变字体：wght 700、BEVL 100 就是 Bold-Round。只有艺术字可以用别的字体。
 */
export const FY = {
  fontFamily: '"FangYuan", "PingFang SC", sans-serif',
  fontWeight: 700,
  fontVariationSettings: '"wght" 700, "BEVL" 100',
} as const;

export const F = {
  // 活动名、标题：阿里妈妈方圆体（可变字重）
  title: '"FangYuan", "PingFang SC", sans-serif',
  // 正文、名单：阿里巴巴普惠体
  body: '"PuHuiTi", "PingFang SC", sans-serif',
  // 信件正文：霞鹜文楷
  letter: '"WenKai", "Songti SC", serif',
  // 扁平风格的大字：优设好身体（粗、圆、有趣味）；得意黑（斜体窄字，做标签）
  display: '"YouShe", "PuHuiTi", sans-serif',
  oblique: '"Smiley", "PuHuiTi", sans-serif',
};
