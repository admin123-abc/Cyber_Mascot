import math
import time
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, pyqtProperty, pyqtSignal, QPoint
from PyQt5.QtGui import QPainter, QPixmap, QColor

from .skeleton import MascotConfig


class Renderer(QWidget):
    """
    唯一职责：把一张图按 scale_x/scale_y 以脚底为 pivot 绘制到透明窗口。
    鼠标事件只发射信号，不做任何动画逻辑。
    """
    hit = pyqtSignal()          # 点击信号 → Animator 响应
    drag_moved = pyqtSignal()   # 拖动中信号（保留扩展用）
    quit_requested = pyqtSignal()  # 双击 ESC → App 执行 shutdown

    _ESC_DOUBLE_INTERVAL = 0.6   # 两次 ESC 间隔阈值（秒）

    def __init__(self, cfg: MascotConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._pixmap = QPixmap(cfg.image_path)

        # 变换参数（由 Animator 写入）
        self._scale_x: float = 1.0
        self._scale_y: float = 1.0
        self._offset_y: float = 0.0   # 呼吸/跳跃 Y 偏移（px）
        self._offset_x: float = 0.0   # 扭捏 X 偏移（px）
        self._angle: float = 0.0      # 预留旋转

        # 拖动
        self._dragging = False
        self._drag_offset = QPoint()

        # ESC 双击计时
        self._last_esc_time: float = 0.0

        w = cfg.display_width + cfg.window_margin * 2
        h = cfg.display_height + cfg.window_margin * 2
        self.setFixedSize(w, h)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

    # ── pyqtProperty 供 Animator 的 QPropertyAnimation 驱动 ──
    def _gsx(self): return self._scale_x
    def _ssx(self, v):
        self._scale_x = v
        self.update()
    scale_x = pyqtProperty(float, _gsx, _ssx)

    def _gsy(self): return self._scale_y
    def _ssy(self, v):
        self._scale_y = v
        self.update()
    scale_y = pyqtProperty(float, _gsy, _ssy)

    def _goy(self): return self._offset_y
    def _soy(self, v):
        self._offset_y = v
        self.update()
    offset_y = pyqtProperty(float, _goy, _soy)

    def _gox(self): return self._offset_x
    def _sox(self, v):
        self._offset_x = v
        self.update()
    offset_x = pyqtProperty(float, _gox, _sox)

    # ── 绘制 ─────────────────────────────────────────────────
    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        m = self._cfg.window_margin
        w = self._cfg.display_width
        h = self._cfg.display_height

        # pivot = 图片底边中心（脚底），脚底Y固定不动
        pivot_x = m + w / 2 + self._offset_x
        pivot_y = m + h

        painter.translate(pivot_x, pivot_y)
        if self._angle != 0:
            painter.rotate(self._angle)
        painter.scale(self._scale_x, self._scale_y)

        # 以 pivot 为原点，图片向上画，呼吸偏移作用于图片本身（不移动脚底）
        draw_w = w
        draw_h = h
        painter.translate(-draw_w / 2, -draw_h + self._offset_y)

        if not self._pixmap.isNull():
            painter.drawPixmap(0, 0, draw_w, draw_h, self._pixmap)
        else:
            painter.setBrush(QColor(255, 200, 220, 200))
            painter.drawEllipse(0, 0, draw_w, draw_h)

        painter.end()

    # ── 鼠标事件（只发信号/做拖动） ───────────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            self.hit.emit()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()

    def mouseMoveEvent(self, event):
        if self._dragging and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()

    def enterEvent(self, _):
        if not self._dragging:
            self.setCursor(Qt.OpenHandCursor)

    def leaveEvent(self, _):
        if not self._dragging:
            self.setCursor(Qt.ArrowCursor)

    # ── 键盘事件（双击 ESC 退出）─────────────────────────────
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            now = time.time()
            if now - self._last_esc_time <= self._ESC_DOUBLE_INTERVAL:
                print("[系统] 检测到双击 ESC，准备退出...")
                self.quit_requested.emit()
            else:
                self._last_esc_time = now
        else:
            super().keyPressEvent(event)
