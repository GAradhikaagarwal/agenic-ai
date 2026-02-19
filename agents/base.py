from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, TYPE_CHECKING

from agents.messages import AgentMessage

if TYPE_CHECKING:
    from agents.executor import AgentExecutor


class BaseAgent(ABC):
    name: str

    @abstractmethod
    def handle(self, message: AgentMessage, executor: "AgentExecutor") -> List[AgentMessage]:
        raise NotImplementedError

