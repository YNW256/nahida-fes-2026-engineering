#!/usr/bin/env python3
"""Mac ↔ 台式机的局域网通道（10-26 用户：「你可以搭建局域网通道，我让那边的codex接应你」）。只用 Python 标准库，两边同一个文件。

Mac 上开服务（serve），台式机用同一个脚本当客户端：
  取件  pull   ：把 Mac 的 outbox 整份（或某个子文件夹）拉下来；断了重跑接着下，每个文件下完核 sha256
  交件  push   ：把台式机的成片文件夹传进 Mac 的 inbox；传完 Mac 那边核 sha256
  留言  say / msgs：两边的留言板（存在 Mac 的 inbox/messages.jsonl），Codex 渲到哪、出了什么问题都写这里

所有请求都要带口令（serve 启动时生成，打印出来；用户转告台式机那边）。服务只读 outbox、只写 inbox，不执行任何东西。

Mac：  python3 lan_channel.py serve --outbox <出件夹> --inbox <收件夹> [--port 8790]
台式机：python lan_channel.py pull  --server http://<Mac的地址>:8790 --token <口令> --to <台式机渲染目录> [--prefix bundle/credits]
       python lan_channel.py push  --server ... --token ... --from <台式机渲染目录>\\results\\pkg --as pkg
       python lan_channel.py say   --server ... --token ... "台式机：环境装好了"
       python lan_channel.py msgs  --server ... --token ... [--follow]
（--server / --token 也可以放环境变量 NAHIDA_LAN / NAHIDA_TOKEN）
"""
import argparse, hashlib, json, os, secrets, socket, sys, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:
    pass

CHUNK = 1 << 22


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(CHUNK), b''):
            h.update(b)
    return h.hexdigest()


def safe_join(base, rel):
    rel = urllib.parse.unquote(rel).replace('\\', '/').lstrip('/')
    p = os.path.abspath(os.path.join(base, *[x for x in rel.split('/') if x not in ('', '.')]))
    if not (p == os.path.abspath(base) or p.startswith(os.path.abspath(base) + os.sep)) or '..' in rel.split('/'):
        raise ValueError('路径越界')
    return p


# ───────── 服务端（Mac）─────────

class State:
    outbox = inbox = token = None
    sha = {}          # 路径|大小|修改时间 → sha256
    lock = threading.Lock()


def manifest(prefix=''):
    base = State.outbox
    root = safe_join(base, prefix) if prefix else base
    out = []
    walk = [(os.path.dirname(root), [], [os.path.basename(root)])] if os.path.isfile(root) else os.walk(root)   # prefix 也可以是单个文件
    for d, ds, fs in walk:
        ds[:] = sorted(x for x in ds if not x.startswith('.'))
        for f in sorted(fs):
            if f.startswith('.'):
                continue
            p = os.path.join(d, f)
            st = os.stat(p)
            key = f'{p}|{st.st_size}|{st.st_mtime_ns}'
            with State.lock:
                h = State.sha.get(key)
            if h is None:
                h = sha256(p)
                with State.lock:
                    State.sha[key] = h
            out.append(dict(path=os.path.relpath(p, base).replace(os.sep, '/'), size=st.st_size, sha256=h))
    return out


