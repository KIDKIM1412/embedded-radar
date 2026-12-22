#!/usr/bin/env python3
"""Assemble the product's data layer from verified connector datasets."""
import json, os, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = ROOT
os.makedirs(os.path.join(APP, 'scripts'), exist_ok=True)
P = json.load(open(os.path.join(ROOT, 'data/curated.json')))
S = json.load(open(os.path.join(ROOT, 'data/study.json')))
L = json.load(open(os.path.join(ROOT, 'data/leaders.json'))) if os.path.exists(os.path.join(ROOT, 'data/leaders.json')) else {}

# ---- manual corrections so flagship projects land in the right lane ----
OVERRIDE_CAT = {
    'nhivp/Awesome-Embedded': 'learning', 'harvard-edge/cs249r_book': 'learning',
    '78/xiaozhi-esp32': 'ai', 'ruvnet/RuView': 'ai', 'Ampixa/sanoTTS': 'ai',
    'cactus-compute/cactus': 'ai', 'google-ai-edge/LiteRT-LM': 'ai',
    'mit-han-lab/tinyengine': 'ai', 'mit-han-lab/mcunet': 'ai',
    'vitoplantamura/OnnxStream': 'ai', 'emlearn/emlearn': 'ai',
    'rokath/trice': 'framework', 'ARMmbed/DAPLink': 'framework',
    'cpq/bare-metal-programming-guide': 'learning',
    'rust-embedded/awesome-embedded-rust': 'learning',
    'imKeYan/EmbedBooks': 'learning', 'iDoka/awesome-embedded-software': 'learning',
    'tinygo-org/tinygo': 'rust', 'micropython/micropython': 'rust',
    'esphome/esphome': 'connectivity', 'meshtastic/firmware': 'connectivity',
    'lvgl/lvgl': 'ui', 'raysan5/raylib': 'ui',
    'ariel-os/ariel-os': 'rust', 'embassy-rs/embassy': 'rust',
    'zephyrproject-rtos/zephyr': 'rtos', 'RT-Thread/rt-thread': 'rtos',
    'apache/nuttx': 'rtos', 'eclipse-threadx/threadx': 'rtos',
    'nasa/fprime': 'rtos', 'tock/tock': 'rtos', 'RIOT-OS/RIOT': 'rtos',
}
# curated editorial notes for benchmarks (hand-written from README deep-read)
NOTES = {
    'zephyrproject-rtos/zephyr': '新一代可扩展、安全优先的 RTOS：设备树 + Kconfig + 统一驱动模型，覆盖多架构，Linux 基金会治理，是「RTOS 平台化」的标杆。',
    'RT-Thread/rt-thread': '国产 IoT RTOS 代表，内核 + 组件生态 + 软件包体系完整，Cortex-M / RISC-V 全覆盖，社区与产业落地都很强。',
    '78/xiaozhi-esp32': '把大模型与 MCP 协议搬进 ESP32：设备端 MCP 控制外设、云端 MCP 扩展能力，171 种板型构建矩阵、ESP-IDF 6.x、39 种界面语言。',
    'lvgl/lvgl': '零依赖嵌入式 GUI，典型 UI 仅需约 100kB RAM；v9 起用 XML 声明式构建 UI，配 Pro 编辑器、Figma 导入与 AI 集成。',
    'cactus-compute/cactus': '2026 年新锐：亚 50MB 的端侧 Agent 引擎，一个 pip 包跑文本/语音/视觉，tool calling 与结构化抽取是一等公民。',
    'ariel-os/ariel-os': '从零用 Rust 构建的 IoT OS：整合 Embassy / esp-hal / defmt / probe-rs，再补齐抢占式多核调度与 laze 元构建系统。',
    'mit-han-lab/tinyengine': 'MCUNet 的推理引擎，算法-系统协同设计；代码生成 + 分块推理，把深度学习和片上训练压进 256KB 内存。',
    'emlearn/emlearn': 'Python 训练 → 可移植 C99：无动态分配、单头文件、最小 2kB FLASH / 50B RAM，同时打包成 Arduino / Zephyr / MicroPython 模块。',
    'Ampixa/sanoTTS': '把神经 TTS 压到 8,979 参数（2.8KB，塞进一个二维码）；ESP32-S3 上 RTF 0.383，靠 Xtensa SIMD 内核实现 2.6 倍实时。',
    'vitoplantamura/OnnxStream': '轻量 C++ ONNX 推理：在树莓派 Zero 2 / 298MB 内存上跑 SDXL，也能跑 Mistral 7B，支持 WASM 与 Python/C#/JS 绑定。',
    'esphome/esphome': '用 YAML 声明式描述固件，自动生成 C++ 并 OTA，把「配置即固件」做成了生态标准。',
    'tinygo-org/tinygo': '基于 LLVM 的 Go 编译器，让 Go 跑进 MCU 与 WASM，是「现代语言下沉」的关键基础设施。',
    'platformio/platformio-core': '跨板卡、跨框架的统一构建/依赖/测试/调试入口，嵌入式工程化的事实标准之一。',
    'micropython/micropython': '在 MCU 上跑 Python，把嵌入式开发门槛降到脚本级，生态与板上外设支持极广。',
    'arendst/Tasmota': 'ESP8266/ESP32 通用固件：WebUI 配置、OTA、MQTT/HTTP/KNX、规则与定时器，全部本地控制。',
    'meshtastic/firmware': 'LoRa 离线组网固件，把 ESP32/nRF52/RP2040 变成去中心化通信节点，硬件抽象与设备矩阵做得极好。',
    'nhivp/Awesome-Embedded': '嵌入式领域最系统的精选清单：从裸机、RTOS、AUTOSAR 到嵌入式 AI 与 GUI，是学习路径的地图。',
    'harvard-edge/cs249r_book': '哈佛 CS249r《Machine Learning Systems》开源教材，四卷覆盖从基础、扩展到 Agentic AI 与 Physical AI。',
    'wled/WLED': 'ESP32 灯带控制固件，Web/API/集成生态完善，是「小而美固件产品化」的范本。',
    'ruvnet/RuView': '用普通 WiFi 信号做空间智能与体征监测，无需摄像头；Rust + ESP32 固件 + MCP，代表 2026 感知类新方向。',
    'embassy-rs/embassy': 'Rust 异步嵌入式框架，await 化的外设与低功耗调度，是现代 Rust 嵌入式的执行层基石。',
}

