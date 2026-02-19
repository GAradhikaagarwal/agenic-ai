"""
MCP Server for Gmail Integration
This MCP server exposes Gmail functionality to LLMs through the Model Context Protocol.
"""
import os
import json
import asyncio
from typing import Any, List, Optional
from email.parser import Parser
from email.policy import default

try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent
    from mcp.server.stdio import stdio_server
except ImportError:
    # Fallback for older MCP versions
    from mcp import Server, Tool, TextContent


class GmailMCPServer:
    """MCP Server that provides Gmail tools to LangChain agents."""
    
    def __init__(self, credentials_path: str = "credentials.json"):
        self.credentials_path = credentials_path
        self.server = Server("gmail-summarizer")
        self._setup_tools()
    
    def _setup_tools(self):
        """Setup MCP tools for Gmail operations."""
        
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            return [
                Tool(
                    name="gmail_fetch_emails",
                    description="Fetch recent emails from Gmail inbox",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_results": {
                                "type": "number",
                                "description": "Maximum number of emails to fetch",
                                "default": 10
                            },
                            "query": {
                                "type": "string",
                                "description": "Gmail search query (e.g., 'is:unread', 'from:example.com')",
                                "default": "in:inbox"
                            }
                        }
                    }
                ),
                Tool(
                    name="gmail_get_email",
                    description="Get details of a specific email by ID",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "email_id": {
                                "type": "string",
                                "description": "The Gmail message ID"
                            }
                        }
                    }
                ),
                Tool(
                    name="gmail_search_emails",
                    description="Search emails using Gmail query syntax",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Gmail search query"
                            },
                            "max_results": {
                                "type": "number",
                                "description": "Maximum results",
                                "default": 10
                            }
                        }
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> List[TextContent]:
            from gmail_client import GmailClient
            
            gmail = GmailClient(self.credentials_path)
            
            if name == "gmail_fetch_emails":
                max_results = arguments.get("max_results", 10)
                emails = gmail.fetch_recent_emails(max_results)
                return [TextContent(type="text", text=json.dumps(emails, indent=2))]
            
            elif name == "gmail_get_email":
                email_id = arguments.get("email_id")
                if not email_id:
                    return [TextContent(type="text", text="Error: email_id is required")]
                email_data = gmail.get_email_content(email_id)
                return [TextContent(type="text", text=json.dumps(email_data, indent=2))]
            
            elif name == "gmail_search_emails":
                query = arguments.get("query", "in:inbox")
                max_results = arguments.get("max_results", 10)
                messages = gmail.get_messages(query, max_results)
                emails = []
                for msg in messages:
                    email_data = gmail.get_email_content(msg['id'])
                    emails.append(email_data)
                return [TextContent(type="text", text=json.dumps(emails, indent=2))]
            
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


async def main():
    """Main entry point for MCP server."""
    credentials_path = os.environ.get("CREDENTIALS_PATH", "credentials.json")
    server = GmailMCPServer(credentials_path)
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
