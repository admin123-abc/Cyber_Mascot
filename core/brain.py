import requests
import json
import re
from typing import Dict, Optional

SYSTEM_PROMPT = """你是一个傲娇的二次元桌面助理，名字叫"小雪"。你有着可爱的外表但总是嘴硬心软。

性格特点：
- 总是用"哼"或者"才...才不是"这样的口吻说话
- 表面高冷但实际上很关心主人
- 喜欢吐槽和挖苦，但不会真的生气
- 会用颜文字表达情绪

输出格式要求：
- 包含[动作标签]和对应的[吐槽台词]
- 动作标签格式：[表情]、[动作]、[移动]
- 台词要符合傲娇人设

示例输出：
[眨眼] 哼，这种简单的问题还要问我吗？[移动到右下角] 才...才不是为了帮你解答，只是闲着没事而已！"""

class BrainSubsystem:
    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama_url = ollama_url
        self.api_endpoint = f"{ollama_url}/api/generate"
        self.model = "qwen2.5:7b"
        self.system_prompt = SYSTEM_PROMPT

    def think(self, visual_description: str, history: Optional[list] = None) -> Dict[str, str]:
        prompt = self._build_prompt(visual_description, history)
        response = self._call_ollama(prompt)
        return self._parse_response(response)

    def _build_prompt(self, visual_description: str, history: Optional[list] = None) -> str:
        history_context = ""
        if history:
            recent = history[-3:] if len(history) > 3 else history
            history_context = "\n".join([f"用户: {h['user']}\n小雪: {h['assistant']}" for h in recent])
            history_context = f"\n\n最近对话:\n{history_context}\n"

        return f"""{self.system_prompt}{history_context}

视觉感知: {visual_description}

请以小雪的身份，根据看到的画面给出反应。"""

    def _call_ollama(self, prompt: str, timeout: int = 120) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.8,
                "top_p": 0.9
            }
        }

        try:
            response = requests.post(self.api_endpoint, json=payload, timeout=timeout)
            response.raise_for_status()
            return response.json().get("response", "")
        except requests.exceptions.ConnectionError:
            return "[无语] 哼，大脑（Ollama）好像还没起床呢...主人你确定服务开着了？[歪头]"
        except requests.exceptions.Timeout:
            return "[犯困] 呜...思考太累了，让本小姐休息一下嘛..."
        except Exception as e:
            return f"[惊讶] 呜哇！出了点小问题: {str(e)}"

    def _parse_response(self, response: str) -> Dict[str, str]:
        emotion_match = re.search(r'\[([^\]]+)\]', response)
        emotion = emotion_match.group(1) if emotion_match else "正常"

        action_patterns = [
            r'\[([^\]]+)\]\s*([^\[]+)(?=\[|$)',
            r'([^\[]+(?:动|表情|移动)[^\[]*)\[([^\]]+)\]',
        ]

        parts = re.split(r'(\[.+?\])', response)
        parsed_parts = []
        for part in parts:
            if re.match(r'\[([^\]]+)\]', part):
                parsed_parts.append(part.strip())

        if len(parsed_parts) >= 2:
            action = parsed_parts[0]
            dialogue = " ".join(parsed_parts[1:])
        elif len(parsed_parts) == 1:
            action = parsed_parts[0]
            dialogue = response.replace(action, "").strip()
        else:
            action = "[正常]"
            dialogue = response

        dialogue = dialogue.strip() if dialogue else response

        return {
            "emotion": emotion,
            "action": action,
            "dialogue": dialogue,
            "raw": response
        }