CAT_LABEL = {
    'ai': '嵌入式 AI / TinyML', 'rtos': 'RTOS / 内核', 'rust': 'Rust / 现代语言',
    'ui': '嵌入式 GUI / 显示', 'framework': '工具链 / 工程化',
    'connectivity': '连接 / 物联网', 'firmware': '固件 / 设备', 'learning': '学习资源 / 精选',
}
CAT_DESC = {
    'ai': '模型压缩、量化、端侧推理与 Agent 下沉到 MCU',
    'rtos': '实时内核、调度、驱动模型与系统治理',
    'rust': '内存安全语言与异步运行时进入资源受限设备',
    'ui': '小内存图形栈、声明式 UI 与显示驱动',
    'framework': '构建、调试、追踪、测试与发布工程化',
    'connectivity': '无线协议、Mesh、配置化固件与设备联网',
    'firmware': '可直接烧录使用的设备固件与产品化实践',
    'learning': '课程、教材、精选清单与系统化学习路径',
}

TODAY = datetime.date(2026, 12, 22)
for p in P:
    p['cat'] = OVERRIDE_CAT.get(p['name'], p['cat'])
    p['note'] = NOTES.get(p['name'], '')
    up = datetime.date.fromisoformat(p['updated'])
    p['fresh'] = (TODAY - up).days
    p['new26'] = p['created'] >= '2026-01-01'
    # radar score: relevance + scale(log stars) + freshness + momentum of new repos
    import math
    # relevance + scale + freshness + momentum, with an editorial boost for
    # projects that were actually deep-read (README/tree/release/commits)
    p['radar'] = round(min(14, p['score']) * 1.8 + math.log10(p['stars'] + 1) * 8
                       + max(0, 14 - p['fresh']) * 0.2 + (4 if p['new26'] else 0)
                       + (7 if p['note'] else 0), 1)

