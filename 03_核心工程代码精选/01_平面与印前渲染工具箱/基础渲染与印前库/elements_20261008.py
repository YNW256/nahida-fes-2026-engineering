"""The elements cut from the user's finished documents on 2026-10-08 (graphics only, no lettering), as editable SVG.
Source dumps: ../素材_矢量/元素_<文档>/ (made by af_elements.py --no-text). Run:  python3 elements_20261008.py <out_dir>
Each entry: (folder in 03平面素材, file name, document, tree paths, paths to leave out)."""
import os, sys
from cut_elements import Dump
T, Y, B, X, S5, Q, J, G = '门票', '易拉宝（80x200）', '工作证', '香片小卡', '手幅', '线下应援宣发预热2', '集章卡', '妲猫猫贴纸'
E = [
 ('四叶印', '四叶印（粗线，矢量）.svg', T, ['5/9/2/1'], []),
 ('四叶印', '四叶印（描线，矢量）.svg', T, ['5/9/2/0/0'], [], None, True),      # single shapes are stored at full strength; in the documents they sit at 20 % and less
 ('四叶印', '四叶印（空心，矢量）.svg', Y, ['2/14/2/5'], []),
 ('四叶印', '四叶印（宽瓣，矢量）.svg', X, ['0/14/0'], [], None, True),
 ('四叶印', '四叶印簇（四连描线加粗线，矢量）.svg', T, ['5/9/2/0', '5/9/2/1'], []),
 ('四叶印', '四叶印簇（八连描线加粗线，矢量）.svg', Y, ['2/16/1/0', '2/16/1/1'], []),
 ('四叶印', '眉题装饰（两端的线和四叶印簇，矢量）.svg', Y, ['2/16'], []),
 ('四叶印', '页眉装饰（线加四叶印簇，矢量）.svg', '信件', ['0/2'], []),
 ('邮票邮戳', '邮票（不带字）.svg', T, ['5/9/0', '5/9/1'], [], dict(paths=['5/9/2'], shape='5/9/0/0')),   # the four-leaf lines end at the stamp's edge, as in the document
 ('邮票邮戳', '邮票齿孔外形.svg', T, ['5/9/0'], []),
 ('邮票邮戳', '邮戳（圆环加波浪线，不带字）.svg', T, ['5/10'], []),
 ('邮票邮戳', '邮戳圆环.svg', T, ['5/10/0'], []),
 ('邮票邮戳', '邮戳波浪线.svg', T, ['5/10/1'], []),
 ('边框', '票根边框（带角花）.svg', T, ['5/25'], []),
 ('边框', '卡片边框（带四叶印角标）.svg', Q, ['1'], []),
 ('边框', '相框装饰线.svg', X, ['0/12'], []),
 ('图标图形', '蝴蝶（矢量）.svg', Y, ['2/14/2/2', '2/14/2/3', '2/14/2/4'], []),   # 身子加两片翅膀；10-08 只取了一片，10-09 改
 ('图标图形', '飞机（带尾迹点，矢量）.svg', B, ['2/9/6/0/1', '2/9/6/0/2'], []),
 ('图标图形', '飞机（矢量）.svg', B, ['2/9/6/0/2'], []),
 ('图标图形', '×号（矢量）.svg', T, ['1/7/0'], []),
 ('图标图形', '×号行（矢量）.svg', T, ['1/7'], []),
 ('图标图形', '齿孔圆点行（矢量）.svg', B, ['1/10'], []),
 ('图标图形', '电子护照标志（四叶版，矢量）.svg', J, ['2/8'], []),
 ('图标图形', '贴纸小图标-爪印（粉）.svg', G, ['9/0'], []),
 ('图标图形', '贴纸小图标-叶子.svg', G, ['9/3'], []),
 ('图标图形', '贴纸小图标-四叶草.svg', G, ['9/4'], []),
 ('图标图形', '贴纸小图标-爱心（绿）.svg', G, ['9/5'], []),
 ('图标图形', '贴纸小图标-爱心（浅绿）.svg', G, ['9/6'], []),
 ('图标图形', '贴纸小图标-爱心（粉）.svg', G, ['9/7'], []),
 ('图标图形', '贴纸小图标-对话气泡（省略号）.svg', G, ['9/8'], []),
 ('图标图形', '贴纸小图标-对话气泡（爱心）.svg', G, ['9/9'], []),
 ('图标图形', '贴纸小图标-猫耳发箍（白）.svg', G, ['9/10'], []),
 ('图标图形', '贴纸小图标-猫耳发箍（绿）.svg', G, ['9/11'], []),
 ('图标图形', '贴纸小图标-爪印（绿）.svg', G, ['9/1'], []),
 ('图标图形', '贴纸小图标-爪印（浅）.svg', G, ['9/2'], []),
 ('艺术字', '纳西妲生日快乐（组合，带蝴蝶和四叶印，矢量）.svg', Y, ['2/14'], []),
 ('艺术字', '标题字装饰（环线、蝴蝶、四叶印，矢量）.svg', Y, ['2/14/2'], []),
 ('纹理', '航空信斜纹（矢量）.svg', T, ['1/2'], []),
 ('纹理', '菱格纹（4×4 单元，矢量）.svg', S5, ['1/0/0/0'], []),
 ('花藤装饰', '花藤（左侧）.svg', X, ['0/21'], []),
 ('花藤装饰', '花藤（右侧）.svg', X, ['0/22'], []),
 ('花藤装饰', '花藤（单花带茎）.svg', X, ['0/5/1'], []),
 ('花藤装饰', '飘带四叶花.svg', X, ['0/16'], []),
 ('花藤装饰', '四叶花（叠层）.svg', X, ['0/16/0'], []),
 ('花藤装饰', '四叶花（描边叠层）.svg', X, ['0/22/9'], []),
 ('花藤装饰', '四叶花（描边）.svg', X, ['0/21/1'], []),
]
if __name__ == '__main__':
    out = sys.argv[1]; dumps = {}
    for ent in E:
        folder, name, doc, paths, skip = ent[:5]; clip = ent[5] if len(ent) > 5 else None; full = len(ent) > 6 and ent[6]
        d = dumps.setdefault(doc, Dump(doc)); svg, st = d.svg(paths, skip, title=name[:-4], clip=clip)
        if svg and full:
            import re; svg = re.sub(r' opacity="[0-9.]+"', '', svg)
        if not svg: print('空:', folder, name); continue
        os.makedirs(os.path.join(out, folder), exist_ok=True); open(os.path.join(out, folder, name), 'w', encoding='utf-8').write(svg)
        print('%-8s %-42s %4d 路径 %s%s' % (folder, name, st['paths'], st.get('size'), '  渐变%d' % st['gradients'] if st.get('gradients') else ''))
