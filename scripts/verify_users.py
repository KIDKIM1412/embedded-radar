#!/usr/bin/env python3
"""Verify thought-leader accounts through GitHub connector search_users."""
import os, json, time, urllib.request

CFG = json.loads(os.environ['CODEBUDDY_MCP_CONFIG'])
G = CFG['mcpServers']['github']
H = {'Authorization': G['headers']['Authorization'], 'Content-Type': 'application/json',
     'Accept': 'application/json, text/event-stream',
     'X-WorkBuddy-MCP-Context': G['headers']['X-WorkBuddy-MCP-Context']}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_id = [100]


def call(tool, args):
    _id[0] += 1
    p = {"jsonrpc": "2.0", "id": _id[0], "method": "tools/call",
         "params": {"name": tool, "arguments": args}}
    try:
        raw = urllib.request.urlopen(
            urllib.request.Request(G['url'], data=json.dumps(p).encode(), headers=H),
            timeout=60).read().decode()
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith('data:'):
                line = line[5:].strip()
            if line.startswith('{'):
                d = json.loads(line)
                res = d.get('result', {})
                txt = '\n'.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
                return json.loads(txt)
    except Exception as e:
        return {'_error': str(e)[:150]}
    return {}


NAMES = """78 arendst raysan5 bblanchon kisvegabor songhan jonnor vitoplantamura
cpldcpu kartben dpgeorge japaric Dirbaio kaspar030 ruvnet nhivp iDoka armink
imKeYan cpq HarryR rokath Dobiasd bharathsudharsan
espressif zephyrproject-rtos lvgl RT-Thread mit-han-lab rust-embedded embassy-rs
probe-rs esp-rs platformio esphome meshtastic micropython eclipse-threadx
ariel-os harvard-edge cactus-compute RIOT-OS QuantumLeaps wled knurling-rs
Seeed-Studio google-ai-edge nasa apache Ampixa emlearn tinygo-org""".split()

out = {}
for n in NAMES:
    r = call('search_users', {'query': f'in:login {n}', 'perPage': 20})
    items = (r or {}).get('items', [])
    hit = None
    for it in items:
        if isinstance(it, dict) and it.get('login', '').lower() == n.lower():
            hit = it
            break
    if hit:
        out[hit['login']] = {'login': hit['login'], 'id': hit.get('id'),
                             'avatar': hit.get('avatar_url'), 'url': hit.get('profile_url')}
        print('OK  ', hit['login'])
    else:
        print('MISS', n, (r or {}).get('_error', ''), len(items))
    time.sleep(0.25)

json.dump(out, open(os.path.join(ROOT, 'data/leaders.json'), 'w'), ensure_ascii=False, indent=1)
print('SAVED', len(out))