P.sort(key=lambda x: -x['radar'])

# ---------- deep dives ----------
DEEP_NOTES = {
    'zephyrproject-rtos/zephyr': ('设备树 + Kconfig、统一驱动模型、多架构可移植、安全与 SBOM 治理',
        '把「配置」从代码里抽出来，用设备树描述硬件、Kconfig 裁剪功能，是大型 RTOS 平台化的关键范式。'),
    'lvgl/lvgl': ('零外部依赖、约 100kB RAM 起步、XML 声明式 UI、多语言文档与 SBOM/SECURITY',
        '一个库覆盖 MCU 到 MPU；v9 用 LVML(XML) + Pro 编辑器把 UI 开发从手写 C 变成声明式工作流。'),
    '78/xiaozhi-esp32': ('设备端 MCP + 云端 MCP 双通道、ESP-SR 离线唤醒、Opus 音频流、171 板型矩阵',
        'AGENTS.md / CONTRIBUTING / docs / 每芯片 sdkconfig 矩阵：把「AI 设备」做成可规模化维护的工程。'),
    'cactus-compute/cactus': ('亚 50MB 引擎、按需下载权重、tool calling 一等公民、llms.txt',
        '把 Agent 能力做成 pip 一行安装的端侧运行时，llms.txt 专门为 LLM 消费者写文档，是 2026 新范式。'),
    'ariel-os/ariel-os': ('整合 Embassy/esp-hal/defmt/probe-rs，补齐抢占式多核调度、laze 元构建',
        '创新不在重写轮子，而在「集成异构 crate + 补上 OS 层缺失能力」，GOVERNANCE/ROADMAP/supply-chain 齐全。'),
    'mit-han-lab/tinyengine': ('算法-系统协同设计、推理代码生成、分块推理、256KB 片上训练',
        'TinyNAS 与 TinyEngine 协同搜索与执行，证明了「模型结构必须和内存调度一起设计」。'),
    'esphome/esphome': ('YAML 声明固件、组件化、自动生成 C++、OTA',
        '把嵌入式开发变成配置驱动，降低设备定制门槛并沉淀出巨大组件生态。'),
    'tinygo-org/tinygo': ('LLVM 后端、MCU/WASM/WASI 多目标、外设驱动库',
        '现代语言下沉 MCU 的编译器基础设施路径，与 Rust 生态形成对照。'),
    'emlearn/emlearn': ('Python 训练转 C99、无动态分配、单头文件、多形态打包、模型验证工具',
        '「训练侧高级语言 + 部署侧纯 C」的清晰分层，且自带成本估算与正确性验证，工程完备度极高。'),
    'platformio/platformio-core': ('统一构建/包管理/测试/调试、跨框架板卡抽象',
        '把碎片化的工具链收敛成一个入口，是嵌入式 DevOps 的底座。'),
    'meshtastic/firmware': ('LoRa Mesh、跨平台硬件抽象、设备变体矩阵',
        '一个固件覆盖 ESP32/nRF52/RP2040/STM32，硬件适配层与变体管理值得抄。'),
    'harvard-edge/cs249r_book': ('四卷开源教材、MLSys 到 Physical AI 的完整体系',
        '把端侧 AI 从「调参技巧」上升为系统学科，是深度学习嵌入式最好的理论地图。'),
    'arendst/Tasmota': ('WebUI 配置、OTA、MQTT/HTTP/KNX、规则引擎',
        '面向终端用户的固件产品化：零编译即可配置使用，本地控制优先。'),
    'nhivp/Awesome-Embedded': ('按主题分层的精选清单，覆盖裸机到 AI/GUI/AUTOSAR',
        '领域知识的结构化索引，学习路线设计的直接依据。'),
    'wled/WLED': ('Web 配置、丰富集成生态、持续多年的活跃迭代',
        '「单一功能做到极致 + 开放集成面」的固件产品范本。'),
    'ruvnet/RuView': ('WiFi 信道状态感知、Rust 实现、ESP32 固件 + MCP + Web',
        '不用摄像头也能做空间智能：传感方式创新 + 全栈一体化交付。'),
    'Ampixa/sanoTTS': ('8,979 参数二维码级 TTS、SIMD 内核、MCU/WASM/npm/pypi/ESPHome 多形态发布',
        '极致量化与跨平台发布矩阵，把「小」做成了产品竞争力。'),
    'vitoplantamura/OnnxStream': ('流式权重加载、注意力切片与量化、WASM 与多语言绑定',
        '用「时间换内存」在极小 RAM 上跑大模型，是边缘推理的经典系统技巧。'),
}
deep = []
for fn, e in S.items():
    head, why = DEEP_NOTES.get(fn, ('', ''))
    deep.append({
        'name': fn, 'stars': next((p['stars'] for p in P if p['name'] == fn), 0),
        'release': (e.get('release') or {}).get('tag'),
        'published': ((e.get('release') or {}).get('published') or '')[:10],
        'last_commit': (e.get('recent_dates') or [''])[0][:10],
        'authors': [a for a in (e.get('recent_authors') or []) if a][:5],
        'root': (e.get('root') or [])[:22],
        'readme_len': e.get('readme_len', 0),
        'head': head, 'why': why,
    })
