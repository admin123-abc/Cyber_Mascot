import re

# 匹配开头的情绪标签，如 [开心]、[担心] 等
_EMOTION_TAG_RE = re.compile(
    r'^\s*[(\[（【]?\s*(开心|平静|担心|生气|害羞)\s*[)\]）】]?\s*\n?',
    re.MULTILINE,
)

# 其余杂散括号及内容（情绪标签已被上面提取，这里清掉残留）
_BRACKET_RE = re.compile(r'[\(\（\[\【\{][^\)\）\]\】\}]{0,80}[\)\）\]\】\}]')

# *动作* **加粗** 等 markdown 残留
_MARKDOWN_RE = re.compile(r'\*{1,3}[^*]{0,60}\*{1,3}')

# 连续空白压缩
_WHITESPACE_RE = re.compile(r'\s+')

VALID_EMOTIONS = {"开心", "平静", "担心", "生气", "害羞"}


class ResponseParser:
    """唯一职责：从 LLM 原始文本中提取情绪标签和干净对白。
    emotion 字段传给 Mouth 选参考音频，dialogue 字段直送 TTS。
    """

    def parse(self, raw: str) -> dict:
        emotion, dialogue = self._extract(raw)
        return {
            "emotion":  emotion,
            "action":   "",
            "dialogue": dialogue,
            "raw":      raw,
        }

    @staticmethod
    def _extract(text: str) -> tuple[str, str]:
        # 1. 提取并移除开头的情绪标签
        emotion = ""
        m = _EMOTION_TAG_RE.match(text)
        if m:
            emotion = m.group(1)
            text = text[m.end():]

        # 2. 清洗剩余杂质
        text = _BRACKET_RE.sub("", text)
        text = _MARKDOWN_RE.sub("", text)
        text = _WHITESPACE_RE.sub(" ", text).strip()

        return emotion, text
