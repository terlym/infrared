# ESP32-C3-MINI 红外学习与控制系统

一个基于 `ESP32-C3-MINI + MicroPython + FastAPI + MQTT + SQLite + 移动 Web` 的红外学习与控制首版项目。

## 功能

- 红外学习：ESP 优先解析 NEC 地址/命令，失败时回退采集原始脉冲
- 指令归档：优先保存 NEC 指令，兼容保存 raw 原始脉冲指令
- 指令执行：移动端点按按钮，通过服务器下发 MQTT 指令给 ESP 发射红外
- 设备状态：查看 ESP 在线状态、最后心跳、固件版本
- 安全：局域网白名单 + 可选固定 token

## 项目结构

```text
server/
  app/
    static/
esp32/
  boot.py
  main.py
  wifi_manager.py
  mqtt_client.py
  ir_capture.py
  ir_send.py
```

## 服务端启动

1. 安装 Python 3.11+ 和依赖
2. 复制 `server/.env.example` 为 `server/.env`
3. 根据局域网环境修改 MQTT、白名单和 token
4. 启动：

```bash
uvicorn server.app.main:app --reload
```

默认访问地址：

- Web 控制端：`http://127.0.0.1:8000/`
- API 文档：`http://127.0.0.1:8000/docs`

## ESP32 部署

1. 将 `esp32/config.example.py` 复制为 `esp32/config.py`
2. 按硬件接线修改 Wi-Fi、MQTT、设备编号和 GPIO
3. 使用 MicroPython 工具将 `esp32/` 下文件烧录到设备
4. 重启设备后，它会连接 Wi-Fi 和 MQTT，并定期上报状态

## 推荐接线

- 红外接收输出脚 -> `GPIO3`
- 红外发射 PWM 脚 -> `GPIO4`
- 发射端需加三极管驱动，不建议 GPIO 直接驱动红外发射管

## 注意

- 首版以 “NEC 优先，raw 兜底” 方式实现；能解 NEC 的设备优先保存地址/命令
- 若特定遥控器兼容性不足，可仅替换 ESP 底层采样/发射实现，服务器与 Web 接口无需改动
