#!/usr/bin/env python3
"""
Quick Gmail Authentication Script
Run this once to authenticate with Gmail API
"""

import os
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Gmail scopes
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.modify'
]

# Paths
vault_path = Path(__file__).parent
credentials_file = vault_path / "credentials.json"
token_file = vault_path / "token.json"

print("=" * 60)
print("Gmail Authentication Setup")
print("=" * 60)
print(f"\nCredentials file: {credentials_file.exists()}")
print(f"Token file: {token_file.exists()}")
print()

# Check if credentials exist
if not credentials_file.exists():
    print("❌ credentials.json not found!")
    print("Please download from Google Cloud Console")
    exit(1)

print("✓ credentials.json found")
print()

# Try to authenticate
try:
    creds = None
    
    # Load existing token if available
    if token_file.exists():
        print("Loading existing token...")
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
        
        if creds and creds.valid:
            print("✓ Existing token is valid!")
            exit(0)
        elif creds and creds.expired and creds.refresh_token:
            print("Token expired, refreshing...")
            creds.refresh(Request())
            print("✓ Token refreshed successfully!")
        else:
            print("Need to re-authenticate...")
    
    # Start OAuth flow
    print("\n📧 Starting Gmail authentication...")
    print("1. Browser will open")
    print("2. Sign in with your Google account")
    print("3. Allow permissions")
    print("4. You'll be redirected to localhost")
    print()
    input("Press ENTER when ready to open browser...")
    
    flow = InstalledAppFlow.from_client_secrets_file(
        str(credentials_file), SCOPES
    )
    creds = flow.run_local_server(port=0, open_browser=True)
    
    # Save token
    with open(token_file, 'w', encoding='utf-8') as f:
        f.write(creds.to_json())
    
    print("\n" + "=" * 60)
    print("✓ Authentication successful!")
    print(f"✓ Token saved to: {token_file}")
    print("=" * 60)
    print("\nNow you can run:")
    print("  python .claude\\skills\\gmail-watcher\\gmail_watcher.py --single")
    
except Exception as e:
    print(f"\n❌ Authentication failed: {e}")
    print("\nTroubleshooting:")
    print("1. Check if credentials.json is valid")
    print("2. Make sure Gmail API is enabled in Google Cloud Console")
    print("3. Try running again")
