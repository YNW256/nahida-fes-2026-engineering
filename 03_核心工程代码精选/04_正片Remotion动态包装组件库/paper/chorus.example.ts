// 大合唱声部席位数据结构示例（11领唱 + 13和声 + 71合唱席位）
export const CHORUS: { lead: string[]; harmony: string[]; chorus: string[] } = {
  lead: Array.from({ length: 11 }, (_, i) => `领唱歌手${String(i + 1).padStart(2, "0")}`),
  harmony: Array.from({ length: 13 }, (_, i) => `和声歌手${String(i + 1).padStart(2, "0")}`),
  chorus: Array.from({ length: 71 }, (_, i) => `合唱歌手${String(i + 1).padStart(2, "0")}`),
};