deep.sort(key=lambda x: -x['stars'])

# ---------- leaders ----------
LEADER_META = [
    ('78', 'person', 'AI 设备 / MCP', 'xiaozhi-esp32', '把大模型与 MCP 协议搬进 ESP32 的代表作者'),
    ('arendst', 'person', '固件产品化', 'Tasmota', 'Tasmota 固件作者，本地优先的智能家居固件范本'),
    ('raysan5', 'person', '图形 / 游戏库', 'raylib', 'raylib 作者，极简 C 图形编程的倡导者'),
    ('bblanchon', 'person', '嵌入式库', 'ArduinoJson', 'ArduinoJson 作者，资源受限环境下的 JSON 库范本'),
    ('kisvegabor', 'person', '嵌入式 GUI', 'lvgl', 'LVGL 核心维护者，声明式嵌入式 UI 推动者'),
    ('songhan', 'person', 'TinyML / 模型压缩', 'tinyengine', 'MIT HAN Lab 负责人，MCUNet / TinyEngine 作者'),
    ('jonnor', 'person', 'TinyML 工程化', 'emlearn', 'emlearn 作者，Python 训练转 C99 推理'),
    ('vitoplantamura', 'person', '边缘推理', 'OnnxStream', 'OnnxStream 作者，极小内存跑 SDXL / LLM'),
    ('cpldcpu', 'person', '低比特神经网络', 'BitNetMCU', '在 CH32V003 等低端 MCU 上做量化 NN'),
    ('kartben', 'person', 'TinyML / Zephyr', 'artificial-nose', 'Edge Impulse / Zephyr 生态活跃开发者'),
    ('dpgeorge', 'person', '嵌入式运行时', 'micropython', 'MicroPython 创造者'),
    ('japaric', 'person', 'Rust 嵌入式', 'rust-embedded', 'Embedded Rust 先驱与布道者'),
    ('Dirbaio', 'person', 'Rust 异步嵌入式', 'embassy', 'Embassy 异步嵌入式框架核心作者'),
    ('nhivp', 'person', '知识索引', 'Awesome-Embedded', '嵌入式领域最系统精选清单维护者'),
    ('armink', 'person', '嵌入式组件', 'EasyFlash', 'RT-Thread 生态与轻量存储组件作者'),
    ('rokath', 'person', '调试追踪', 'trice', '超轻量实时日志/追踪工具作者'),
    ('espressif', 'org', '芯片 / SDK', 'arduino-esp32', 'ESP32 系列官方开源 SDK 与开发框架'),
    ('zephyrproject-rtos', 'org', 'RTOS', 'zephyr', 'Linux 基金会旗下 Zephyr RTOS 官方组织'),
    ('lvgl', 'org', '嵌入式 GUI', 'lvgl', 'LVGL 图形库官方组织'),
    ('RT-Thread', 'org', 'RTOS', 'rt-thread', '国产 IoT RTOS 官方组织'),
    ('mit-han-lab', 'org', 'TinyML 研究', 'tinyengine', 'MIT 韩松实验室，端侧高效 AI 源头之一'),
    ('rust-embedded', 'org', 'Rust 嵌入式', 'awesome-embedded-rust', 'Embedded Rust 官方工作组与资源索引'),
    ('embassy-rs', 'org', 'Rust 异步', 'embassy', 'Rust 异步嵌入式执行框架'),
    ('probe-rs', 'org', '调试工具链', 'probe-rs', '现代嵌入式调试/烧录工具链'),
    ('platformio', 'org', '工程化', 'platformio-core', '跨平台嵌入式构建与包管理'),
    ('esphome', 'org', '配置化固件', 'esphome', 'YAML 声明式固件生态'),
    ('meshtastic', 'org', 'LoRa Mesh', 'firmware', '开源离网 Mesh 通信固件'),
    ('ariel-os', 'org', 'Rust OS', 'ariel-os', '内存安全低功耗 IoT 操作系统'),
    ('harvard-edge', 'org', '教材 / 研究', 'cs249r_book', '哈佛 Edge Computing 与 MLSys 教材团队'),
    ('cactus-compute', 'org', '端侧 Agent', 'cactus', '亚 50MB 端侧智能引擎'),
    ('google-ai-edge', 'org', '端侧推理', 'LiteRT-LM', 'Google 端侧 AI 运行时与模型工具'),
    ('esp-rs', 'org', 'Rust + ESP', 'esp-hal', 'ESP32 的 Rust HAL 与工具链'),
]

