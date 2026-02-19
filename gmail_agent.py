#!/usr/bin/env python3
"""
LangChain Gmail Summarizing Agent
Main entry point for the email summarization agent.
"""
import os
import argparse
from dotenv import load_dotenv
from gmail_client import GmailClient
from email_summarizer import EmailSummarizer, ConversationEmailSummarizer


class GmailSummarizerAgent:
    """Main agent for Gmail email summarization."""
    
    def __init__(self, credentials_path: str = "credentials.json"):
        self.gmail_client = GmailClient(credentials_path)
        self.summarizer = EmailSummarizer(credentials_path)
        self.thread_summarizer = ConversationEmailSummarizer(credentials_path)
    
    def summarize_inbox(self, max_emails: int = 10):
        """Summarize recent inbox emails."""
        print(f"Fetching {max_emails} recent emails...")
        emails = self.gmail_client.fetch_recent_emails(max_emails)
        
        print(f"Found {len(emails)} emails. Generating summaries...")
        summary = self.summarizer.summarize_batch(emails)
        
        print(summary)
        return summary
    
    def summarize_unread(self, max_emails: int = 10):
        """Summarize unread emails."""
        print(f"Fetching {max_emails} unread emails...")
        messages = self.gmail_client.get_messages(query="is:unread", max_results=max_emails)
        
        emails = []
        for msg in messages:
            email_data = self.gmail_client.get_email_content(msg['id'])
            emails.append(email_data)
        
        print(f"Found {len(emails)} unread emails. Generating summaries...")
        summary = self.summarizer.summarize_batch(emails)
        
        print(summary)
        return summary
    
    def search_and_summarize(self, query: str, max_emails: int = 10):
        """Search emails and summarize results."""
        print(f"Searching for: {query}")
        messages = self.gmail_client.get_messages(query=query, max_results=max_emails)
        
        emails = []
        for msg in messages:
            email_data = self.gmail_client.get_email_content(msg['id'])
            emails.append(email_data)
        
        print(f"Found {len(emails)} emails. Generating summaries...")
        summary = self.summarizer.summarize_batch(emails)
        
        print(summary)
        return summary
    
    def interactive_mode(self):
        """Run agent in interactive mode."""
        print("=" * 50)
        print("Gmail Summarizer Agent - Interactive Mode")
        print("=" * 50)
        print("\nAvailable commands:")
        print("  inbox [n]   - Summarize n recent inbox emails (default: 10)")
        print("  unread [n] - Summarize n unread emails (default: 10)")
        print("  search <query> - Search and summarize emails")
        print("  help       - Show this help message")
        print("  exit       - Exit the program")
        print()
        
        while True:
            try:
                user_input = input("> ").strip()
                
                if not user_input:
                    continue
                
                parts = user_input.split(maxsplit=2)
                command = parts[0].lower()
                
                if command == "exit":
                    print("Goodbye!")
                    break
                
                elif command == "help":
                    print("\nAvailable commands:")
                    print("  inbox [n]   - Summarize n recent inbox emails (default: 10)")
                    print("  unread [n] - Summarize n unread emails (default: 10)")
                    print("  search <query> - Search and summarize emails")
                    print("  help       - Show this help message")
                    print("  exit       - Exit the program")
                
                elif command == "inbox":
                    n = int(parts[1]) if len(parts) > 1 else 10
                    self.summarize_inbox(n)
                
                elif command == "unread":
                    n = int(parts[1]) if len(parts) > 1 else 10
                    self.summarize_unread(n)
                
                elif command == "search":
                    if len(parts) < 2:
                        print("Usage: search <query>")
                    else:
                        self.search_and_summarize(parts[1])
                
                else:
                    print(f"Unknown command: {command}")
                    print("Type 'help' for available commands.")
            
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")


def main():
    """Main entry point."""
    load_dotenv()
    parser = argparse.ArgumentParser(description="Gmail Summarizer Agent")
    parser.add_argument("--credentials", "-c", default="credentials.json", 
                        help="Path to legacy credentials file (optional when using .env)")
    parser.add_argument("--mode", "-m", choices=["inbox", "unread", "interactive"],
                        default="interactive", help="Execution mode")
    parser.add_argument("--count", "-n", type=int, default=10,
                        help="Number of emails to process")
    parser.add_argument("--query", "-q", type=str, default="in:inbox",
                        help="Gmail search query")
    
    args = parser.parse_args()

    if not os.path.exists(args.credentials):
        print(f"[INFO] Legacy credentials file not found at {args.credentials}. Using .env configuration.")

    # Run the agent
    agent = GmailSummarizerAgent(args.credentials)
    
    if args.mode == "inbox":
        agent.summarize_inbox(args.count)
    elif args.mode == "unread":
        agent.summarize_unread(args.count)
    elif args.mode == "interactive":
        agent.interactive_mode()


if __name__ == "__main__":
    main()
