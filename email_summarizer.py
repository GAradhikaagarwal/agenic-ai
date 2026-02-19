"""
Email Summarizer using LangChain with Groq Support
"""
import os
import json
from typing import List, Dict, Optional
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from env_utils import get_first_env, get_json_env


class EmailSummarizer:
    """Summarizes emails using LangChain and LLM (Groq or OpenAI)."""
    
    def __init__(self, credentials_path: str = "credentials.json"):
        load_dotenv()
        creds = {}
        try:
            with open(credentials_path, 'r', encoding='utf-8') as f:
                creds = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            creds = get_json_env("CREDENTIALS_JSON", "CREDENTIALS", "APP_CREDENTIALS") or {}
        
        # Check for Groq first, then OpenAI
        self.llm = None

        legacy_openai = creds.get('openai', {})
        groq_blob = get_json_env("GROQ", "GROQ_API", "GROQ_CONFIG", "groq")
        groq_key = get_first_env(
            "GROQ_API_KEY",
            "GRO_API_KEY",
            "groq_api",
            "GROQ_KEY",
        ) or (groq_blob or {}).get("api_key", "") or legacy_openai.get("api_key", "")
        openai_key = os.getenv("OPENAI_API_KEY") or legacy_openai.get('api_key', '')
        provider = (
            os.getenv("LLM_PROVIDER")
            or legacy_openai.get('provider', '')
            or ("groq" if groq_key else "")
        ).lower().strip()
        
        if provider == 'groq' and groq_key:
            print(f"[INFO] Using Groq LLM")
            self.llm = ChatGroq(
                model="llama-3.1-70b-versatile",
                api_key=groq_key,
                temperature=0.3
            )
        elif provider in ('openai', '') and openai_key:
            print(f"[INFO] Using OpenAI LLM")
            self.llm = ChatOpenAI(
                model="gpt-4o-mini",
                api_key=openai_key,
                temperature=0.3
            )
        else:
            raise ValueError(
                "No valid LLM credentials found. Set GROQ_API_KEY (or GRO_API_KEY) "
                "or OPENAI_API_KEY in .env."
            )
        
        # Create prompt using ChatPromptTemplate (modern LCEL)
        self.summary_prompt = ChatPromptTemplate.from_template("""
You are an AI assistant that summarizes emails concisely.

Email Content:
---
Subject: {subject}
From: {sender}
Date: {date}

Body:
{body}
---

Provide a brief summary (2-3 sentences) of this email:
""")
        
        # Create the chain using LCEL
        self.chain = self.summary_prompt | self.llm | StrOutputParser()
    
    def summarize_email(self, email: Dict) -> str:
        """Summarize a single email."""
        response = self.chain.invoke({
            'subject': email.get('subject', ''),
            'sender': email.get('from', ''),
            'date': email.get('date', ''),
            'body': email.get('body', '')[:2000]  # Limit body length
        })
        return response.strip()
    
    def summarize_emails(self, emails: List[Dict]) -> List[Dict]:
        """Summarize multiple emails."""
        summaries = []
        
        for email in emails:
            summary = self.summarize_email(email)
            summaries.append({
                'id': email.get('id'),
                'subject': email.get('subject'),
                'from': email.get('from'),
                'summary': summary
            })
        
        return summaries
    
    def summarize_batch(self, emails: List[Dict], batch_size: int = 5) -> str:
        """Summarize a batch of emails and return formatted output."""
        summaries = self.summarize_emails(emails)
        
        output = "📧 **Email Summary Report**\n\n"
        for i, summary in enumerate(summaries, 1):
            output += f"**{i}. {summary['subject']}**\n"
            output += f"   From: {summary['from']}\n"
            output += f"   Summary: {summary['summary']}\n\n"
        
        return output


class ConversationEmailSummarizer(EmailSummarizer):
    """Extended summarizer for email threads/conversations."""
    
    def __init__(self, credentials_path: str = "credentials.json"):
        super().__init__(credentials_path)
        
        # Create thread prompt
        self.thread_prompt = ChatPromptTemplate.from_template("""
You are an AI assistant that analyzes email threads and provides insights.

Email Thread:
{emails}

Provide:
1. Main topic/theme of the conversation
2. Key points discussed
3. Action items (if any)
4. Overall sentiment
""")
        
        # Create thread chain
        self.thread_chain = self.thread_prompt | self.llm | StrOutputParser()
    
    def summarize_thread(self, emails: List[Dict]) -> str:
        """Summarize an email thread/conversation."""
        emails_text = ""
        for i, email in enumerate(emails, 1):
            emails_text += f"""
---
Email {i}:
Subject: {email.get('subject')}
From: {email.get('from')}
Body: {email.get('body', '')[:1000]}
---
"""
        
        response = self.thread_chain.invoke({"emails": emails_text})
        return response.strip()


# Simple test function
if __name__ == "__main__":
    print("Testing EmailSummarizer...")
    
    # Test with sample email
    test_email = {
        'id': 'test123',
        'subject': 'Meeting Request',
        'from': 'john@example.com',
        'date': '2024-01-15',
        'body': 'Hi, I would like to schedule a meeting to discuss the new project timeline. Please let me know your availability this week.'
    }
    
    try:
        summarizer = EmailSummarizer()
        summary = summarizer.summarize_email(test_email)
        print(f"✅ Test successful! Summary: {summary}")
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
