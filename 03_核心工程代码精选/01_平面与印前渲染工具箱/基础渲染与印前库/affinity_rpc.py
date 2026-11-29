"""Minimal stdio client for the local Affinity MCP bridge. Usage: rpc.py '<json list of {method, params}>'"""
import subprocess, json, sys, os, select
env = dict(os.environ, AFFINITY_MCP_SSE_URL='http://[::1]:6767/sse', AFFINITY_MCP_PROTOCOL_VERSION='2025-11-25')
p = None
def _start():
    global p
    p = subprocess.Popen(['/opt/homebrew/bin/node', os.path.expanduser('<Codex配置目录>/mcp/affinity/affinity-codex-bridge.mjs')],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1, env=env)
seq = 0
def request(method, params=None, timeout=90):
    global seq
    seq += 1
    msg = {'jsonrpc': '2.0', 'id': seq, 'method': method}
    if params is not None: msg['params'] = params
    p.stdin.write(json.dumps(msg) + '\n'); p.stdin.flush()
    while True:
        if not select.select([p.stdout], [], [], timeout)[0]: raise TimeoutError(method)
        line = p.stdout.readline()
        if not line: raise RuntimeError('bridge closed')
        data = json.loads(line)
        if data.get('id') == seq: return data
def run(items):
    out = []
    _start()
    try:
        request('initialize', {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'claude-code', 'version': '1.0'}})
        p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n'); p.stdin.flush()
        for it in items: out.append(request(it['method'], it.get('params')))
    finally:
        p.terminate()
    return out
if __name__ == '__main__':
    src = sys.argv[1]
    items = json.load(open(src)) if os.path.exists(src) else json.loads(src)
    for r in run(items): print(json.dumps(r, ensure_ascii=False))
