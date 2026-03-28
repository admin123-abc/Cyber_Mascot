from .ollama_client import OllamaClient
from .prompt_builder import PromptBuilder
from .response_parser import ResponseParser


class BrainSubsystem:
    """对外门面：组合三个单职责类，保持向后兼容接口。"""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "gemma3:4b"):
        self._client = OllamaClient(ollama_url, model)
        self._builder = PromptBuilder()
        self._parser = ResponseParser()

    def think(
        self,
        visual_description: str,
        history=None,
        memory_snippet: str = "",
        sys_context: str = "",
        input_type: str = "vision",
    ) -> dict:
        prompt = self._builder.build(
            visual_description, history,
            memory_snippet=memory_snippet,
            sys_context=sys_context,
            input_type=input_type,
        )
        raw = self._client.generate(prompt)
        return self._parser.parse(raw)


__all__ = ["BrainSubsystem", "OllamaClient", "PromptBuilder", "ResponseParser"]
