from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

from agents.base import BaseAgent
from agents.messages import AgentMessage
from gmail_client import GmailClient


def _build_research_email(research: Dict[str, Any]) -> Dict[str, str]:
    query = str(research.get("query", "") or "").strip() or "Web research"
    results = research.get("results") or []

    subject = f"Web Research Brief: {query}"

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines: List[str] = []
    lines.append("Web Research Brief")
    lines.append(f"Query: {query}")
    lines.append(f"Generated: {ts}")
    lines.append("")

    if not results:
        lines.append("No results were collected.")
    else:
        for r in results:
            rank = r.get("rank", "")
            url = r.get("url", "")
            ok = r.get("ok", False)
            lines.append(f"{rank}. {url}")
            if not ok:
                lines.append(f"   Error: {r.get('error', 'unknown')}")
                lines.append("")
                continue
            extracted = str(r.get("extracted_text", "") or "").strip()
            if extracted:
                preview = extracted[:800] + ("…" if len(extracted) > 800 else "")
                lines.append(f"   Extract: {preview}")
            lines.append("")

    text_body = "\n".join(lines).strip() + "\n"

    html_items: List[str] = []
    if not results:
        html_items.append("<p>No results were collected.</p>")
    else:
        html_items.append("<ol>")
        for r in results:
            url = str(r.get("url", "") or "")
            ok = bool(r.get("ok", False))
            extracted = str(r.get("extracted_text", "") or "").strip()
            if ok and extracted:
                preview = extracted[:800] + ("…" if len(extracted) > 800 else "")
                html_items.append(
                    "<li>"
                    f"<p><a href=\"{url}\">{url}</a></p>"
                    f"<p><pre style=\"white-space:pre-wrap\">{preview}</pre></p>"
                    "</li>"
                )
            elif ok:
                html_items.append(f"<li><p><a href=\"{url}\">{url}</a></p></li>")
            else:
                html_items.append(
                    "<li>"
                    f"<p>{url}</p>"
                    f"<p><b>Error:</b> {r.get('error', 'unknown')}</p>"
                    "</li>"
                )
        html_items.append("</ol>")

    html_body = (
        "<html><body>"
        "<h2>Web Research Brief</h2>"
        f"<p><b>Query:</b> {query}<br/><b>Generated:</b> {ts}</p>"
        + "".join(html_items)
        + "</body></html>"
    )

    return {"subject": subject, "text": text_body, "html": html_body}


@dataclass
class MailSenderAgent(BaseAgent):
    name: str = "mail_sender"

    def handle(self, message: AgentMessage, executor) -> List[AgentMessage]:
        if message.kind != "request":
            return []

        to = str(message.payload.get("to", "") or "").strip()
        research = message.payload.get("research") or {}
        dry_run = bool(message.payload.get("dry_run", True))

        if not to:
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient=message.sender,
                    kind="response",
                    text="Missing required field: 'to'.",
                    payload={"ok": False},
                )
            ]

        email_parts = _build_research_email(research)

        if dry_run:
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient=message.sender,
                    kind="response",
                    text=f"Dry-run: generated email to {to} (not sent).",
                    payload={
                        "ok": True,
                        "dry_run": True,
                        "to": to,
                        "subject": email_parts["subject"],
                        "body_text": email_parts["text"],
                    },
                )
            ]

        token_path = str(message.payload.get("token_path", "") or "").strip() or "token_send.json"
        credentials_path = (
            str(message.payload.get("credentials_path", "") or "").strip() or "credentials.json"
        )

        try:
            client = GmailClient(
                credentials_path=credentials_path,
                token_path=token_path,
                scopes=["https://www.googleapis.com/auth/gmail.send"],
            )
            send_result = client.send_email(
                to=to,
                subject=email_parts["subject"],
                body_text=email_parts["text"],
                body_html=email_parts["html"],
            )
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient=message.sender,
                    kind="response",
                    text=f"Email sent to {to}.",
                    payload={"ok": True, "dry_run": False, "to": to, "send_result": send_result},
                )
            ]
        except Exception as e:
            return [
                AgentMessage.new(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    recipient=message.sender,
                    kind="response",
                    text=f"Failed to send email: {e}",
                    payload={"ok": False, "dry_run": False, "to": to, "error": str(e)},
                )
            ]

