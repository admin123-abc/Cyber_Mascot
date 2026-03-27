import sys
import time
import threading
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from core import BrainSubsystem, VisionSubsystem, DisplayEngine


class CyberMascotApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.display = DisplayEngine()
        self.vision = VisionSubsystem(camera_index=0, capture_interval=20)
        self.brain = BrainSubsystem(ollama_url="http://localhost:11434")
        self.conversation_history = []
        self.running = False

    def initialize(self):
        self.display.init(self.app)
        try:
            self.vision.start()
            print("[系统] 视觉皮层启动成功")
        except RuntimeError as e:
            print(f"[警告] 视觉皮层启动失败: {e}")
            print("[系统] 将以模拟模式运行")

    def process_visual_input(self):
        frame_b64 = self.vision.capture_and_encode()
        if frame_b64:
            description = self.vision.describe_frame(frame_b64)
            response = self.brain.think(description, self.conversation_history)

            self.conversation_history.append({
                "user": description,
                "assistant": response["dialogue"]
            })

            if len(self.conversation_history) > 10:
                self.conversation_history = self.conversation_history[-10:]

            self.display.update_display(
                action=response.get("action", ""),
                emotion=response.get("emotion", "")
            )
            self.display.set_dialogue(response.get("dialogue", ""))

            return response
        return None

    def run_async_loop(self):
        self.running = True
        while self.running:
            try:
                self.process_visual_input()
                time.sleep(1)
            except Exception as e:
                print(f"[错误] 处理循环异常: {e}")
                time.sleep(5)

    def run(self):
        self.initialize()

        worker_thread = threading.Thread(target=self.run_async_loop, daemon=True)
        worker_thread.start()

        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(100)

        exit_code = self.app.exec_()
        self.running = False
        self.vision.stop()
        return exit_code


def main():
    mascot = CyberMascotApp()
    try:
        sys.exit(mascot.run())
    except KeyboardInterrupt:
        print("\n[系统] 正在关闭...")
        mascot.running = False


if __name__ == "__main__":
    main()