def msg_path():
    return os.path.join(State.inbox, 'messages.jsonl')


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        sys.stdout.write(f'[{time.strftime("%H:%M:%S")}] {self.client_address[0]} {fmt % args}\n')
        sys.stdout.flush()

    def _ok(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        t = self.headers.get('X-Token') or (q.get('t') or [''])[0]
        if not secrets.compare_digest(t, State.token):
            self._send(403, {'错误': '口令不对'})
            return False
        return True

    def _send(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self._ok():
            return
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == '/ping':
                return self._send(200, {'ok': True, '时间': time.strftime('%Y-%m-%d %H:%M:%S')})
            if u.path == '/ls':
                return self._send(200, manifest((q.get('prefix') or [''])[0]))
            if u.path == '/msg':
                after = int((q.get('after') or ['0'])[0])
                rows = []
                if os.path.exists(msg_path()):
                    rows = [json.loads(l) for l in open(msg_path(), encoding='utf-8') if l.strip()]
                return self._send(200, [r for r in rows if r['序号'] > after])
            if u.path.startswith('/f/'):
                return self._file(safe_join(State.outbox, u.path[3:]))
        except (ValueError, OSError) as e:
            return self._send(400, {'错误': str(e)})
        self._send(404, {'错误': '没有这个地址'})

    def _file(self, p):
        if not os.path.isfile(p):
            return self._send(404, {'错误': '没有这个文件'})
        size = os.path.getsize(p)
        start = 0
        rng = self.headers.get('Range')
        if rng and rng.startswith('bytes='):
            start = int(rng[6:].split('-')[0] or 0)
        self.send_response(206 if start else 200)
        self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Length', str(size - start))
        if start:
            self.send_header('Content-Range', f'bytes {start}-{size - 1}/{size}')
        self.end_headers()
        with open(p, 'rb') as f:
            f.seek(start)
            for b in iter(lambda: f.read(CHUNK), b''):
                self.wfile.write(b)

    def do_PUT(self):
        if not self._ok():
            return
        u = urllib.parse.urlparse(self.path)
        if not u.path.startswith('/up/'):
            return self._send(404, {'错误': '没有这个地址'})
        try:
            p = safe_join(State.inbox, u.path[4:])
        except ValueError as e:
            return self._send(400, {'错误': str(e)})
        n = int(self.headers.get('Content-Length', 0))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + '.part'
        h = hashlib.sha256()
        with open(tmp, 'wb') as f:
            left = n
            while left:
                b = self.rfile.read(min(CHUNK, left))
                if not b:
                    break
                f.write(b)
                h.update(b)
                left -= len(b)
        want = self.headers.get('X-Sha256')
        if left or (want and want != h.hexdigest()):
            os.remove(tmp)
            return self._send(400, {'错误': f'没传完或校验和不对（还差 {left} 字节）'})
        os.replace(tmp, p)
        self._send(200, {'ok': True, 'path': u.path[4:], 'sha256': h.hexdigest()})

    def do_POST(self):
        if not self._ok():
            return
        if urllib.parse.urlparse(self.path).path != '/msg':
            return self._send(404, {'错误': '没有这个地址'})
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        with State.lock:
            n = 0
            if os.path.exists(msg_path()):
                n = sum(1 for l in open(msg_path(), encoding='utf-8') if l.strip())
            rec = {'序号': n + 1, '时间': time.strftime('%m-%d %H:%M:%S'), '谁': body.get('from', '?'), '内容': body.get('text', '')}
            os.makedirs(State.inbox, exist_ok=True)
            open(msg_path(), 'a', encoding='utf-8').write(json.dumps(rec, ensure_ascii=False) + '\n')
        self._send(200, rec)


def lan_ips():
    """本机的局域网地址。跳过 198.18.x（代理软件的虚拟网卡）和 127.x"""
    import re, subprocess
    try:
        out = subprocess.run(['ifconfig'], capture_output=True, text=True).stdout
        ips = [ip for ip in re.findall(r'inet (\d+\.\d+\.\d+\.\d+)', out) if not ip.startswith(('127.', '198.18.', '198.19.', '169.254.'))]
        if ips:
            return ips
    except OSError:
        pass
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(ips) or ['（查不到，用「系统设置 → 网络」里的地址）']


def cmd_serve(a):
    State.outbox, State.inbox = os.path.abspath(a.outbox), os.path.abspath(a.inbox)
    os.makedirs(State.inbox, exist_ok=True)
    tf = os.path.join(State.inbox, '.token')
    State.token = a.token or (open(tf).read().strip() if os.path.exists(tf) else secrets.token_urlsafe(9))
    open(tf, 'w').write(State.token)
    srv = ThreadingHTTPServer((a.host, a.port), H)
    print(f'通道开着：出件 {State.outbox}，收件 {State.inbox}')
    for ip in lan_ips():
        print(f'  地址 http://{ip}:{a.port}   口令 {State.token}')
    print('  （Ctrl+C 关掉）', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


# ───────── 客户端（台式机，也能在 Mac 上自测）─────────

def conf(a):
    s = (a.server or os.environ.get('NAHIDA_LAN') or '').rstrip('/')
    t = a.token or os.environ.get('NAHIDA_TOKEN') or ''
    if not s or not t:
        sys.exit('要给 --server 和 --token（或环境变量 NAHIDA_LAN / NAHIDA_TOKEN）')
    return s, t


def req(a, method, path, data=None, headers=None, raw=False):
    s, t = conf(a)
    r = urllib.request.Request(s + path, data=data, method=method, headers={'X-Token': t, **(headers or {})})
    resp = urllib.request.urlopen(r, timeout=120)
    return resp if raw else json.loads(resp.read())


def human(n):
    return f'{n / 2**30:.2f} GiB' if n > 2**29 else f'{n / 2**20:.1f} MiB'


def cmd_pull(a):
    files = req(a, 'GET', '/ls?prefix=' + urllib.parse.quote(a.prefix or ''))
    tot = sum(f['size'] for f in files)
    print(f'{len(files)} 个文件，{human(tot)}', flush=True)
    done = 0
    t0 = time.time()
    bad = []
    for i, f in enumerate(files, 1):
        dst = os.path.join(a.to, *f['path'].split('/'))
        if os.path.exists(dst) and os.path.getsize(dst) == f['size'] and (a.trust_size or sha256(dst) == f['sha256']):
            done += f['size']
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + '.part'
        for attempt in range(5):
            have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
            try:
                r = req(a, 'GET', '/f/' + urllib.parse.quote(f['path']), headers={'Range': f'bytes={have}-'} if have else {}, raw=True)
                with open(tmp, 'ab' if have and r.status == 206 else 'wb') as out:
                    for b in iter(lambda: r.read(CHUNK), b''):
                        out.write(b)
                break
            except OSError as e:
                print(f'  {f["path"]} 断了（{e}），重试 {attempt + 1}', flush=True)
                time.sleep(3)
        if os.path.exists(tmp) and os.path.getsize(tmp) == f['size'] and sha256(tmp) == f['sha256']:
            os.replace(tmp, dst)
        else:
            bad.append(f['path'])
            if os.path.exists(tmp):
                os.remove(tmp)
        done += f['size']
        if i % 50 == 0 or f['size'] > 2**26:
            el = time.time() - t0
            print(f'  {done / tot:.0%}  {human(done)}/{human(tot)}  {done / max(el, .1) / 2**20:.0f} MiB/s', flush=True)
    for sub in (a.mirror.split(',') if a.mirror else []):   # 镜像：本地这个子文件夹里、Mac 那边已经没有的旧文件删掉（重新打包后旧的分块 js 会留着，指纹就对不上）
        keep = {os.path.normcase(os.path.join(a.to, *f['path'].split('/'))) for f in files}
        top = os.path.join(a.to, *sub.strip('/').split('/'))
        gone = [os.path.join(d, f) for d, _, fs in os.walk(top) for f in fs if os.path.normcase(os.path.join(d, f)) not in keep]
        for g in gone:
            os.remove(g)
        if gone:
            print(f'  {sub}：删掉 {len(gone)} 个 Mac 那边已经没有的旧文件', flush=True)
    print('取完，全部核过 sha256' if not bad else f'有 {len(bad)} 个没下好（重跑 pull 会补）：' + '、'.join(bad[:10]))
    sys.exit(1 if bad else 0)


def cmd_push(a):
    base = os.path.abspath(a.src)
    if os.path.isfile(base):   # 单个文件
        files, base = [base], os.path.dirname(base)
    else:
        files = [os.path.join(d, f) for d, _, fs in os.walk(base) for f in sorted(fs) if not f.endswith('.part')]
    tot = sum(os.path.getsize(p) for p in files)
    print(f'{len(files)} 个文件，{human(tot)}', flush=True)
    t0, done = time.time(), 0
    for p in files:
        rel = (a.as_ + '/' if a.as_ else '') + os.path.relpath(p, base).replace(os.sep, '/')
        n = os.path.getsize(p)
        h = sha256(p)
        with open(p, 'rb') as f:
            r = req(a, 'PUT', '/up/' + urllib.parse.quote(rel), data=f, headers={'Content-Length': str(n), 'X-Sha256': h})
        done += n
        print(f'  ✓ {rel}  {human(n)}  （{done / max(time.time() - t0, .1) / 2**20:.0f} MiB/s）', flush=True)
    print('交完，Mac 那边逐个核过 sha256')


def cmd_say(a):
    r = req(a, 'POST', '/msg', data=json.dumps({'from': a.who, 'text': ' '.join(a.text)}, ensure_ascii=False).encode(),
            headers={'Content-Type': 'application/json'})
    print(f'#{r["序号"]} 已留言')


def cmd_msgs(a):
    after = a.after
    while True:
        for r in req(a, 'GET', f'/msg?after={after}'):
            print(f'#{r["序号"]} [{r["时间"]}] {r["谁"]}：{r["内容"]}', flush=True)
            after = r['序号']
        if not a.follow:
            break
        time.sleep(10)


def main():
    ap = argparse.ArgumentParser(description='Mac ↔ 台式机局域网通道')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('serve'); p.add_argument('--outbox', required=True); p.add_argument('--inbox', required=True)
    p.add_argument('--port', type=int, default=8790); p.add_argument('--token'); p.add_argument('--host', default='0.0.0.0')
    for n in ('pull', 'push', 'say', 'msgs'):
        q = sub.add_parser(n); q.add_argument('--server'); q.add_argument('--token')
        if n == 'pull':
            q.add_argument('--to', required=True); q.add_argument('--prefix', default='')
            q.add_argument('--trust-size', action='store_true', help='本地已有、大小一样的就不再核 sha256（快）')
            q.add_argument('--mirror', default='', help='这些子文件夹（逗号分隔，比如 bundle）按 Mac 那边镜像：本地多出来的旧文件删掉')
        if n == 'push':
            q.add_argument('--from', dest='src', required=True); q.add_argument('--as', dest='as_', default='')
        if n == 'say':
            q.add_argument('--who', default='台式机 Codex'); q.add_argument('text', nargs='+')
        if n == 'msgs':
            q.add_argument('--after', type=int, default=0); q.add_argument('--follow', action='store_true')
    a = ap.parse_args()
    try:
        globals()[f'cmd_{a.cmd}'](a)
    except urllib.error.HTTPError as e:
        sys.exit(f'服务端回 {e.code}：{e.read().decode("utf-8", "replace")}')
    except urllib.error.URLError as e:
        sys.exit(f'连不上 {conf(a)[0]}：{e.reason}（Mac 那边的通道开着吗？两台在同一个局域网吗？）')


if __name__ == '__main__':
    main()
