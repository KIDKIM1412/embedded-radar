#!/usr/bin/env python3
"""Turn raw connector data into a curated, categorized product dataset."""
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = json.load(open(os.path.join(ROOT, 'data/repos.json')))
S = json.load(open(os.path.join(ROOT, 'data/study.json')))

CORE_TOPICS = {
    'embedded': 3, 'embedded-systems': 3, 'embedded-c': 3, 'embedded-cpp': 2,
    'rtos': 4, 'zephyr-rtos': 3, 'freertos': 3, 'microcontroller': 3,
    'microcontrollers': 3, 'mcu': 3, 'firmware': 3, 'bare-metal': 3,
    'esp32': 3, 'esp8266': 2, 'esp-idf': 2, 'stm32': 3, 'arm': 2,
    'arm-cortex-m': 2, 'risc-v': 2, 'riscv': 2, 'avr': 2, 'rp2040': 2,
    'tinyml': 4, 'embedded-ml': 4, 'edge-ai': 3, 'edge-machine-learning': 3,
    'on-device-ai': 3, 'embedded-ai': 4, 'tensorflow-lite-micro': 4,
    'tflite-micro': 3, 'quantization': 2, 'micropython': 3, 'circuitpython': 2,
    'arduino': 2, 'arduino-library': 2, 'platformio': 3, 'zephyr': 3,
    'embedded-rust': 4, 'rust-embedded': 4, 'no-std': 3, 'embassy': 3,
    'embedded-ui': 4, 'embedded-graphics': 4, 'lvgl': 4, 'display': 2,
    'iot': 2, 'lora': 2, 'lorawan': 2, 'mesh-networks': 2, 'mqtt': 2,
    'home-assistant': 1, 'esphome': 3, 'home-automation': 1, 'ros2': 2,
    'robotics': 1, 'bootloader': 2, 'hal': 2, 'driver': 1, 'gpio': 2,
    'i2c': 2, 'spi': 2, 'rtos-kernel': 3, 'real-time': 2, 'kernel': 1,
    'embedded-linux': 3, 'yocto': 2, 'buildroot': 2, 'autosar': 2,
    'awesome-list': 1, 'awesome': 1, 'learning': 1, 'debug': 1,
    'debugging': 1, 'tracing': 1, 'logging': 1, 'unit-testing': 2,
    'wasm': 1, 'webassembly': 1, 'sensor': 1, 'hmi': 2, 'gui': 1,
}
CORE_WORDS = [
    'embedded', 'rtos', 'microcontroller', 'firmware', 'bare-metal', 'bare metal',
    'esp32', 'stm32', 'mcu', 'tinyml', 'edge ai', 'on-device', 'zephyr',
    'freertos', 'risc-v', 'cortex-m', 'arduino', 'micropython', 'lvgl',
    'iot device', 'sensor', 'hardware', 'board', 'chip', 'firmware', 'hal',
]
EXCLUDE = [
    'clickhouse', 'funNLP', 'cs-video-courses', 'TDengine', 'simdjson',
    'timescaledb', 'nats-server', 'apisix', 'emqx', 'thingsboard', 'CasaOS',
    'DeepSpeech', 'HarmonyOS', 'memvid', 'FractalWorkspace', 'fractal',
    'nvdriver', 'velxio', 'picolm', 'pocketjs', 'EUI-NEO', 'BigMoeOnEdge',
    'OGAM', 'cosmo-edge', 'Clawdmeter', 'Clawd', 'HaleHound', 'adblock',
]
EXCLUDE_WORDS = ['database', 'data warehouse', 'message broker', 'api gateway',
                 'nlp toolkit', 'video courses', 'time-series', 'cloud-native']


def score(it):
    topics = [t.lower() for t in it.get('topics', [])]
    desc = (it.get('description') or '').lower()
    name = it['full_name'].lower()
    s = sum(CORE_TOPICS.get(t, 0) for t in topics)
    s = min(s, 14)
    s += sum(1 for w in CORE_WORDS if w in desc)
    s += sum(1.5 for w in CORE_WORDS if w in name)
    if any(e.lower() in name for e in EXCLUDE):
        s -= 10
    if any(w in desc for w in EXCLUDE_WORDS):
        s -= 3
    lang = it.get('language')
    if lang in ('C', 'C++', 'Rust', 'Zig', 'Verilog', 'Assembly'):
        s += 1.5
    return s


