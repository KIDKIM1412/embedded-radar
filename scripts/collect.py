#!/usr/bin/env python3
"""Batch collector: GitHub connector (local MCP proxy) -> structured dataset."""
import os, json, time, urllib.request, urllib.error

CFG = json.loads(os.environ['CODEBUDDY_MCP_CONFIG'])
G = CFG['mcpServers']['github']
URL = G['url']
HEADERS = {
    'Authorization': G['headers']['Authorization'],
    'Content-Type': 'application/json',
    'Accept': 'application/json, text/event-stream',
    'X-WorkBuddy-MCP-Context': G['headers']['X-WorkBuddy-MCP-Context'],
}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
os.makedirs(OUT, exist_ok=True)
_id = [0]


def call(tool, args, retries=3):
    _id[0] += 1
    payload = {"jsonrpc": "2.0", "id": _id[0], "method": "tools/call",
               "params": {"name": tool, "arguments": args}}
    for attempt in range(retries):
        try:
            req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=HEADERS)
            raw = urllib.request.urlopen(req, timeout=90).read().decode()
            for line in raw.splitlines():
                line = line.strip()
                if line.startswith('data:'):
                    line = line[5:].strip()
                if not line.startswith('{'):
                    continue
                d = json.loads(line)
                if 'error' in d:
                    raise RuntimeError(str(d['error'])[:300])
                res = d.get('result', {})
                content = res.get('content', [])
                texts = [c.get('text', '') for c in content if c.get('type') == 'text']
                joined = '\n'.join(texts)
                if joined.startswith('failed') or joined.startswith('Error'):
                    raise RuntimeError(joined[:300])
                try:
                    return json.loads(joined)
                except Exception:
                    return {'raw': joined}
        except Exception as e:
            if attempt == retries - 1:
                print(f'  !! {tool} {args} -> {e}')
                return None
            time.sleep(1.5 * (attempt + 1))
    return None


QUERIES = [
    ('rtos',            'topic:rtos stars:>1000'),
    ('embedded',        'topic:embedded stars:>1000'),
    ('embedded_systems','topic:embedded-systems stars:>1000'),
    ('tinyml',          'topic:tinyml stars:>300'),
    ('edge_ai',         'topic:edge-ai stars:>1000'),
    ('embedded_ai',     'topic:embedded-ai stars:>200'),
    ('embedded_rust',   'topic:embedded-rust stars:>300'),
    ('rust_embedded',   'topic:rust-embedded stars:>300'),
    ('no_std',          'topic:no-std stars:>1000'),
    ('esp32',           'topic:esp32 stars:>2000'),
    ('stm32',           'topic:stm32 stars:>1000'),
    ('riscv',           'topic:risc-v stars:>1000'),
    ('firmware',        'topic:firmware stars:>2000'),
    ('mcu',             'topic:microcontroller stars:>1000'),
    ('embedded_linux',  'topic:embedded-linux stars:>300'),
    ('zephyr',          'topic:zephyr-rtos stars:>100'),
    ('freertos',        'topic:freertos stars:>1000'),
    ('embedded_ui',     'topic:embedded-ui stars:>500'),
    ('lvgl',            'topic:lvgl stars:>300'),
    ('iot',             'topic:iot stars:>5000'),
    ('awesome_embedded','awesome embedded stars:>1000 in:name,description'),
    ('embedded_name',   'embedded in:name stars:>5000'),
    ('ros2',            'topic:ros2 stars:>1000'),
    ('tflite_micro',    'topic:tensorflow-lite-micro stars:>100'),
    ('mcp_embedded',    'topic:mcp esp32 stars:>500'),
]

repos = {}
for tag, q in QUERIES:
    r = call('search_repositories', {'query': q, 'sort': 'stars', 'order': 'desc', 'perPage': 100})
    items = (r or {}).get('items', [])
    for it in items:
        fn = it.get('full_name')
        if fn and fn not in repos:
            it['_tags'] = [tag]
            repos[fn] = it
        elif fn:
            repos[fn]['_tags'].append(tag)
    print(f'{tag:18s} {len(items):4d} items, total={len(repos)}')
    time.sleep(0.35)

with open(os.path.join(OUT, 'repos.json'), 'w') as f:
    json.dump(repos, f, ensure_ascii=False, indent=1)
print('SAVED repos:', len(repos))

# Users: keyword + follower-ranked
USER_QUERIES = [
    'followers:>3000 embedded', 'followers:>2000 firmware', 'followers:>2000 microcontroller',
    'followers:>3000 rust embedded', 'followers:>2000 esp32', 'followers:>2000 rtos',
    'followers:>2000 tinyml', 'followers:>2000 robotics', 'followers:>5000 arduino',
]
users = {}
for q in USER_QUERIES:
    r = call('search_users', {'query': q, 'sort': 'followers', 'order': 'desc', 'perPage': 30})
    items = (r or {}).get('items', [])
    for it in items:
        if isinstance(it, dict) and it.get('login'):
            users[it['login']] = it
    print(f'users {q:32s} {len(items):3d}, total={len(users)}')
    time.sleep(0.35)
with open(os.path.join(OUT, 'users.json'), 'w') as f:
    json.dump(users, f, ensure_ascii=False, indent=1)
print('SAVED users:', len(users))

# Core maintainers of flagship repos
FLAGSHIPS = [
    'zephyrproject-rtos/zephyr', 'lvgl/lvgl', 'RT-Thread/rt-thread', 'esphome/esphome',
    'wled/WLED', 'arendst/Tasmota', '78/xiaozhi-esp32', 'tinygo-org/tinygo',
    'ariel-os/ariel-os', 'mit-han-lab/tinyengine', 'QuantumLeaps/qpc',
    'meshtastic/firmware', 'platformio/platformio-core', 'bblanchon/ArduinoJson',
    'raysan5/raylib', 'emlearn/emlearn', 'apache/nuttx', 'eclipse-threadx/threadx',
]
collabs = {}
for fn in FLAGSHIPS:
    o, rname = fn.split('/')
    r = call('list_repository_collaborators', {'owner': o, 'repo': rname, 'perPage': 100})
    items = r if isinstance(r, list) else (r or {}).get('items', (r or {}).get('collaborators', []))
    names = []
    for it in items or []:
        if isinstance(it, dict) and it.get('login'):
            names.append(it['login'])
            users.setdefault(it['login'], it)
    collabs[fn] = names
    print(f'collab {fn:38s} {len(names)}')
    time.sleep(0.35)
with open(os.path.join(OUT, 'collaborators.json'), 'w') as f:
    json.dump(collabs, f, ensure_ascii=False, indent=1)
print('DONE')
