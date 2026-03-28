from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from .skeleton import MascotConfig, DEFAULT_CONFIG
from .renderer import Renderer
from .animator import Animator
from .dialogue import DialogueBubble


class DisplayEngine:
    """
    对外门面：组合 Renderer + Animator + DialogueBubble。
    只暴露两个方法供 app.py 调用：
      - update_display(action, emotion, raw)
      - set_dialogue(text)
    信号：
      - quit_requested  → 双击 ESC，app.py 连接此信号执行 shutdown
    """

    def __init__(self, cfg: MascotConfig = DEFAULT_CONFIG):
        self._cfg = cfg
        self.renderer: Renderer = None
        self.animator: Animator = None
        self._bubble: DialogueBubble = None

    # quit_requested 信号代理：init 后才有效，提供统一访问点
    @property
    def quit_requested(self):
        return self.renderer.quit_requested

    def init(self, app: QApplication):
        self.renderer = Renderer(self._cfg)
        self.animator = Animator(self._cfg, self.renderer)
        self._bubble = DialogueBubble()

        # 允许接收键盘事件（ESC 双击退出需要）
        self.renderer.setFocusPolicy(Qt.StrongFocus)
        self.renderer.setFocus()

        # 初始位置：右下角
        screen = app.primaryScreen().geometry()
        m = self._cfg.window_margin
        w = self._cfg.display_width + m * 2
        h = self._cfg.display_height + m * 2
        self.renderer.move(screen.width() - w - 20, screen.height() - h - 60)
        self.renderer.show()

    def update_display(self, action: str = "", emotion: str = "", raw: str = ""):
        if not self.renderer:
            return
        text = (raw + " " + action + " " + emotion).lower()

        # 移动
        x, y = self.renderer.x(), self.renderer.y()
        if "左" in text:
            self.renderer.move(max(0, x - 80), y)
        elif "右" in text:
            self.renderer.move(x + 80, y)
        if "上" in text:
            self.renderer.move(self.renderer.x(), max(0, y - 80))
        elif "下" in text:
            self.renderer.move(self.renderer.x(), y + 80)

        # 情绪动画
        self.animator.play_emotion(emotion)

    def set_dialogue(self, text: str):
        if not self._bubble or not text:
            return
        # 气泡定位在角色头顶
        m = self._cfg.window_margin
        rx, ry = self.renderer.x(), self.renderer.y()
        rw = self._cfg.display_width + m * 2
        self._bubble.show_at(text, rx, ry,
                                self._cfg.display_width + m * 2,
                                self._cfg.display_height + m * 2)

    def close(self):
        if self.renderer:
            self.renderer.close()
        if self._bubble:
            self._bubble.close()
