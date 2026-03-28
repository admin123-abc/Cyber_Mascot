import json
import math
import os
import time
from dataclasses import dataclass, field, asdict
from typing import List, Optional

MEMORY_FILE = os.path.join(os.path.dirname(__file__), "memories.json")


@dataclass
class Memory:
    text: str
    embedding: List[float]
    timestamp: float = field(default_factory=time.time)
    importance: float = 1.0


class VectorStore:
    """轻量余弦相似度向量库，无需外部依赖，数据持久化到 JSON 文件。"""

    def __init__(self, path: str = MEMORY_FILE):
        self._path = path
        self._memories: List[Memory] = []
        self._load()

    # ── 基础操作 ──────────────────────────────────────────────
    def add(self, text: str, embedding: List[float], importance: float = 1.0):
        self._memories.append(Memory(text, embedding, time.time(), importance))
        self._save()

    def search(self, query_embedding: List[float], top_k: int = 5) -> List[str]:
        if not self._memories:
            return []
        scored = [
            (self._cosine(query_embedding, m.embedding) * m.importance, m.text)
            for m in self._memories
        ]
        scored.sort(reverse=True)
        return [text for _, text in scored[:top_k]]

    def all_texts(self) -> List[str]:
        return [m.text for m in self._memories]

    # ── 持久化 ────────────────────────────────────────────────
    def _save(self):
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump([asdict(m) for m in self._memories], f, ensure_ascii=False, indent=2)

    def _load(self):
        if not os.path.exists(self._path):
            return
        with open(self._path, encoding="utf-8") as f:
            data = json.load(f)
        self._memories = [Memory(**d) for d in data]

    # ── 工具 ──────────────────────────────────────────────────
    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        return dot / (na * nb + 1e-9)
