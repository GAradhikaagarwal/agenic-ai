from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List
import uuid

from agents.base import BaseAgent
from agents.messages import AgentMessage


def new_conversation_id() -> str:
    return str(uuid.uuid4())


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass
class OrchestratorAgent(BaseAgent):
    name: str = "orchestrator"

    def handle(self, message: AgentMessage, executor) -> List[AgentMessage]:
        convo_state = executor.state.setdefault(message.conversation_id, {})

        if message.sender == "user" and message.kind == "request":
            query = str(message.payload.get("query", "") or "").strip()
            urls = message.payload.get("urls") or []
            to = str(message.payload.get("to", "") or "").strip()
            max_results = _safe_int(message.payload.get("max_results"), 5)
            dry_run = bool(message.payload.get("dry_run", True))

            if (not query and not urls) or not to:
                return [
                    AgentMessage.new(
                        conversation_id=message.conversation_id,
                        sender=self.name,
                        recipient="user",
                        kind="response",
                        text="Usage: provide payload {'query': '...', 'to': 'user@example.com'} (or 'urls': [...])",
                        payload={"ok": False},
                    )
                ]

            convo_state["to"] = to
            convo_state["dry_run"] = dry_run
            convo_state["max_results"] = max_results

            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient="web_research",
                    kind="request",
                    text=f"Research: {query}" if query else "Research: provided URLs",
                    payload={"query": query, "urls": urls, "max_results": max_results},
                )
            ]

        if message.sender == "web_research" and message.kind == "response":
            to = str(convo_state.get("to", "") or "").strip()
            dry_run = bool(convo_state.get("dry_run", True))
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient="mail_sender",
                    kind="request",
                    text=f"Send research email to {to}",
                    payload={"to": to, "research": message.payload, "dry_run": dry_run},
                )
            ]

        if message.sender == "mail_sender" and message.kind == "response":
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient="user",
                    kind="response",
                    text=message.text,
                    payload=message.payload,
                )
            ]

        return []
