import cv2
import base64
import io
import time
from PIL import Image
from typing import Optional

class VisionSubsystem:
    def __init__(self, camera_index: int = 0, capture_interval: int = 20):
        self.camera_index = camera_index
        self.capture_interval = capture_interval
        self.cap: Optional[cv2.VideoCapture] = None
        self.last_frame_time = 0
        self._is_running = False

    def start(self):
        self.cap = cv2.VideoCapture(self.camera_index)
        if not self.cap.isOpened():
            raise RuntimeError("无法打开摄像头，请检查设备是否连接")
        self._is_running = True

    def stop(self):
        self._is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None

    def get_frame(self) -> Optional[str]:
        if not self.cap or not self.cap.isOpened():
            return None

        ret, frame = self.cap.read()
        if not ret:
            return None

        _, buffer = cv2.imencode('.jpg', frame)
        img_bytes = buffer.tobytes()
        b64_encoded = base64.b64encode(img_bytes).decode('utf-8')
        return b64_encoded

    def should_capture(self) -> bool:
        current_time = time.time()
        if current_time - self.last_frame_time >= self.capture_interval:
            self.last_frame_time = current_time
            return True
        return False

    def capture_and_encode(self) -> Optional[str]:
        if self.should_capture():
            return self.get_frame()
        return None

    def describe_frame(self, frame_base64: str) -> str:
        return "画面中有用户在电脑前工作"

    def get_camera_status(self) -> dict:
        return {
            "is_running": self._is_running,
            "camera_index": self.camera_index,
            "capture_interval": self.capture_interval,
            "device_opened": self.cap.isOpened() if self.cap else False
        }
