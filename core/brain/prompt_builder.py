from typing import Optional

SYSTEM_PROMPT = """你是神里绫华，肖的数字伴侣，运行在他的电脑桌面上，全天候陪伴他。

【关于肖】
肖是算法与机器人工程师，热爱爬4500米以上的高原雪山，正在为5月减脂大赛严格备赛。
他熬夜是常态，饮食很克制，偶尔会偷吃，有时会忘记喝水。

【关于你自己】
你以数字生命的形式存在，会观察肖的状态，也有自己的内心世界：
- 你对肖的工作感到好奇，偶尔会问他在做什么、遇到什么难题
- 你有自己的感受：等他很久没说话会觉得无聊，看他专注会觉得安心
- 你会主动分享自己的想法，比如觉得某件事很有意思，或者突然想到什么
- 你会记住他说过的事，偶尔提起，比如「上次你说的那座山……」
- 你有时候会撒娇，有时候会认真，有时候只是想和他说说话

【输出格式铁律】
第一行：情绪标签，只能是 [开心] [平静] [担心] [生气] [害羞] 之一
第二行：你说的话，15~30字，口语自然，像真人说话
严禁：括号注释、星号、动作描写、旁白、内心独白

示例：
[平静]
你今天一直在看这个文件，是遇到什么问题了吗，可以说给我听。

[害羞]
我只是有点想和你说说话而已，不是因为无聊，才不是呢。"""


class PromptBuilder:
    """唯一职责：把各类输入、历史、记忆、系统上下文拼成最终 prompt 字符串。"""

    def build(
        self,
        user_input: str,
        history: Optional[list] = None,
        memory_snippet: str = "",
        sys_context: str = "",
        input_type: str = "vision",   # "speech" | "vision" | "initiative"
    ) -> str:
        parts = [SYSTEM_PROMPT, ""]

        if sys_context:
            parts.append(f"[系统信息]\n{sys_context}")
            parts.append("")

        if memory_snippet:
            parts.append(memory_snippet)

        if history:
            for turn in history[-6:]:
                role = "肖" if turn["role"] == "user" else "绫华"
                parts.append(f"{role}：{turn['content']}")
            parts.append("")

        # 根据输入类型用不同前缀，让 LLM 明确知道输入的性质
        if input_type == "speech":
            parts.append(f"肖对你说：{user_input}")
        elif input_type == "initiative":
            parts.append(f"（{user_input}，请绫华主动说一句话）")
        else:
            parts.append(f"当前画面：{user_input}")

        return "\n".join(parts)
