#!/usr/bin/env python3
import argparse

from agents.executor import AgentExecutor
from agents.logger import ConversationLogger
from agents.messages import AgentMessage
from agents.orchestrator_agent import OrchestratorAgent, new_conversation_id
from agents.web_research_agent import WebResearchAgent
from agents.mail_sender_agent import MailSenderAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Test client for the multi-agent orchestrator")
    parser.add_argument("--to", default="someone@example.com", help="Recipient email address (dry-run by default)")
    parser.add_argument("--query", default="latest Python release notes", help="Web research query")
    parser.add_argument("--max-results", type=int, default=3, help="Max sources to fetch")
    parser.add_argument("--log-path", default="logs/conversation.jsonl", help="Log file path")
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

    transcript = executor.run(
        AgentMessage.new(
            conversation_id=conversation_id,
            sender="user",
            recipient="orchestrator",
            kind="request",
            payload={
                "to": args.to,
                "query": args.query,
                "max_results": args.max_results,
                "dry_run": True,
            },
        )
    )

    print(f"conversation_id={conversation_id}")
    print(f"messages={len(transcript)}")
    for m in transcript:
        if m.recipient == "user":
            print(f"final: {m.text}")


if __name__ == "__main__":
    main()

