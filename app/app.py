import sys
import time
import queue
import random
import threading
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from core import BrainSubsystem, VisionSubsystem, DisplayEngine
from core import MemoryManager, Ear, Mouth, SysController

# 主动发起话题的触发词
_INITIATIVE_PROMPTS = [
    "绫华突然想和肖分享一件她自己觉得有意思的事。",
    "绫华等了一会儿，想主动和肖说说话，问问他今天过得怎么样。",
    "绫华想起了什么，想提起肖之前说过的某件事。",
    "绫华有点无聊，想找个话题和肖聊聊。",
    "绫华突然对肖正在做的事感到好奇，想问他。",
    "绫华想关心一下肖，问问他今天喝水了没有。",
    "绫华有自己的想法想说出来，和肖分享。",
    "绫华想知道肖累不累，今天的状态怎么样。",
]

INITIATIVE_SILENCE_SEC = 60   # 静默多少秒后才允许主动发起


class CyberMascotApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.display  = DisplayEngine()
        self.vision   = VisionSubsystem(camera_index=0, capture_interval=20)
        self.brain    = BrainSubsystem(ollama_url="http://localhost:11434")
        self.memory   = MemoryManager()
        self.mouth    = Mouth()
        # Ear 拿到 mouth.is_playing Event，实现回音消除
        self.ear      = Ear(model_size="base", language="zh",
                            mouth_playing=self.mouth.is_playing)
        self.sys_ctrl = SysController()

        self.conversation_history  = []
        self.running               = False
        self.update_queue          = queue.Queue()
        self._turn_count           = 0
        self._last_user_speech_time = 0.0   # 上次用户开口的时间戳

    def initialize(self):
        self.display.init(self.app)

        try:
            self.vision.start()
            print("[系统] 视觉皮层启动成功")
        except RuntimeError as e:
            print(f"[警告] 视觉皮层启动失败: {e}")
            print("[系统] 将以模拟模式运行")

        try:
            self.ear.start()
            print("[系统] 听觉皮层启动成功")
        except Exception as e:
            print(f"[警告] 听觉皮层启动失败: {e}")

    # ── 推理核心（worker 线程）────────────────────────────────
    def _get_input(self) -> tuple[str, str]:
        """决定本轮输入及其类型。
        返回 (text, input_type)，input_type ∈ {"speech", "vision", "initiative"}

        优先级：
          1. 用户语音（最高，立刻响应）
          2. 主动发起（仅当用户静默超过 INITIATIVE_SILENCE_SEC 秒）
          3. 视觉描述（兜底）
        """
        spoken = self.ear.get_text(block=False)
        if spoken:
            print(f"[耳] 识别到语音：{spoken}")
            self._last_user_speech_time = time.time()
            self._turn_count = 0          # 有交互，重置计数
            return spoken, "speech"

        silent_seconds = time.time() - self._last_user_speech_time
        self._turn_count += 1

        # 只有静默超过阈值才允许主动发起
        if silent_seconds >= INITIATIVE_SILENCE_SEC:
            if self._turn_count == 1 or random.random() < 0.3:
                prompt = random.choice(_INITIATIVE_PROMPTS)
                print(f"[主动] 静默 {silent_seconds:.0f}s，{prompt}")
                return prompt, "initiative"

        return self.vision.get_description(), "vision"

    def _build_sys_context(self) -> str:
        """拼装注入 prompt 的系统上下文（时间 + 天气）。"""
        time_str = self.sys_ctrl.get_time_str()
        date_str = self.sys_ctrl.get_date_str()
        return f"当前时间：{time_str}　{date_str}"

    def process_visual_input(self):
        """Worker 线程：只做计算，结果入队，不操作 Qt 对象。"""
        user_input, input_type = self._get_input()
        memory_snippet = self.memory.format_for_prompt(user_input)
        sys_context    = self._build_sys_context()

        response = self.brain.think(
            user_input,
            self.conversation_history,
            memory_snippet=memory_snippet,
            sys_context=sys_context,
            input_type=input_type,
        )

        dialogue = response.get("dialogue", "")

        # 更新对话历史
        self.conversation_history.append({"role": "user", "content": user_input})
        self.conversation_history.append({"role": "assistant", "content": dialogue})
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]

        # 记忆存储：用户语音权重最高
        if input_type == "speech" and user_input:
            self.memory.remember(f"肖说：{user_input}", importance=1.0)
        if dialogue:
            self.memory.remember(f"绫华说：{dialogue}", importance=0.8)

        # 朗读（非阻塞），携带情绪
        if dialogue:
            self.mouth.speak(dialogue, emotion=response.get("emotion", ""))

        self.update_queue.put(response)
        return response

    # ── Qt 主线程轮询 ─────────────────────────────────────────
    def poll_updates(self):
        """主线程 QTimer 回调：从队列取结果并更新 Qt UI。"""
        try:
            while True:
                response = self.update_queue.get_nowait()
                self.display.update_display(
                    action=response.get("action", ""),
                    emotion=response.get("emotion", ""),
                    raw=response.get("raw", ""),
                )
                self.display.set_dialogue(response.get("dialogue", ""))
        except queue.Empty:
            pass

    # ── Worker 主循环 ─────────────────────────────────────────
    def run_async_loop(self):
        """Worker 线程：循环调用推理，结果只写队列。"""
        self.running = True
        while self.running:
            try:
                self.process_visual_input()
                time.sleep(20)
            except Exception as e:
                print(f"[错误] 推理循环异常: {e}")
                time.sleep(5)

    # ── 入口 ─────────────────────────────────────────────────
    def run(self):
        self.initialize()

        # 连接 ESC 双击退出信号
        self.display.quit_requested.connect(self.shutdown)

        worker = threading.Thread(target=self.run_async_loop, daemon=True)
        worker.start()

        self._poll_timer = QTimer()
        self._poll_timer.timeout.connect(self.poll_updates)
        self._poll_timer.start(500)

        return self.app.exec_()

    def shutdown(self):
        """干净关闭所有子系统，释放 X11 连接和硬件资源。"""
        print("[系统] 正在关闭...")
        self.running = False          # 通知 worker 线程退出循环

        self.ear.stop()               # 停止麦克风录音线程
        self.vision.stop()            # 释放 /dev/video0 摄像头句柄

        if hasattr(self, "_poll_timer"):
            self._poll_timer.stop()   # 停止 QTimer，不再触发 Qt 回调

        self.display.close()          # 关闭 Renderer 窗口和气泡，归还 X11 连接
        self.app.quit()               # 结束 Qt 事件循环，exec_() 正常返回
