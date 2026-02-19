from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.logger import ConversationLogger  # noqa: E402


STATIC_DIR = Path(__file__).parent / "static"
LOGGER = ConversationLogger(str(ROOT / "logs" / "conversation.jsonl"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            index_path = STATIC_DIR / "index.html"
            if not index_path.exists():
                self._send(404, "text/plain; charset=utf-8", b"Missing ui/static/index.html")
                return
            body = index_path.read_bytes()
            self._send(200, "text/html; charset=utf-8", body)
            return

        if parsed.path == "/api/messages":
            qs = parse_qs(parsed.query)
            try:
                limit = int((qs.get("limit") or ["200"])[0])
            except ValueError:
                limit = 200
            conversation_id = (qs.get("conversation_id") or [None])[0]

            messages = LOGGER.read_recent(limit=limit, conversation_id=conversation_id)
            body = json.dumps(messages, ensure_ascii=False, indent=2).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
            return

        self._send(404, "text/plain; charset=utf-8", b"Not found")


def main() -> None:
    host = "127.0.0.1"
    port = 8000
    server = HTTPServer((host, port), Handler)
    print(f"Conversation UI: http://{host}:{port}")
    print(f"Log file: {LOGGER.log_path}")
    server.serve_forever()


if __name__ == "__main__":
    main()

