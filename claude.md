Project Cyber Mascot: 系统级数字生命构建方案
1. 项目概述
本项目旨在 Ubuntu 20.04 运行环境下，通过对接本地大模型（Ollama/Qwen2.5）与红外视觉传感器，构建一个具有主动感知能力和人设情感反馈的桌面助理。系统跳出了传统对话框的限制，实现了“视觉采集-逻辑推理-透明渲染”的完整闭环。

2. 技术栈描述
环境层：Conda (Python 3.8 / zhishi 环境)，集成 CUDA 加速。
模型层：基于 Ollama 引擎。采用 Qwen2.5 (7B) 作为逻辑推理核心，Llava 作为多模态视觉解析核心。
视觉层：OpenCV 驱动的红外视频流实时截取与 Base64 序列化传输。
显示层：基于 PyQt5 的无边框（Frameless）及跨平台 X11 透明通道渲染技术。
数据层：跨文件系统（NTFS to Ext4）软链接技术，实现模型权重的零拷贝复用。

3. 具体实现路径
模块 A：视觉皮层 (Vision Subsystem)
实现方式：利用 OpenCV 的 VideoCapture 接口劫持红外摄像头。
核心逻辑：以固定频率（15-30s）抓取原始像素帧，通过内存缓冲区转化为 JPG 格式，并进行 Base64 编码，为 VLM 提供标准化的视觉输入。

模块 B：逻辑决策 (Brain Subsystem)
实现方式：异步请求 Ollama 11434 端口。
核心逻辑：

接收视觉皮层的自然语言描述。

注入“傲娇二次元助理”系统提示词（System Prompt）。

引导模型输出包含[动作标签]和[吐槽台词]的结构化文本。
专业描述：此过程利用了 Prompt Engineering 中的“情境欺骗”技术，将低算力的 7B 模型能力聚焦在特定人设的逻辑回归上。

模块 C：物理显形 (Display Engine)
实现方式：重写 PyQt5 的 QWidget 绘制逻辑。
核心逻辑：通过设置 WA_TranslucentBackground 属性开启 Alpha 通道透明，并利用 WindowStaysOnTopHint 确保窗口的绝对置顶权限。

4. 专业术语与约束
多模态解耦：视觉解析与语言生成异步执行，避免 VLM 的高延迟阻塞 GUI 渲染线程。
软链接挂载 (Symlink Injection)：通过符号链接技术绕过 NTFS 权限锁，实现在 Linux 系统下直接寻址 Windows 分区中的巨量模型权重。
状态机控制：助理的行为切换由大模型输出的 JSON 标签驱动，保证了动作与台词的高度同步。

cyber-mascot/
├── assets/
│   └── mascot.png          # 核心形象资产（透明背景 PNG）
├── core/
│   ├── __init__.py
│   ├── brain.py            # 大脑中枢：封装 Ollama API 与人设逻辑
│   ├── vision.py           # 视觉皮层：红外摄像头驱动与 VLM 推理
│   └── window.py           # 物理显形：PyQT5 透明窗口渲染引擎
├── scripts/
│   └── setup_link.sh       # 自动化脚本：跨系统模型符号链接工具
├── main.py                 # 全局调度：三位一体异步运行主程序
├── requirements.txt        # 依赖清单
└── claude.md               # 项目技术白皮书（已生成如下）
