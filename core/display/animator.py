import math
import time
from typing import Optional
from PyQt5.QtCore import QTimer, QPropertyAnimation, QEasingCurve

from .skeleton import MascotConfig
from .renderer import Renderer


class JellyState:
    """阻尼震荡状态机：维护 scale_x/scale_y 的物理状态。"""

    def __init__(self, stiffness: float, damping: float):
        self.omega = stiffness      # 角频率
        self.zeta = damping         # 阻尼
        # 当前超调量（相对 1.0）
        self._amp_x: float = 0.0
        self._amp_y: float = 0.0
        self._t0: float = 0.0
        self._active: bool = False

    def trigger(self, delta_x: float, delta_y: float):
        """施加初始形变，启动震荡。delta 为偏离 1.0 的量。"""
        self._amp_x = delta_x
        self._amp_y = delta_y
        self._t0 = time.monotonic()
        self._active = True

    def sample(self) -> tuple:
        """返回当前 (scale_x, scale_y)，若已收敛返回 (1.0, 1.0)。"""
        if not self._active:
            return 1.0, 1.0
        t = time.monotonic() - self._t0
        decay = math.exp(-self.zeta * t)
        wave = math.cos(self.omega * t)
        sx = 1.0 + self._amp_x * decay * wave
        sy = 1.0 + self._amp_y * decay * wave
        if decay < 0.01:
            self._active = False
            return 1.0, 1.0
        return sx, sy

    @property
    def active(self) -> bool:
        return self._active


class Animator:
    """
    唯一职责：驱动 Renderer 的变换参数。
    包含：
      - 60fps 物理循环（呼吸 + 果冻震荡）
      - 情绪矩阵（害羞/生气/开心/犯困）
    不知道 dialogue、engine 的存在。
    """

    def __init__(self, cfg: MascotConfig, renderer: Renderer):
        self._cfg = cfg
        self._r = renderer
        self._jelly = JellyState(cfg.jelly_stiffness, cfg.jelly_damping)
        self._breath_t0 = time.monotonic()

        # 情绪叠加层（QPropertyAnimation 驱动 offset_x/offset_y）
        self._emotion_anims: list = []

        # 60fps 物理时钟
        self._ticker = QTimer()
        self._ticker.setInterval(16)   # ~60fps
        self._ticker.timeout.connect(self._tick)
        self._ticker.start()

        # 连接 Renderer 的点击信号
        renderer.hit.connect(self.on_hit)

    # ── 物理主循环 ────────────────────────────────────────────
    def _tick(self):
        t = time.monotonic() - self._breath_t0

        # 呼吸浮动（正弦偏移）
        breath_y = -self._cfg.breath_amplitude * math.sin(
            2 * math.pi * self._cfg.breath_freq * t
        )

        # 果冻震荡（优先级高于呼吸，若 active 则叠加）
        sx, sy = self._jelly.sample()
        self._r._scale_x = sx
        self._r._scale_y = sy

        # 呼吸 Y 只在非拖动时应用
        if not self._r._dragging:
            self._r._offset_y = breath_y

        self._r.update()

    # ── 受击果冻 ──────────────────────────────────────────────
    def on_hit(self):
        cfg = self._cfg
        dx = cfg.jelly_initial_scale_x - 1.0    # +0.15
        dy = cfg.jelly_initial_scale_y - 1.0    # -0.15
        self._jelly.trigger(dx, dy)

    # ── 情绪矩阵 ──────────────────────────────────────────────
    def play_emotion(self, emotion: str):
        e = emotion.strip()
        if "害羞" in e or "扭捏" in e:
            self._shake_x(freq=3.0, amp=6, duration=1200)
        elif "生气" in e or "愤怒" in e:
            self._shake_scale(freq=12.0, amp=0.04, duration=600)
        elif "开心" in e or "高兴" in e:
            self._hop()
        elif "犯困" in e or "困" in e:
            self._sleepy()

    def _keep(self, anim):
        self._emotion_anims.append(anim)
        anim.finished.connect(lambda: self._emotion_anims.remove(anim)
                              if anim in self._emotion_anims else None)

    def _shake_x(self, freq: float, amp: float, duration: int):
        """X 轴往复位移（害羞扭捏）。"""
        steps = int(duration / 16)
        import math as _m
        # 用定时器手动推进（QPropertyAnimation 不支持自定义波形）
        count = [0]
        t0 = time.monotonic()

        def _step():
            t = time.monotonic() - t0
            decay = _m.exp(-3.0 * t)
            self._r._offset_x = amp * decay * _m.sin(2 * _m.pi * freq * t)
            self._r.update()
            count[0] += 1
            if decay < 0.05 or count[0] > steps:
                timer.stop()
                self._r._offset_x = 0.0

        timer = QTimer()
        timer.setInterval(16)
        timer.timeout.connect(_step)
        timer.start()
        self._emotion_anims.append(timer)

    def _shake_scale(self, freq: float, amp: float, duration: int):
        """缩放抖动（生气）。"""
        self._jelly.trigger(amp, -amp)

    def _hop(self):
        """Y 轴抛物线跳跃（开心）。"""
        anim = QPropertyAnimation(self._r, b"offset_y", self._r)
        anim.setDuration(500)
        anim.setKeyValueAt(0.0, 0.0)
        anim.setKeyValueAt(0.4, -55.0)   # 上升，同时 jelly 拉伸
        anim.setKeyValueAt(1.0, 0.0)
        anim.setEasingCurve(QEasingCurve.OutBounce)
        # 起跳瞬间触发果冻（Y 拉伸）
        self._jelly.trigger(-0.12, 0.12)
        anim.start()
        self._keep(anim)

    def _sleepy(self):
        """慢速呼吸放大（犯困）：临时拉长呼吸振幅。"""
        orig = self._cfg.breath_amplitude
        self._cfg.breath_amplitude = 8.0
        QTimer.singleShot(3000, lambda: setattr(self._cfg, 'breath_amplitude', orig))
