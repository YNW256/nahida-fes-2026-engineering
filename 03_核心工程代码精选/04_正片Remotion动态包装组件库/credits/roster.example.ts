// 演职员热敏小票数据结构示例（复用时替换为你自己的演职员表即可）
export interface ReceiptSection {
  id: string;
  code: string;
  title: string;
  subtitle?: string;
  paperWidth: 58 | 80;
  items: { role: string; names: string[] }[];
  memo?: string;
  footer?: string;
}

export const EXAMPLE_ROSTER: ReceiptSection[] = [
  {
    id: "sec-01",
    code: "NHD-01",
    title: "制作统筹与视觉包装",
    paperWidth: 80,
    items: [
      { role: "总统筹", names: ["示例成员A", "示例成员B"] },
      { role: "视觉与总装", names: ["示例成员C"] },
    ],
    memo: "旅途第一站检票通过",
    footer: "THANK YOU FOR TRAVELING WITH US",
  },
];