def avatar(login):
    v = L.get(login) or L.get(login.lower())
    if v and v.get('avatar'):
        return v['avatar']
    return f'https://github.com/{login}.png?size=160'

leaders = []
for login, kind, field, rep, why in LEADER_META:
    stars = next((p['stars'] for p in P if p['short'].lower() == rep.lower()
                  or p['name'].lower().endswith('/' + rep.lower())), 0)
    leaders.append({'login': login, 'kind': kind, 'field': field, 'rep': rep,
                    'repStars': stars, 'why': why, 'avatar': avatar(login),
                    'url': f'https://github.com/{login}',
                    'verified': login in L or login.lower() in L})

# ---------- insights & learning path ----------
INSIGHTS = [
    {'no': '01', 'tag': 'AI 下沉', 'title': '从 TinyML 到「端侧 Agent」：模型不再是终点，能力编排才是',
     'body': '2023 年前的关键词是量化与推理引擎；2026 年的高增长项目（cactus 15.6k、xiaozhi-esp32 34.9k、RuView 109k）把 tool calling、MCP、语音/视觉多模态直接做进设备。端侧不再只输出分类结果，而是成为 Agent 可调用的「物理世界外设」。',
     'evidence': ['cactus-compute/cactus', '78/xiaozhi-esp32', 'ruvnet/RuView', 'Ampixa/sanoTTS']},
    {'no': '02', 'tag': '极致内存', 'title': '内存预算驱动算法-系统协同设计，而非事后裁剪',
     'body': 'tinyengine 用代码生成 + 分块推理把训练压进 256KB；sanoTTS 把 8,979 个权重塞进一个二维码；OnnxStream 用流式权重加载和注意力切片在 298MB 内存跑 SDXL。共同点：模型结构、算子内核、内存调度必须一起设计。',
     'evidence': ['mit-han-lab/tinyengine', 'Ampixa/sanoTTS', 'vitoplantamura/OnnxStream', 'emlearn/emlearn']},
    {'no': '03', 'tag': '内存安全', 'title': 'Rust 从「能跑」走向「成体系」：集成优于重写',
     'body': 'ariel-os 的做法很有代表性：不重写 Embassy / esp-hal / defmt / probe-rs，而是集成这些异构 crate，再补齐抢占式多核调度、可移植外设 API 与 laze 元构建系统，做出 C 系 RTOS 才有的 batteries-included 体验。',
     'evidence': ['ariel-os/ariel-os', 'embassy-rs/embassy', 'tock/tock', 'rust-embedded/awesome-embedded-rust']},
    {'no': '04', 'tag': '工程化', 'title': '配置化、声明式与矩阵化，是嵌入式项目规模化的分水岭',
     'body': 'Zephyr 的设备树 + Kconfig、ESPHome 的 YAML 固件、LVGL v9 的 XML UI、xiaozhi 的 171 板型 sdkconfig 矩阵，都在做同一件事：把硬件差异从代码里抽出去，用配置与代码生成管理变体。',
     'evidence': ['zephyrproject-rtos/zephyr', 'esphome/esphome', 'lvgl/lvgl', '78/xiaozhi-esp32']},
    {'no': '05', 'tag': '产品化', 'title': '优秀嵌入式项目的共同产品素质：零依赖、单入口、多形态发布、给机器读的文档',
     'body': 'emlearn 单头文件 + Arduino/Zephyr/MicroPython 三形态打包；LVGL 零外部依赖且文档多语言；cactus 一行 pip 安装并提供 llms.txt；xiaozhi 提供 AGENTS.md。降低接入成本与「让 AI 也能读懂项目」，正在成为新的工程标准。',
     'evidence': ['emlearn/emlearn', 'lvgl/lvgl', 'cactus-compute/cactus', '78/xiaozhi-esp32']},
]

