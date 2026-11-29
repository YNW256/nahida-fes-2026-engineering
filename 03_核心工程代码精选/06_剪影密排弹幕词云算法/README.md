# 06 · 剪影密排弹幕词云算法

- `make_silhouette_wordcloud.py`：通用命令行版剪影词云排布脚本（基于`cv2.distanceTransform`距离场引导重心与`1/2`布尔网格膨胀碰撞检测），传入任意黑白剪影PNG、TSV词频表与本地字体即可生成高密度边缘贴合词云。
