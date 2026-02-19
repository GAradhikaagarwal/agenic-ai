import unittest
from urllib.parse import quote

from agents.executor import AgentExecutor
from agents.logger import ConversationLogger
from agents.messages import AgentMessage
from agents.orchestrator_agent import OrchestratorAgent, new_conversation_id
from agents.web_research_agent import WebResearchAgent
from agents.mail_sender_agent import MailSenderAgent


class AgentsTestCase(unittest.TestCase):
    def test_web_research_data_url_extracts_text(self) -> None:
        html = "<html><body><h1>Hello</h1><p>World</p></body></html>"
        data_url = "data:text/html," + quote(html)

        conversation_id = new_conversation_id()
        executor = AgentExecutor(
            agents={"web_research": WebResearchAgent()},
            logger=ConversationLogger("logs/test_web_research.jsonl"),
        )

        transcript = executor.run(
            AgentMessage.new(
                conversation_id=conversation_id,
                sender="tester",
                recipient="web_research",
                kind="request",
                payload={"urls": [data_url], "max_results": 1, "max_chars_per_source": 1000},
            ),
            max_steps=5,
        )

        response = transcript[-1]
        self.assertEqual(response.kind, "response")
        self.assertTrue(response.payload.get("ok"))

        results = response.payload.get("results") or []
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].get("ok"))
        self.assertIn("Hello", results[0].get("extracted_text", ""))
        self.assertIn("World", results[0].get("extracted_text", ""))

    def test_orchestrator_urls_dry_run(self) -> None:
        html = "<html><body><h2>Title</h2><p>Body</p></body></html>"
        data_url = "data:text/html," + quote(html)

        conversation_id = new_conversation_id()
        executor = AgentExecutor(
            agents={
                "orchestrator": OrchestratorAgent(),
                "web_research": WebResearchAgent(),
                "mail_sender": MailSenderAgent(),
            },
            logger=ConversationLogger("logs/test_orchestrator.jsonl"),
        )

        transcript = executor.run(
            AgentMessage.new(
                conversation_id=conversation_id,
                sender="user",
                recipient="orchestrator",
                kind="request",
                payload={
                    "to": "someone@example.com",
                    "urls": [data_url],
                    "max_results": 1,
                    "dry_run": True,
                },
            ),
            max_steps=20,
        )

        finals = [m for m in transcript if m.recipient == "user" and m.kind == "response"]
        self.assertTrue(finals, "No final user response produced")
        final = finals[-1]
        self.assertIn("Dry-run", final.text)
        self.assertTrue(final.payload.get("ok"))
        self.assertTrue(final.payload.get("dry_run"))
        self.assertEqual(final.payload.get("to"), "someone@example.com")
        self.assertIn("Web Research Brief", final.payload.get("subject", ""))


if __name__ == "__main__":
    unittest.main()