PATH = [
    {'stage': '01', 'title': '裸机与 C 基本功', 'sub': '看得懂寄存器、中断、链接脚本与内存布局',
     'repos': ['cpq/bare-metal-programming-guide', 'QuantumLeaps/modern-embedded-programming-course', 'nhivp/Awesome-Embedded'],
     'do': '从零点亮一块 Cortex-M 板子：不用任何框架写启动代码、GPIO 中断与 SysTick 调度，再用 trice 做实时日志。'},
    {'stage': '02', 'title': 'RTOS 与驱动模型', 'sub': '理解调度、同步、设备树与可移植 HAL',
     'repos': ['zephyrproject-rtos/zephyr', 'RT-Thread/rt-thread', 'apache/nuttx'],
     'do': '在 Zephyr 上用设备树 + Kconfig 裁剪一个多线程采集固件，对比 RT-Thread 的组件/软件包体系。'},
    {'stage': '03', 'title': '现代语言与工程化', 'sub': 'Rust / 异步 / 调试工具链 / CI 矩阵',
     'repos': ['embassy-rs/embassy', 'ariel-os/ariel-os', 'probe-rs/probe-rs', 'platformio/platformio-core'],
     'do': '用 Embassy 写异步传感器采集，接 defmt + probe-rs 做日志与烧录，再用 PlatformIO 或 laze 管理多变体构建。'},
    {'stage': '04', 'title': '端侧 AI 与产品化', 'sub': '量化、代码生成、设备端 MCP 与多形态发布',
     'repos': ['emlearn/emlearn', 'mit-han-lab/tinyengine', '78/xiaozhi-esp32', 'cactus-compute/cactus'],
     'do': '训练一个关键词/ anomaly 模型转成 C99 部署到 MCU，再把它包装成 MCP 工具，让上层 Agent 能调用真实硬件能力。'},
]

