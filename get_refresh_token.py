#!/usr/bin/env python3
"""
Script to generate Gmail refresh token for OAuth authentication.
Run this once to get your refresh_token, then add it to credentials.json
"""
import os
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request


# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


def get_refresh_token():
    """Get refresh token for Gmail API."""
    print("=" * 50)
    print("Gmail Refresh Token Generator")
    print("=" * 50)
    print()
    
    # Check for existing credentials file
    creds = None
    
    # Look for client secret file
    client_secret_file = 'client_secret.json'
    
    if not os.path.exists(client_secret_file):
        print(f"Error: {client_secret_file} not found!")
        print()
        print("Please follow these steps:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project")
        print("3. Enable Gmail API")
        print("4. Go to Credentials → Create Credentials → OAuth Client ID")
        print("5. Choose 'Desktop App' as application type")
        print("6. Download the JSON file and rename it to 'client_secret.json'")
        print("7. Place it in the same directory as this script")
        return
    
    # Run the OAuth flow
    flow = InstalledAppFlow.from_client_secrets_file(
        client_secret_file, SCOPES)
    
    creds = flow.run_local_server(port=8888)
    
    # Get refresh token
    if creds.refresh_token:
        print("\n✅ Success! Your refresh token is:")
        print("-" * 50)
        print(creds.refresh_token)
        print("-" * 50)
        print()
        print("Add this to your credentials.json:")
        print("""
{
  "gmail": {
    "client_id": "YOUR_CLIENT_ID_FROM_GOOGLE",
    "client_secret": "YOUR_CLIENT_SECRET_FROM_GOOGLE",
    "refresh_token": "REFRESH_TOKEN_HERE",
    "user": "me"
  },
  "openai": {
    "api_key": "YOUR_OPENAI_API_KEY"
  }
}
""")
        
        # Also show the credentials from the JSON file
        with open(client_secret_file, 'r') as f:
            client_config = json.load(f)
        
        print("\nYour client_id and client_secret from client_secret.json:")
        for client in client_config.get('installed', client_config.get('web', {})).items():
            if isinstance(client, dict):
                print(f"  Client ID: {client.get('client_id')}")
                print(f"  Client Secret: {client.get('client_secret')}")
    else:
        print("\n❌ Error: Could not obtain refresh token")
        print("Try deleting any existing token.json file and running again")


if __name__ == '__main__':
    get_refresh_token()