CATS = [
    ('ai', '嵌入式 AI / TinyML', ['tinyml', 'embedded-ml', 'edge-ai', 'edge-machine-learning',
        'on-device-ai', 'embedded-ai', 'tensorflow-lite-micro', 'tflite-micro',
        'quantization', 'deep-learning', 'machine-learning', 'neural', 'onnx',
        'inference', 'wake-word', 'speech-synthesis', 'text-to-speech',
        'object-detection', 'image-recognition', 'computer-vision', 'llm',
        'on-device', 'foundation-model', 'knowledge-distillation']),
    ('rtos', 'RTOS / 内核', ['rtos', 'zephyr-rtos', 'freertos', 'real-time', 'kernel',
        'nuttx', 'threadx', 'riot-os', 'riotos', 'ucos', 'microkernel',
        'scheduler', 'state-machine', 'active-object']),
    ('rust', 'Rust / 现代语言', ['embedded-rust', 'rust-embedded', 'no-std', 'embassy',
        'rust', 'zig', 'tinygo', 'micropython', 'circuitpython']),
    ('ui', '嵌入式 GUI / 显示', ['embedded-ui', 'embedded-graphics', 'lvgl', 'display',
        'hmi', 'e-ink-display', 'oled-display', 'tft-display', 'gui', 'graphics']),
    ('framework', '工具链 / 工程化', ['platformio', 'build-system', 'debugging', 'debug',
        'unit-testing', 'tracing', 'logging', 'package-manager', 'ide', 'cmake',
        'probe-rs', 'defmt', 'cmsis', 'bootloader', 'flash', 'compiler',
        'code-generator', 'codegenerator']),
    ('connectivity', '连接 / 物联网', ['lora', 'lorawan', 'mesh-networks', 'mqtt',
        'bluetooth-le', 'bluetooth', 'wifi', 'esphome', 'home-assistant',
        'home-automation', 'iot', 'knx', 'ethernet', 'networking']),
    ('firmware', '固件 / 设备', ['firmware', 'esp32', 'esp8266', 'stm32', 'arduino',
        '3d-printing', 'e-reader', 'eink', 'vacuum-robot', 'robot', 'drone',
        'flipperzero', 'smart-home', 'sonoff']),
    ('learning', '学习资源 / 精选', ['awesome', 'awesome-list', 'learning', 'course',
        'textbook', 'book', 'tutorial', 'courseware', 'learning-labs']),
]


def categorize(it):
    topics = [t.lower() for t in it.get('topics', [])]
    desc = (it.get('description') or '').lower()
    name = it['full_name'].lower()
    best, best_score = 'firmware', 0
    for key, label, kws in CATS:
        sc = sum(2 for k in kws if k in topics) + sum(0.6 for k in kws if k in desc)
        if key == 'learning' and ('awesome' in name or 'course' in name or 'book' in name):
            sc += 4
        if key == 'ai' and ('tinyml' in topics or 'embedded-ml' in topics or 'embedded-ai' in topics):
            sc += 5
        if sc > best_score:
            best, best_score = key, sc
    return best


kept = {}
for fn, it in R.items():
    sc = score(it)
    if sc >= 6 and it['stargazers_count'] >= 800:
        d = {
            'name': fn, 'short': fn.split('/')[-1], 'owner': fn.split('/')[0],
            'desc': (it.get('description') or '').strip()[:260],
            'stars': it['stargazers_count'], 'forks': it['forks_count'],
            'lang': it.get('language') or 'Other', 'topics': it.get('topics', [])[:10],
            'created': it['created_at'][:10], 'updated': it['updated_at'][:10],
            'issues': it['open_issues_count'], 'url': it['html_url'],
            'cat': categorize(it), 'score': round(sc, 1),
        }
        kept[fn] = d

print('kept', len(kept), 'of', len(R))
print(collections.Counter(d['cat'] for d in kept.values()))
for cat, label, _ in CATS:
    top = sorted([d for d in kept.values() if d['cat'] == cat], key=lambda x: -x['stars'])[:6]
    print(f'\n## {label} ({cat})')
    for d in top:
        print(f"  {d['stars']:7d} {d['name'][:45]:47s} {d['score']:5.1f}")

json.dump(list(kept.values()), open(os.path.join(ROOT, 'data/curated.json'), 'w'),
          ensure_ascii=False, indent=1)
PY = os.path.join(ROOT, 'data/curated.json')
print('\nsaved', PY)
