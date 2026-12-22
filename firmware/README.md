# TinyEdge 设备端参考实现

`tinyedge_mcp.h` / `tinyedge_mcp.c` 是「产品蓝图」里设备 MCP 层与推理接口层的 C99 参考骨架，遵循调研中验证过的工程约束：

- **无动态分配**：工具表编译期静态分配，JSON 清单写入调用者提供的 buffer（借鉴 `emlearn`）
- **无 libc 依赖**：核心实现只用 `stdint.h` / `stddef.h`，字符串与整数格式化自实现（借鉴 `emlearn` 的 no-libc 子集）
- **工具化物理能力**：`read_sensor` / `set_led` / `get_inference` 作为 Agent 可调用工具注册（借鉴 `78/xiaozhi-esp32` 的 device-side MCP）
- **编译期配置**：`TINYEDGE_MAX_TOOLS` / `TINYEDGE_NAME_MAX` / `TINYEDGE_DESC_MAX` 宏裁剪内存占用（借鉴 Zephyr Kconfig）
- **固定开销遥测**：`tinyedge_trace()` 产出 4 字节记录，可接 trice/defmt 风格传输（借鉴 `rokath/trice`）

## 构建与运行（主机验证）

```bash
cc -std=c99 -Wall -Wextra -pedantic firmware/tinyedge_mcp.c firmware/example.c -o demo
./demo
```

`example.c` 演示完整闭环：int8 传感器样本 → 量化推理 → 生成 MCP 工具清单 → Agent 调用工具控制 LED 与读取分数 → 输出追踪字节。

## 移植到真实板卡

1. 把 `mock_infer` 换成生成的 C99 模型推理函数（模型编译层产物）；
2. 把工具函数体换成 HAL 调用（`gpio_set_level`、ADC 读取等）；
3. 用 `tinyedge_tools_json()` 的缓冲区通过 WebSocket/MQTT 上报，接入云端 MCP（xiaozhi 的双通道模式）；
4. 按需调整宏以适配 RAM 预算。
