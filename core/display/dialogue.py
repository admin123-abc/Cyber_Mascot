from PyQt5.QtWidgets import QLabel
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont


class DialogueBubble:
    """
    唯一职责：在角色上方显示台词气泡，自动定时隐藏。
    不持有渲染器引用，位置由外部调用 show_at() 传入。
    """

    def __init__(self, display_ms: int = 8000):
        self._label = QLabel()
        self._label.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.ToolTip
        )
        self._label.setAttribute(Qt.WA_TranslucentBackground)
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self._label.setFont(QFont("Noto Sans CJK SC", 13, QFont.Medium))
        self._label.setStyleSheet("""
            QLabel {
                    color: #FFFFFF;
                    background-color: rgba(20, 20, 20, 160);
                    border-radius: 8px;
                    padding: 8px;
                    font-family: 'Microsoft YaHei', sans-serif;
                    font-size: 14px;
                    font-weight: bold;
    }
""")
        self._label.setMaximumWidth(300)
        self._label.hide()
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._label.hide)
        self._display_ms = display_ms

    def show_at(self, text: str, mascot_x: int, mascot_y: int,
                mascot_w: int, mascot_h: int):
        if not text:
            return
        self._label.setText(text)
        self._label.adjustSize()
        lw, lh = self._label.width(), self._label.height()
        lx = mascot_x + (mascot_w - lw) // 2
        ly = mascot_y - lh - 10
        if ly < 0:
            ly = mascot_y + mascot_h + 10
        self._label.move(lx, ly)
        self._label.show()
        self._timer.start(self._display_ms)

    def hide(self):
        self._label.hide()

    def close(self):
        self._label.close()


    def show_at(self, text: str, mascot_x: int, mascot_y: int,
                mascot_w: int, mascot_h: int):
        if not text:
            return
        self._label.setText(text)
        self._label.adjustSize()
        lw, lh = self._label.width(), self._label.height()
        lx = mascot_x + (mascot_w - lw) // 2
        ly = mascot_y - lh - 10
        if ly < 0:
            ly = mascot_y + mascot_h + 10
        self._label.move(lx, ly)
        self._label.show()
        self._timer.start(self._display_ms)

    def hide(self):
        self._label.hide()

    def close(self):
        self._label.close()
