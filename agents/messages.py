from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict
import uuid


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class AgentMessage:
    conversation_id: str
    message_id: str
    timestamp: str
    sender: str
    recipient: str
    kind: str
    text: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def new(
        *,
        conversation_id: str,
        sender: str,
        recipient: str,
        kind: str,
        text: str = "",
        payload: Dict[str, Any] | None = None,
    ) -> "AgentMessage":
        return AgentMessage(
            conversation_id=conversation_id,
            message_id=str(uuid.uuid4()),
            timestamp=_utc_now_iso(),
            sender=sender,
            recipient=recipient,
            kind=kind,
            text=text,
            payload=payload or {},
        )

