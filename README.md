# LangChain Gmail Summarizer Agent

A powerful email summarization agent built with LangChain and Gmail API, with MCP (Model Context Protocol) integration.

## 📋 Prerequisites

1. **Python 3.8+** installed
2. **Google Cloud Project** with Gmail API enabled
3. **OpenAI API Key** (for LLM summarization)

## 🚀 Quick Setup Guide

### Step 1: Get Gmail API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable **Gmail API** in the API Library
4. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Set application type to **Desktop App**
6. Download the credentials JSON file
7. Use the `get_refresh_token.py` script (included) to get your refresh token

### Step 2: Configure credentials.json

Edit `credentials.json` with your actual credentials:

```json
{
  "gmail": {
    "client_id": "YOUR_CLIENT_ID",
    "client_secret": "YOUR_CLIENT_SECRET",
    "refresh_token": "YOUR_REFRESH_TOKEN",
    "user": "me"
  },
  "openai": {
    "api_key": "YOUR_OPENAI_API_KEY"
  }
}
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Agent

```bash
# Interactive mode
python gmail_agent.py

# Summarize inbox
python gmail_agent.py --mode inbox --count 10

# Summarize unread emails
python gmail_agent.py --mode unread --count 5

# Search and summarize
python gmail_agent.py --mode search --query "from:example.com"
```

## 🔧 MCP Integration

### What is MCP?

MCP (Model Context Protocol) allows LLMs to connect to external tools and data sources. Our MCP server exposes Gmail functionality to any MCP-compatible LLM client.

### Running MCP Server

```bash
# Start the MCP server (for integration with other tools)
python mcp_gmail_server.py
```

### MCP Configuration

Add to your MCP client config:

```json
{
  "mcpServers": {
    "gmail": {
      "command": "python",
      "args": ["mcp_gmail_server.py"],
      "env": {
        "CREDENTIALS_PATH": "credentials.json"
      }
    }
  }
}
```

### Available MCP Tools

| Tool | Description |
|------|-------------|
| `gmail_fetch_emails` | Fetch recent emails from inbox |
| `gmail_get_email` | Get details of a specific email |
| `gmail_search_emails` | Search emails using Gmail query syntax |

## 📁 Project Structure

```
langchain-gmail-agent/
├── credentials.json       # API credentials (YOU MUST FILL THIS)
├── requirements.txt       # Python dependencies
├── gmail_client.py        # Gmail API client
├── email_summarizer.py     # LangChain summarization logic
├── gmail_agent.py         # Main agent script
├── mcp_gmail_server.py    # MCP server for LLM integration
├── mcp_config.json        # MCP configuration template
└── README.md             # This file
```

## 🔐 Getting a Refresh Token

Use the included `get_refresh_token.py` script to get your Gmail refresh token:

```bash
python get_refresh_token.py
```

This will open a browser for OAuth authentication and save the refresh token.

## 💡 Usage Examples

### Python API

```python
from gmail_agent import GmailSummarizerAgent

agent = GmailSummarizerAgent("credentials.json")

# Summarize recent inbox
agent.summarize_inbox(10)

# Summarize unread
agent.summarize_unread(5)

# Custom search
agent.search_and_summarize("label:important", 10)
```

### MCP with Claude Desktop

1. Add the MCP server config to your Claude Desktop config
2. Claude can now use Gmail tools directly

## ⚠️ Security Notes

- **Never commit** `credentials.json` to version control
- Add `credentials.json` to `.gitignore`
- Store sensitive credentials in environment variables in production

## 🤝 Contributing

Contributions welcome! Please open an issue or submit a PR.

## 📄 License

MIT License

---

# Multi-Agent Web Research → Email (New)

This repo now also includes a small multi-agent orchestrator that:
1) searches/scrapes the web for a query, and
2) emails the collected info to a specified recipient (formatted), and
3) logs all agent-to-agent messages to a JSONL file you can view in a simple UI.

## Run (dry-run by default)

```bash
python main.py --to you@example.com --query "your topic" --max-results 5
```

## Actually send email

```bash
python main.py --to you@example.com --query "your topic" --send
```

When using `--send`, the script will trigger a Google OAuth flow if needed and store a separate token in `token_send.json`.

## View conversation UI

```bash
python ui/server.py
```

Then open `http://127.0.0.1:8000` and (optionally) paste the `conversation_id` printed by `main.py` to filter.

## Run tests

```bash
python -m unittest discover -v
```
