# 01 · 平面与印前渲染工具箱

- `基础渲染与印前库/`：`kit.py`（HTML无头Chrome超采样截图、sRGB转CMYK ICC转换、印刷出血线与裁切角标叠加）、`psd_template.py`（解析印厂PSD刀模安全区）、`shapes_to_svg.py` / `fix_svg_xmlns.py` / `unify_two_tone_20261009.py`（矢量提取与双色归一）、`affinity_rpc.py`、`make_fallback_font.py`（生僻字最小TTF补字子集提取）；
- `视觉手册构建器/build.py`与`素材谱系图生成/make_tree.py`：自动汇总色板、字体层级、票据母版规范与跨作品素材复用关系图；
- `静态素材库浏览站/`：纯前端无后端依赖的本地素材库检索、标签筛选与缩略图索引构建工具。
