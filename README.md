# 🌸 Cyber Mascot — 山里灵活 / 神里绫华

> 一个运行在 Linux 桌面上的 AI 虚拟伴侣，具备视觉感知、语音交互、长期记忆与情绪驱动 TTS。

![Python](https://img.shields.io/badge/Python-3.9-blue) ![PyQt5](https://img.shields.io/badge/PyQt5-5.15-green) ![Ollama](https://img.shields.io/badge/Ollama-gemma3:4b-orange) ![GPT--SoVITS](https://img.shields.io/badge/TTS-GPT--SoVITS-pink)

---

## 📖 项目简介

Cyber Mascot 是一个高内聚低耦合的桌面 AI 伴侣框架。角色以透明窗口常驻桌面右下角，可以：

- 👁️ **看见你**：通过摄像头观察当前画面，结合 VLM 理解你在做什么
- 🎤 **听见你**：实时麦克风录音 + VAD 语音活动检测 + Whisper STT
- 🗣️ **说话给你听**：GPT-SoVITS 情绪驱动 TTS，不同情绪使用不同参考音频
- 🧠 **记住你**：轻量向量库持久化对话记忆，越用越懂你
- 💬 **主动找你聊**：静默超过 1 分钟后主动发起话题，不只是被动响应
- 🍮 **果冻物理动画**：pivot 锚点 + 阻尼震荡 + 情绪动画矩阵，支持拖动

---

## 🗂️ 项目结构

```
cyber_mascot/
├── main.py                    # 入口
├── app/
│   └── app.py                 # 主调度器（线程安全，Qt 事件循环）
├── core/
│   ├── brain/                 # 推理链路
│   │   ├── ollama_client.py   # Ollama HTTP 客户端
│   │   ├── prompt_builder.py  # Prompt 构建（区分语音/视觉/主动输入）
│   │   └── response_parser.py # LLM 输出清洗（情绪标签提取 + 括号过滤）
│   ├── vision/                # 视觉链路
│   │   ├── camera.py          # 摄像头采集（定时抓帧）
│   │   └── vlm_client.py      # 多模态 VLM 描述（gemma3:4b）
│   ├── display/               # 渲染链路
│   │   ├── skeleton.py        # 配置与锚点定义
│   │   ├── renderer.py        # Qt 透明窗口 + 果冻绘制 + 双击 ESC 退出
│   │   ├── animator.py        # 情绪动画（眨眼/歪头/点头/跳跃）
│   │   ├── dialogue.py        # 对话气泡（自动定位、定时隐藏）
│   │   └── engine.py          # 门面类
│   ├── memory/                # 记忆链路
│   │   ├── vector_store.py    # 余弦相似度向量库（JSON 持久化）
│   │   └── memory_manager.py  # 词袋编码 + 检索接口
│   ├── audio/                 # 音频链路
│   │   ├── ear.py             # 流式麦克风 + VAD + Whisper STT + 回音消除
│   │   └── mouth.py           # GPT-SoVITS TTS + 情绪参考音频路由
│   └── tools/
│       └── sys_controller.py  # 系统工具（时间/天气/亮度/音量）
└── assets/
    └── mascot.png             # 角色图片
```

---

## ⚙️ 环境依赖

### 系统依赖

| 依赖 | 说明 |
|------|------|
| Ubuntu / Debian（X11） | 需要 X11 显示服务器 |
| [Ollama](https://ollama.ai) | 本地 LLM 推理，默认端口 `11434` |
| [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) | 本地 TTS，默认端口 `9880` |
| 摄像头 | `/dev/video0`，支持 USB 摄像头 |
| 麦克风 | 任意麦克风设备 |

### Python 环境

推荐使用 conda 创建独立环境：

```bash
conda create -n zhishi python=3.9
conda activate zhishi
pip install -r requirements.txt
pip install openai-whisper sounddevice soundfile pyttsx3
```

`requirements.txt` 核心依赖：

```
PyQt5>=5.15.0
opencv-python>=4.5.0
requests>=2.25.0
numpy>=1.20.0
```

### Ollama 模型

```bash
ollama pull gemma3:4b
```

---

## 🚀 快速开始

**1. 启动 Ollama**
```bash
ollama serve
```

**2. 启动 GPT-SoVITS**（端口 9880）
```bash
cd ~/GPT-SoVITS
python api_v2.py -p 9880
```

**3. 启动 Cyber Mascot**
```bash
conda activate zhishi
cd ~/cyber_mascot
python3 main.py
```

启动后角色出现在桌面右下角，约 1.5 秒底噪校准后麦克风开始监听。

---

## 🎮 操作说明

| 操作 | 效果 |
|------|------|
| 拖动角色 | 左键按住拖动到任意位置 |
| 点击角色 | 触发互动动画 |
| 双击 ESC | 干净退出（释放摄像头、X11 连接） |
| Ctrl-C | 同样触发干净退出 |
| 对麦克风说话 | 直接与角色对话，优先于自动触发 |

---

## 🤖 核心机制

### 输入优先级

```
用户语音（实时）
    ↓ 无语音且静默 < 60s
视觉描述（摄像头 → VLM）
    ↓ 无语音且静默 ≥ 60s
主动发起话题（8 个随机触发词，约 30% 概率）
```

### 回音消除

TTS 播放期间，`Mouth.is_playing` Event 置位，`Ear` 自动丢弃该时段所有音频块，避免角色声音被 Whisper 二次识别。

### 情绪驱动 TTS

LLM 输出格式：
```
[情绪标签]        ← [开心] [平静] [担心] [生气] [害羞]
说给用户的话      ← 15~30 字纯文本
```

`ResponseParser` 提取情绪标签，`Mouth` 根据情绪选择对应参考音频文件送 GPT-SoVITS 合成。

### 添加情绪参考音频

将对应情绪的参考音频（3~8 秒 WAV）放入 GPT-SoVITS 角色目录，然后在 `core/audio/mouth.py` 的 `EMOTION_REF_MAP` 中取消注释对应行：

```python
EMOTION_REF_MAP = {
    "default": f"{_REF_DIR}/furina_ref.wav",
    "开心":    f"{_REF_DIR}/furina_happy.wav",    # 取消注释后生效
    "担心":    f"{_REF_DIR}/furina_worried.wav",
    ...
}
```

### 记忆系统

- 每轮对话自动编码存入向量库（JSON 持久化）
- 用户语音权重 `1.0`，角色回应权重 `0.8`
- 推理前检索 Top-3 相关记忆注入 Prompt

---

## 🔧 常见问题

**X11 报 "Maximum number of clients reached"**
重新登录桌面会话即可。双击 ESC 正常退出可避免连接泄漏。

**摄像头下次启动读不到画面**
必须通过双击 ESC 或 Ctrl-C 退出，不要强制 kill 进程，确保 `vision.stop()` 被调用。

**GPT-SoVITS 报 ref_audio_path required**
在 `core/audio/mouth.py` 中将 `_REF_DIR` 和 `EMOTION_REF_MAP["default"]` 指向你自己的参考音频路径。

**Whisper 识别结果全为空**
启动时会自动校准底噪（阈值 = 底噪 RMS × 4），若环境噪声极大可手动调高 `NOISE_MULTIPLIER`。

---

## 📝 开发路线

- [x] 果冻物理引擎 + 情绪动画
- [x] Brain 推理链路（Ollama + gemma3:4b）
- [x] Vision 视觉链路（摄像头 + VLM）
- [x] Memory 向量记忆（持久化）
- [x] Ear 语音输入（VAD + Whisper + 回音消除）
- [x] Mouth 语音输出（GPT-SoVITS + 情绪路由）
- [x] SysController（时间/天气注入 Prompt）
- [x] 主动发起话题（静默 60s 触发）
- [x] 干净退出（双击 ESC）
- [ ] 情绪参考音频录制（5 种情绪）
- [ ] 流式 TTS（边生成边播放，降低延迟）
- [ ] 多角色支持

---

## 📄 License

MIT
