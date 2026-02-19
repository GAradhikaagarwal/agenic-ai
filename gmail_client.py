"""
Gmail Client Setup for LangChain Agent
"""
import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from dotenv import load_dotenv
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from env_utils import get_first_env, get_json_env

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailClient:
    """Gmail API client wrapper for fetching emails."""
    
    def __init__(
        self,
        credentials_path: str = "credentials.json",
        token_path: str = "token.json",
        client_secret_path: str = "client_secret.json",
        scopes: Optional[Sequence[str]] = None,
    ):
        load_dotenv()
        self.credentials_path = Path(credentials_path)
        self.base_dir = self.credentials_path.parent
        self.token_path = Path(token_path)
        if not self.token_path.is_absolute():
            self.token_path = self.base_dir / self.token_path
        self.client_secret_path = Path(client_secret_path)
        if not self.client_secret_path.is_absolute():
            self.client_secret_path = self.base_dir / self.client_secret_path
        self.scopes = list(scopes) if scopes else list(SCOPES)
        self.user_id = "me"
        self.service = self._build_service()
    
    def _load_credentials(self) -> dict:
        """Load credentials from JSON file if present."""
        if not self.credentials_path.exists():
            return get_json_env("CREDENTIALS_JSON", "CREDENTIALS", "APP_CREDENTIALS") or {}
        
        with open(self.credentials_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _is_oauth_client_config_file(self, path: Path) -> bool:
        """Check whether a JSON file looks like Google OAuth client config."""
        if not path.exists():
            return False
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return isinstance(data, dict) and ("web" in data or "installed" in data)
        except (OSError, json.JSONDecodeError):
            return False
    
    def _find_client_secret_file(self) -> Optional[Path]:
        """Find an OAuth client secret file in the project directory."""
        candidates = [
            self.client_secret_path,
            self.base_dir / "client_secret.json",
            self.credentials_path,
        ]
        for candidate in candidates:
            if self._is_oauth_client_config_file(candidate):
                return candidate
        for candidate in sorted(self.base_dir.glob("client_secret*.json")):
            if self._is_oauth_client_config_file(candidate):
                return candidate
        return None

    def _load_cached_token(self) -> Optional[Credentials]:
        """Load cached OAuth token if available."""
        if not self.token_path.exists():
            return None
        try:
            return Credentials.from_authorized_user_file(str(self.token_path), self.scopes)
        except (ValueError, json.JSONDecodeError):
            return None

    def _save_token(self, credentials: Credentials) -> None:
        """Persist OAuth token for future runs."""
        self.token_path.write_text(credentials.to_json(), encoding='utf-8')

    def _credentials_from_refresh_token(self, gmail_creds: dict) -> Optional[Credentials]:
        """Build credentials from refresh token (env or legacy JSON)."""
        refresh_token = gmail_creds.get('refresh_token')
        if not refresh_token or refresh_token == "YOUR_REFRESH_TOKEN":
            return None

        return Credentials(
            token=None,
            refresh_token=refresh_token,
            client_id=gmail_creds.get('client_id'),
            client_secret=gmail_creds.get('client_secret'),
            token_uri='https://oauth2.googleapis.com/token',
            scopes=self.scopes,
        )

    def _gmail_creds_from_env(self) -> dict:
        """Load Gmail OAuth values from environment variables (supports JSON blobs too)."""
        google_blob = get_json_env(
            "GOOGLE",
            "GOOGLE_OAUTH",
            "GOOGLE_OAUTH_JSON",
            "GOOGLE_CREDENTIALS",
            "GOOGLE_CREDENTIALS_JSON",
            "google",
        ) or {}

        return {
            "client_id": get_first_env("GOOGLE_CLIENT_ID", "google_client_id") or str(google_blob.get("client_id", "")).strip(),
            "client_secret": get_first_env("GOOGLE_CLIENT_SECRET", "google_client_secret") or str(google_blob.get("client_secret", "")).strip(),
            "refresh_token": get_first_env("GOOGLE_REFRESH_TOKEN", "google_refresh_token") or str(google_blob.get("refresh_token", "")).strip(),
            "user": (get_first_env("GMAIL_USER", "gmail_user") or str(google_blob.get("user", "")).strip() or "me"),
        }

    def _merge_gmail_creds(self, creds_data: dict) -> dict:
        """Merge env credentials with legacy JSON credentials (env wins)."""
        legacy = creds_data.get("gmail", {}) if isinstance(creds_data, dict) else {}
        env_creds = self._gmail_creds_from_env()
        merged = {**legacy, **{k: v for k, v in env_creds.items() if v}}
        return merged

    def _oauth_flow_from_env(self, gmail_creds: dict) -> Optional[InstalledAppFlow]:
        """Build OAuth flow directly from GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET."""
        client_id = gmail_creds.get("client_id")
        client_secret = gmail_creds.get("client_secret")
        if not client_id or not client_secret:
            return None

        client_config = {
            "installed": {
                "client_id": client_id,
                "project_id": "env-config",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "client_secret": client_secret,
                "redirect_uris": ["http://localhost"],
            }
        }
        return InstalledAppFlow.from_client_config(client_config, self.scopes)

    def _get_oauth_credentials(self, gmail_creds: dict) -> Credentials:
        """Resolve Gmail OAuth credentials from cache, legacy refresh token, or browser flow."""
        creds = self._load_cached_token()

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                self._save_token(creds)
            except RefreshError:
                creds = None
        if creds and creds.valid:
            return creds

        creds = self._credentials_from_refresh_token(gmail_creds)
        if creds:
            try:
                creds.refresh(Request())
                self._save_token(creds)
                return creds
            except RefreshError:
                creds = None

        client_secret_file = self._find_client_secret_file()
        if client_secret_file:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file), self.scopes)
        else:
            flow = self._oauth_flow_from_env(gmail_creds)
            if not flow:
                raise FileNotFoundError(
                    "Google OAuth config not found. Provide credentials.json/client_secret.json "
                    "or set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env."
                )

        # Default Google OAuth redirect uses a localhost callback. Use a stable port/URI so it can be
        # registered in Google Cloud Console (otherwise you'll hit redirect_uri_mismatch).
        port_str = get_first_env("GOOGLE_OAUTH_PORT", "GMAIL_OAUTH_PORT", "oauth_port")
        try:
            port = int(port_str) if port_str else 8080
        except ValueError:
            port = 8080

        creds = flow.run_local_server(
            host="localhost",
            port=port,
            redirect_uri_trailing_slash=True,
        )
        self._save_token(creds)
        return creds

    def _build_service(self):
        """Build Gmail API service."""
        creds_data = self._load_credentials()
        gmail_creds = self._merge_gmail_creds(creds_data)
        self.user_id = gmail_creds.get('user', 'me')
        credentials = self._get_oauth_credentials(gmail_creds)
        return build('gmail', 'v1', credentials=credentials)
    
    def get_messages(self, query: str = "in:inbox", max_results: int = 10) -> List[Dict]:
        """Fetch email messages matching the query."""
        results = self.service.users().messages().list(
            userId=self.user_id,
            q=query,
            maxResults=max_results
        ).execute()
        
        messages = results.get('messages', [])
        return messages
    
    def get_message_details(self, msg_id: str) -> Dict:
        """Get full message details by ID."""
        message = self.service.users().messages().get(
            userId=self.user_id,
            id=msg_id,
            format='full'
        ).execute()
        return message
    
    def get_email_content(self, msg_id: str) -> Dict:
        """Extract email content (subject, sender, body)."""
        msg = self.get_message_details(msg_id)
        
        headers = msg.get('payload', {}).get('headers', [])
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
        date = next((h['value'] for h in headers if h['name'] == 'Date'), '')
        
        # Extract body
        body = self._extract_body(msg)
        
        return {
            'id': msg_id,
            'subject': subject,
            'from': sender,
            'date': date,
            'body': body,
            'snippet': msg.get('snippet', '')
        }
    
    def _extract_body(self, message: Dict) -> str:
        """Extract body from message payload."""
        payload = message.get('payload', {})
        
        # Try to get body from parts
        parts = payload.get('parts', [])
        if parts:
            for part in parts:
                if part.get('mimeType') == 'text/plain':
                    data = part.get('body', {}).get('data', '')
                    if data:
                        import base64
                        return base64.urlsafe_b64decode(data).decode('utf-8')
        
        # Try direct body
        body = payload.get('body', {}).get('data', '')
        if body:
            import base64
            return base64.urlsafe_b64decode(body).decode('utf-8')
        
        return ''
    
    def fetch_recent_emails(self, max_results: int = 10) -> List[Dict]:
        """Fetch recent emails with full content."""
        messages = self.get_messages(max_results=max_results)
        emails = []
        
        for msg in messages:
            email_data = self.get_email_content(msg['id'])
            emails.append(email_data)
        
        return emails

    def send_email(
        self,
        to: str,
        subject: str,
        body_text: str,
        *,
        body_html: Optional[str] = None,
        cc: Optional[str] = None,
        bcc: Optional[str] = None,
        from_email: Optional[str] = None,
    ) -> Dict:
        """
        Send an email via Gmail API.

        Note: this requires OAuth scopes that allow sending, e.g.
        https://www.googleapis.com/auth/gmail.send
        """
        import base64
        from email.message import EmailMessage

        msg = EmailMessage()
        msg["To"] = to
        msg["Subject"] = subject
        if from_email:
            msg["From"] = from_email
        if cc:
            msg["Cc"] = cc
        if bcc:
            msg["Bcc"] = bcc

        if body_html:
            msg.set_content(body_text or "")
            msg.add_alternative(body_html, subtype="html")
        else:
            msg.set_content(body_text or "")

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
        return (
            self.service.users()
            .messages()
            .send(userId=self.user_id, body={"raw": raw})
            .execute()
        )
