import requests

_PROMPT = "请用一句中文简洁描述画面中人物正在做什么，不超过20字。"


def _local_session() -> requests.Session:
    """创建一个完全不走代理的 Session，专用于 localhost 连接。"""
    s = requests.Session()
    s.trust_env = False
    return s


class VlmClient:
    """唯一职责：把 base64 图像发给多模态模型，返回自然语言描述。"""

    def __init__(self, base_url: str, model: str = "gemma3:4b"):
        self._url = f"{base_url}/api/generate"
        self._model = model
        self._session = _local_session()

    def describe(self, image_b64: str) -> str:
        payload = {
            "model": self._model,
            "prompt": _PROMPT,
            "images": [image_b64],
            "stream": False,
        }
        try:
            resp = self._session.post(self._url, json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
        except Exception as e:
            print(f"[Vision] VLM 调用失败: {e}")
            return "画面中有用户在电脑前工作"
