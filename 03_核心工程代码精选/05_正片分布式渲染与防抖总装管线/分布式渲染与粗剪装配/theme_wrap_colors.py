# 把 src/dream/*.tsx 里写死的颜色（#rrggbb、rgba(...)）包进 tc()，让主题开关能统一换色。
# 粗略的词法扫描：跳过注释；'' / "" 字符串里有颜色就整串改成模板字符串；`` 模板里直接插 ${tc(...)}；JSX 属性 ="#..." 改成 ={tc('#...')}。
import re, sys, pathlib
COL = re.compile(r"#[0-9a-fA-F]{6}(?![0-9A-Za-z_])|rgba?\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*(?:,\s*[\d.]+\s*)?\)")
SKIP_LINES = re.compile(r"^\s*(sky0|jade|olive|cream|gold|ink|mint|mist|lime)\b.*:|^export const D = |^const (JADE|LEAF)|c0: ")

def wrap_in_template(s):           # 模板字符串的文字部分：颜色换成 ${tc('...')}
    return COL.sub(lambda m: "${tc('" + m.group(0).replace(' ', '') + "')}", s)

def transform(src):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith('//', i):
            j = src.find('\n', i); j = n if j < 0 else j; out.append(src[i:j]); i = j; continue
        if src.startswith('/*', i):
            j = src.find('*/', i) + 2; out.append(src[i:j]); i = j; continue
        if c in "'\"":
            j = i + 1
            while src[j] != c:
                j += 2 if src[j] == '\\' else 1
            lit = src[i:j + 1]; body = lit[1:-1]
            line_start = src.rfind('\n', 0, i) + 1
            if COL.search(body) and not SKIP_LINES.search(src[line_start:src.find('\n', i)]) and "tc(" not in src[max(0, i - 4):i]:
                if c == '"' and src[i - 1] == '=' and COL.fullmatch(body):
                    out.append("{tc('" + body + "')}")            # JSX 属性
                elif COL.fullmatch(body):
                    out.append("tc('" + body.replace(' ', '') + "')")
                else:
                    out.append('`' + wrap_in_template(body.replace('`', '\\`')) + '`')
            else:
                out.append(lit)
            i = j + 1; continue
        if c == '`':                   # 模板字符串：只改文字部分，${} 里原样（递归处理里面的字符串）
            j = i + 1; out.append('`'); buf = ''
            while src[j] != '`':
                if src[j] == '\\':
                    buf += src[j:j + 2]; j += 2; continue
                if src.startswith('${', j):
                    out.append(wrap_in_template(buf)); buf = ''
                    depth, k = 1, j + 2
                    while depth:
                        if src[k] == '{': depth += 1
                        elif src[k] == '}': depth -= 1
                        k += 1
                    out.append('${' + transform(src[j + 2:k - 1]) + '}'); j = k; continue
                buf += src[j]; j += 1
            out.append(wrap_in_template(buf)); out.append('`'); i = j + 1; continue
        out.append(c); i += 1
    return ''.join(out)

for p in sys.argv[1:]:
    p = pathlib.Path(p); s = p.read_text(); t = transform(s)
    if t != s:
        p.write_text(t); print('changed', p.name, sum(1 for _ in re.finditer(r"tc\(", t)) - sum(1 for _ in re.finditer(r"tc\(", s)))
