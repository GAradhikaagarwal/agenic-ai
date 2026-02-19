from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List, Optional

from agents.base import BaseAgent
from agents.logger import ConversationLogger
from agents.messages import AgentMessage


class AgentExecutor:
    def __init__(
        self,
        *,
        agents: Dict[str, BaseAgent],
        logger: Optional[ConversationLogger] = None,
    ):
        self.agents = agents
        self.logger = logger or ConversationLogger()
        self.state: Dict[str, dict] = {}

    def run(self, initial_message: AgentMessage, *, max_steps: int = 50) -> List[AgentMessage]:
        queue: Deque[AgentMessage] = deque([initial_message])
        transcript: List[AgentMessage] = []
        steps = 0

        while queue:
            msg = queue.popleft()
            transcript.append(msg)
            if self.logger:
                self.logger.log(msg)

            steps += 1
            if steps > max_steps:
                raise RuntimeError(f"Max steps exceeded ({max_steps}). Possible agent loop.")

            agent = self.agents.get(msg.recipient)
            if not agent:
                continue

            responses = agent.handle(msg, self) or []
            for r in responses:
                queue.append(r)

        return transcript

