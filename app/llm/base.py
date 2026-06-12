from abc import ABC, abstractmethod


class BaseLLM(ABC):
    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> dict:
        ...
