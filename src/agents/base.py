"""Base Agent — abstract class for all agents."""
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    def __init__(self, name: str, llm=None):
        self.name = name
        self.llm = llm
        self.kernel = None
        self._state = "idle"
        self._tasks = 0
        self._errors = 0
        self._latency = 0

    async def start(self):
        self._state = "running"

    async def stop(self):
        self._state = "stopped"

    @abstractmethod
    async def execute(self, payload: dict) -> dict:
        pass
