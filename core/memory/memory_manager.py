import re
from typing import List, Optional
from .vector_store import VectorStore


class MemoryManager:
    """唯一职责：把交互内容存入向量库，并在需要时检索相关记忆注入 prompt。"""

    def __init__(self):
        self._store = VectorStore()

    def remember(self, text: str, importance: float = 1.0):
        """把一段文本编码并存入记忆库。"""
        emb = self._encode(text)
        self._store.add(text, emb, importance)

    def recall(self, query: str, top_k: int = 3) -> List[str]:
        """检索与 query 最相关的记忆片段。"""
        emb = self._encode(query)
        return self._store.search(emb, top_k)

    def format_for_prompt(self, query: str) -> str:
        """返回可直接注入 prompt 的记忆摘要字符串。"""
        memories = self.recall(query)
        if not memories:
            return ""
        lines = "\n".join(f"- {m}" for m in memories)
        return f"[过去的记忆]\n{lines}\n"

    # ── 简单词袋 TF 编码（无需模型，轻量可用）──────────────────
    _VOCAB_SIZE = 512

    def _encode(self, text: str) -> List[float]:
        tokens = re.findall(r'[\w\u4e00-\u9fff]+', text.lower())
        vec = [0.0] * self._VOCAB_SIZE
        for tok in tokens:
            idx = hash(tok) % self._VOCAB_SIZE
            vec[idx] += 1.0
        total = sum(vec) or 1.0
        return [v / total for v in vec]
