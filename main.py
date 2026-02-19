#!/usr/bin/env python3
import argparse

from agents.executor import AgentExecutor
from agents.logger import ConversationLogger
from agents.messages import AgentMessage
from agents.orchestrator_agent import OrchestratorAgent, new_conversation_id
from agents.web_research_agent import WebResearchAgent
from agents.mail_sender_agent import MailSenderAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-agent web research -> email orchestrator")
    parser.add_argument("--to", required=True, help="Recipient email address")
    parser.add_argument("--query", required=True, help="Web research query")
    parser.add_argument("--max-results", type=int, default=5, help="Max sources to fetch")
    parser.add_argument(
        "--send",
        action="store_true",
        help="Actually send the email (default is dry-run)",
    )
    parser.add_argument(
        "--log-path",
        default="logs/conversation.jsonl",
        help="Conversation log file path",
    )

    args = parser.parse_args()

    conversation_id = new_conversation_id()
    logger = ConversationLogger(args.log_path)
    executor = AgentExecutor(
        agents={
            "orchestrator": OrchestratorAgent(),
            "web_research": WebResearchAgent(),
            "mail_sender": MailSenderAgent(),
        },
        logger=logger,
    )

    initial = AgentMessage.new(
        conversation_id=conversation_id,
        sender="user",
        recipient="orchestrator",
        kind="request",
        payload={
            "to": args.to,
            "query": args.query,
            "max_results": args.max_results,
            "dry_run": (not args.send),
        },
    )

    transcript = executor.run(initial)
    final_msgs = [m for m in transcript if m.recipient == "user" and m.kind == "response"]
    if final_msgs:
        print(final_msgs[-1].text)
    else:
        print("No final response produced.")

    print(f"conversation_id={conversation_id}")
    print(f"log={logger.log_path}")
    print("UI: python ui/server.py")


if __name__ == "__main__":
    main()
