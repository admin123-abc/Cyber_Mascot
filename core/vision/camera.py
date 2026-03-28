import cv2
import base64
import time
from typing import Optional


class Camera:
    """唯一职责：从摄像头采集帧并编码为 base64 JPEG。"""

    def __init__(self, index: int = 0, capture_interval: int = 20):
        self._index = index
        self._interval = capture_interval
        self._cap: Optional[cv2.VideoCapture] = None
        self._last_capture = 0

    def start(self):
        self._cap = cv2.VideoCapture(self._index)
        if not self._cap.isOpened():
            raise RuntimeError(f"无法打开摄像头 index={self._index}")

    def stop(self):
        if self._cap:
            self._cap.release()
            self._cap = None

    def capture(self) -> Optional[str]:
        """按 interval 节流；返回 base64 字符串，失败返回 None。"""
        now = time.time()
        if now - self._last_capture < self._interval:
            return None
        if not self._cap or not self._cap.isOpened():
            return None
        ret, frame = self._cap.read()
        if not ret:
            return None
        self._last_capture = now
        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return base64.b64encode(buf.tobytes()).decode("utf-8")
