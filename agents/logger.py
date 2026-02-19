from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents.messages import AgentMessage


class ConversationLogger:
    def __init__(self, log_path: str = "logs/conversation.jsonl"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, message: AgentMessage) -> None:
        record: Dict[str, Any] = {
            "conversation_id": message.conversation_id,
            "message_id": message.message_id,
            "timestamp": message.timestamp,
            "sender": message.sender,
            "recipient": message.recipient,
            "kind": message.kind,
            "text": message.text,
            "payload": message.payload,
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_recent(
        self,
        *,
        limit: int = 200,
        conversation_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        if not self.log_path.exists():
            return []

        out: List[Dict[str, Any]] = []
        try:
            lines = self.log_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []

        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if conversation_id and obj.get("conversation_id") != conversation_id:
                continue
            out.append(obj)
            if len(out) >= limit:
                break
        return list(reversed(out))

