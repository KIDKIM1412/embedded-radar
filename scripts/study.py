#!/usr/bin/env python3
"""Deep-read flagship repos through GitHub connector; save compact study dataset."""
import os, json, time, urllib.request

CFG = json.loads(os.environ['CODEBUDDY_MCP_CONFIG'])
G = CFG['mcpServers']['github']
H = {'Authorization': G['headers']['Authorization'], 'Content-Type': 'application/json',
     'Accept': 'application/json, text/event-stream',
     'X-WorkBuddy-MCP-Context': G['headers']['X-WorkBuddy-MCP-Context']}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
os.makedirs(OUT, exist_ok=True)
_id = [10]


def call(tool, args, retries=2):
    _id[0] += 1
    p = {"jsonrpc": "2.0", "id": _id[0], "method": "tools/call",
         "params": {"name": tool, "arguments": args}}
    for a in range(retries):
        try:
            raw = urllib.request.urlopen(
                urllib.request.Request(G['url'], data=json.dumps(p).encode(), headers=H),
                timeout=90).read().decode()
            for line in raw.splitlines():
                line = line.strip()
                if line.startswith('data:'):
                    line = line[5:].strip()
                if not line.startswith('{'):
                    continue
                d = json.loads(line)
                if 'error' in d:
                    raise RuntimeError(str(d['error'])[:200])
                res = d.get('result', {})
                texts, resources = [], []
                for c in res.get('content', []):
                    if c.get('type') == 'text':
                        texts.append(c.get('text', ''))
                    elif c.get('type') == 'resource':
                        resources.append(c.get('resource', {}).get('text', ''))
                joined = '\n'.join(texts)
                # prefer embedded resource text (file contents)
                if resources:
                    return {'_resource': '\n'.join(resources)}
                try:
                    return json.loads(joined)
                except Exception:
                    return {'_raw': joined}
        except Exception as e:
            if a == retries - 1:
                return {'_error': str(e)[:200]}
            time.sleep(1)
    return None


REPOS = [
    'zephyrproject-rtos/zephyr', 'lvgl/lvgl', '78/xiaozhi-esp32',
    'cactus-compute/cactus', 'ariel-os/ariel-os', 'mit-han-lab/tinyengine',
    'esphome/esphome', 'tinygo-org/tinygo', 'emlearn/emlearn',
    'platformio/platformio-core', 'meshtastic/firmware', 'harvard-edge/cs249r_book',
    'arendst/Tasmota', 'nhivp/Awesome-Embedded', 'wled/WLED',
    'ruvnet/RuView', 'Ampixa/sanoTTS', 'vitoplantamura/OnnxStream',
]

study = {}
for fn in REPOS:
    o, r = fn.split('/')
    entry = {}
    rd = call('get_file_contents', {'owner': o, 'repo': r, 'path': 'README.md'})
    txt = (rd or {}).get('_resource', '')
    if txt:
        entry['readme_head'] = txt[:6000]
        entry['readme_len'] = len(txt)
    root = call('get_file_contents', {'owner': o, 'repo': r, 'path': '/'})
    if isinstance(root, dict) and '_resource' in root:
        try:
            entry['root'] = [x.get('name') for x in json.loads(root['_resource'])]
        except Exception:
            pass
    elif isinstance(root, list):
        entry['root'] = [x.get('name') for x in root][:60]
    rel = call('get_latest_release', {'owner': o, 'repo': r})
    if isinstance(rel, dict) and rel.get('tag_name'):
        entry['release'] = {'tag': rel.get('tag_name'), 'published': rel.get('published_at'),
                            'name': rel.get('name')}
    cm = call('list_commits', {'owner': o, 'repo': r, 'perPage': 5})
    if isinstance(cm, list):
        entry['recent_authors'] = [c.get('author', {}).get('login') if isinstance(c.get('author'), dict) else None
                                   for c in cm if c]
        entry['recent_dates'] = [c.get('commit', {}).get('author', {}).get('date') for c in cm[:3] if c]
    study[fn] = entry
    print(f'{fn:38s} readme={entry.get("readme_len",0):6d} root={len(entry.get("root",[]))} '
          f'rel={bool(entry.get("release"))} commits={bool(entry.get("recent_dates"))}')
    time.sleep(0.3)

with open(os.path.join(OUT, 'study.json'), 'w') as f:
    json.dump(study, f, ensure_ascii=False, indent=1)
print('SAVED study.json')