BLUEPRINT = {
    'name': 'TinyEdge Studio',
    'tagline': '把「训练 → 量化 → C 代码 → 板卡构建 → 设备端 MCP 工具」收敛成一条命令的端侧 AI 工作台',
    'problem': '调研中最明显的断层：模型侧（emlearn / tinyengine）与设备侧（xiaozhi / Zephyr）各自成熟，但中间缺少一个把两者连起来、并能被 Agent 直接调用的工作台。开发者仍要手工拼接量化脚本、代码生成、板卡配置矩阵与通信协议。',
    'pillars': [
        {'k': '01', 't': '模型编译层', 'd': '借鉴 emlearn/tinyengine：Python 训练 → 量化 → 生成无动态分配的 C99 单头文件，自带 RAM/FLASH 成本估算与正确性回验。'},
        {'k': '02', 't': '板卡矩阵层', 'd': '借鉴 Zephyr 设备树 + xiaozhi sdkconfig 矩阵：一份声明描述板型、外设与内存预算，自动生成多变体构建配置。'},
        {'k': '03', 't': '设备 MCP 层', 'd': '借鉴 xiaozhi device-side MCP：把推理结果、GPIO、传感器统一暴露为工具描述，让云端/本地 Agent 直接编排物理能力。'},
        {'k': '04', 't': '可观测层', 'd': '借鉴 trice/defmt：二进制轻量追踪 + PC 端实时可视化，覆盖中断上下文，不占用 printf 的开销。'},
    ],
    'flow': ['Python 训练', '量化 + 成本估算', 'C99 代码生成', '板卡矩阵构建', 'OTA / probe-rs 烧录', 'MCP 工具注册', 'Agent 调用物理能力'],
    'mvp': ['支持 3 类模型（决策树 / MLP / 关键词检测）转 C99', '支持 ESP32-S3 与 STM32 两类板卡矩阵', '生成设备端 MCP 工具清单与一个最小 Web 控制台', '提供 1 个端到端示例：传感器异常检测 → 本地推理 → Agent 告警'],
}

# ---------- stats ----------
lang = collections.Counter(p['lang'] for p in P)
cat = collections.Counter(p['cat'] for p in P)
stats = {
    'total': len(P), 'stars': sum(p['stars'] for p in P),
    'forks': sum(p['forks'] for p in P),
    'lang': lang.most_common(9), 'cat': [[k, cat[k], CAT_LABEL[k]] for k in CAT_LABEL],
    'new26': len([p for p in P if p['new26']]),
    'fresh7': len([p for p in P if p['fresh'] <= 7]),
    'deep': len(deep), 'leaders': len(leaders),
    'generated': '2026-12-22',
}

DATA = {'stats': stats, 'projects': P, 'deep': deep, 'leaders': leaders,
        'insights': INSIGHTS, 'path': PATH, 'blueprint': BLUEPRINT,
        'catLabel': CAT_LABEL, 'catDesc': CAT_DESC}

with open(os.path.join(APP, 'data.js'), 'w') as f:
    f.write('/* Generated from GitHub connector data — 2026-12-22. See scripts/refresh_data.py */\n')
    f.write('window.RADAR_DATA = ' + json.dumps(DATA, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('data.js written:', os.path.getsize(os.path.join(APP, 'data.js')), 'bytes')
print('projects', len(P), 'deep', len(deep), 'leaders', len(leaders),
      'verified', sum(1 for l in leaders if l['verified']))
