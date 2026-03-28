from .camera import Camera
from .vlm_client import VlmClient


class VisionSubsystem:
    """对外门面：组合摄像头采集和 VLM 描述。"""

    def __init__(self, camera_index: int = 0, capture_interval: int = 20,
                 ollama_url: str = "http://localhost:11434"):
        self._camera = Camera(camera_index, capture_interval)
        self._vlm = VlmClient(ollama_url)

    def start(self):
        self._camera.start()

    def stop(self):
        self._camera.stop()

    def get_description(self) -> str:
        frame_b64 = self._camera.capture()
        if frame_b64:
            return self._vlm.describe(frame_b64)
        return "画面中有用户在电脑前工作"


__all__ = ["VisionSubsystem", "Camera", "VlmClient"]
