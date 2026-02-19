#!/usr/bin/env python3
"""
Script to fetch and summarize Gmail emails using Groq LLM
"""
import json
from gmail_client import GmailClient
from email_summarizer import EmailSummarizer


def main():
    print("=" * 60)
    print("Gmail Email Summarizer (using Groq)")
    print("=" * 60)
    print()
    
    try:
        # Step 1: Fetch recent emails from Gmail
        print("[1] Fetching recent emails from Gmail...")
        gmail_client = GmailClient()
        emails = gmail_client.fetch_recent_emails(max_results=5)
        
        if not emails:
            print("No emails found!")
            return
        
        print(f"[OK] Found {len(emails)} emails")
        print()
        
        # Step 2: Summarize emails using Groq
        print("[2] Summarizing emails with Groq LLM...")
        summarizer = EmailSummarizer()
        
        # Show summaries
        for i, email in enumerate(emails, 1):
            print(f"\n--- Email {i} ---")
            print(f"Subject: {email['subject']}")
            print(f"From: {email['from']}")
            
            summary = summarizer.summarize_email(email)
            print(f"Summary: {summary}")
            print()
        
        # Show batch summary
        print("\n" + "=" * 60)
        print("BATCH SUMMARY")
        print("=" * 60)
        batch_output = summarizer.summarize_batch(emails)
        print(batch_output)
        
    except FileNotFoundError as e:
        print(f"[ERROR] File not found: {e}")
        print("\nTo fix this:")
        print("1. Provide Google OAuth config via credentials.json/client_secret.json")
        print("   or set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env")
        print("   or set GOOGLE_OAUTH_JSON in .env (JSON with client_id/client_secret/refresh_token)")
        print("2. Set GROQ_API_KEY (or groq_api / GROQ JSON blob) in .env")
        print("   (or set OPENAI_API_KEY instead)")
        print("3. Re-run this script and complete the browser OAuth prompt")
        print("4. token.json will be created automatically for future runs")
    except ValueError as e:
        print(f"[ERROR] Configuration Error: {e}")
    except Exception as e:
        print(f"[ERROR] Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
