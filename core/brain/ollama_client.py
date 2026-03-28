import requests


def _local_session() -> requests.Session:
    """创建一个完全不走代理的 Session，专用于 localhost 连接。"""
    s = requests.Session()
    s.trust_env = False  # 忽略 http_proxy / ALL_PROXY 等环境变量
    return s


class OllamaClient:
    """唯一职责：向 Ollama HTTP API 发请求，返回原始文本。"""

    def __init__(self, base_url: str, model: str):
        self._url = f"{base_url}/api/generate"
        self._model = model
        self._session = _local_session()

    def generate(self, prompt: str) -> str:
        payload = {
            "model": self._model,
            "prompt": prompt,
            "stream": False,
        }
        resp = self._session.post(self._url, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json().get("response", "")
