from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt5.QtCore import Qt, QPropertyAnimation, QRect, pyqtProperty
from PyQt5.QtGui import QPixmap, QPainter, QFont, QColor


class MascotWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pos_x = 0
        self._pos_y = 0
        self.init_ui()

    def init_ui(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(300, 300)
        self._pos_x = 100
        self._pos_y = 100

    def set_position(self, x: int, y: int):
        self._pos_x = x
        self._pos_y = y
        self.move(x, y)

    def get_position(self) -> tuple:
        return (self._pos_x, self._pos_y)

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(0.9)
        pixmap = QPixmap("assets/mascot.png")
        if not pixmap.isNull():
            painter.drawPixmap(self.rect(), pixmap)
        else:
            painter.setBrush(QColor(255, 200, 220))
            painter.drawEllipse(self.rect().adjusted(10, 10, -10, -10))


class DisplayEngine:
    def __init__(self):
        self.app = None
        self.mascot: MascotWidget = None

    def init(self, app):
        self.app = app
        self.mascot = MascotWidget()
        self.mascot.show()

    def update_display(self, action: str, emotion: str):
        if not self.mascot:
            return

        if "左" in action or "左移" in action:
            x, y = self.mascot.get_position()
            self.mascot.set_position(max(0, x - 50), y)
        elif "右" in action or "右移" in action:
            x, y = self.mascot.get_position()
            self.mascot.set_position(x + 50, y)
        elif "上" in action or "上移" in action:
            x, y = self.mascot.get_position()
            self.mascot.set_position(x, max(0, y - 50))
        elif "下" in action or "下移" in action:
            x, y = self.mascot.get_position()
            self.mascot.set_position(x, y + 50)

        if "眨眼" in action or "wink" in action.lower():
            self._animate_wink()
        elif "歪头" in action:
            self._animate_tilt()
        elif "犯困" in emotion or "困" in action:
            self._animate_sleepy()

    def _animate_wink(self):
        pass

    def _animate_tilt(self):
        pass

    def _animate_sleepy(self):
        pass

    def set_dialogue(self, text: str):
        pass

    def close(self):
        if self.mascot:
            self.mascot.close()
