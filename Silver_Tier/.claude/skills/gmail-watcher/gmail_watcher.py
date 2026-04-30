#!/usr/bin/env python3
"""
gmail_watcher.py
================
Gmail Watcher & Email Processor - Silver Tier

Watches Gmail for unread + important emails and creates structured
markdown files in Needs_Action/ folder. Supports human-in-the-loop
workflows for email replies/forwards.

Usage:
    python -m .claude.skills.gmail_watcher.gmail_watcher [--dry-run] [--single] [--interval <seconds>]

Environment Variables:
    GMAIL_WATCH_ENABLED: Enable/disable watcher (true/false)
    GMAIL_POLL_INTERVAL: Seconds between checks (default: 60)
    GMAIL_MAX_RESULTS: Max emails per poll (default: 10)
    GMAIL_QUERY: Gmail query string (default: is:unread is:important)
    VAULT_PATH: Path to vault directory
    DRY_RUN: Log actions without making changes
    LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR)

Inherits from: BaseWatcher (Bronze Tier pattern)
"""

import os
import sys
import io
import base64
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import json

from dotenv import load_dotenv

# Gmail API dependencies (optional, graceful degradation)
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GMAIL_API_AVAILABLE = True
except ImportError:
    GMAIL_API_AVAILABLE = False
    print("Warning: Gmail API libraries not installed. Run: pip install google-auth google-auth-oauthlib google-api-python-client")

# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Load environment variables
load_dotenv()


# =============================================================================
# BaseWatcher Class (Bronze Tier Pattern)
# =============================================================================

class BaseWatcher:
    """
    Base class for all watchers in AI Employee Vault.
    
    Provides common functionality for file system monitoring,
    logging, and configuration management.
    """

    def __init__(self, vault_path: str = None, dry_run: bool = False):
        """
        Initialize base watcher.

        Args:
            vault_path: Path to vault directory
            dry_run: If True, log only without making changes
        """
        # Vault path from environment or parameter
        env_path = os.getenv("VAULT_PATH")
        if env_path:
            self.vault_path = Path(env_path).resolve()
        elif vault_path:
            self.vault_path = Path(vault_path).resolve()
        else:
            self.vault_path = Path(__file__).parent.parent.parent.parent.resolve()

        # Folder paths
        self.needs_action_path = self.vault_path / "Needs_Action"
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.plans_path = self.vault_path / "Plans"
        self.done_path = self.vault_path / "Done"
        self.logs_path = self.vault_path / "Logs"

        # Settings
        self.dry_run = dry_run or os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()

        # Setup logging
        self.logger = self._setup_logging()

    def _setup_logging(self) -> logging.Logger:
        """Configure logging with file and console handlers."""
        logger = logging.getLogger(self.__class__.__name__)
        logger.setLevel(getattr(logging, self.log_level, logging.INFO))
        logger.handlers.clear()

        # Formatters
        file_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_formatter = logging.Formatter(
            '%(levelname)-8s | %(message)s'
        )

        # File handler
        try:
            self.logs_path.mkdir(parents=True, exist_ok=True)
            log_file = self.logs_path / f"{self.__class__.__name__.lower()}_{datetime.now().strftime('%Y-%m-%d')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except (OSError, IOError) as e:
            print(f"Warning: Could not create log file: {e}")

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, self.log_level, logging.INFO))
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)

        return logger

    def ensure_folders(self) -> None:
        """Ensure all required folders exist."""
        folders = [
            self.needs_action_path,
            self.pending_approval_path,
            self.plans_path,
            self.done_path,
            self.logs_path
        ]

        for folder in folders:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                self.logger.debug(f"Ensured folder exists: {folder}")
            except OSError as e:
                self.logger.error(f"Failed to create folder {folder}: {e}")

    def log_action(self, action: str, details: str = "") -> None:
        """
        Log an action with optional details.

        Args:
            action: Action name
            details: Additional details
        """
        message = f"{action}"
        if details:
            message += f" - {details}"

        if self.dry_run:
            message = f"[DRY RUN] {message}"

        self.logger.info(message)


# =============================================================================
# GmailWatcher Class
# =============================================================================

class GmailWatcher(BaseWatcher):
    """
    Watch Gmail for new unread + important emails.
    
    Inherits from BaseWatcher (Bronze Tier pattern) and adds
    Gmail API integration for email monitoring.
    """

    # Gmail API scopes
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.modify'
    ]

    def __init__(self, vault_path: str = None, dry_run: bool = False):
        """
        Initialize Gmail Watcher.

        Args:
            vault_path: Path to vault directory
            dry_run: If True, log only without making changes
        """
        super().__init__(vault_path, dry_run)

        # Gmail-specific configuration
        self.poll_interval = int(os.getenv("GMAIL_POLL_INTERVAL", "60"))
        self.max_results = int(os.getenv("GMAIL_MAX_RESULTS", "10"))
        self.query = os.getenv("GMAIL_QUERY", "is:unread is:important")
        self.enabled = os.getenv("GMAIL_WATCH_ENABLED", "true").lower() == "true"

        # API credentials
        self.credentials_file = self.vault_path / "credentials.json"
        self.token_file = self.vault_path / "token.json"
        self.service = None

        # Track processed message IDs to avoid duplicates
        self.processed_messages = set()

    def authenticate(self) -> bool:
        """
        Authenticate with Gmail API.

        Returns:
            bool: True if authentication successful
        """
        if not GMAIL_API_AVAILABLE:
            self.logger.error("Gmail API libraries not available")
            return False

        if self.dry_run:
            self.log_action("authenticate", "Would authenticate with Gmail API")
            return True

        try:
            creds = None

            # Load existing token
            if self.token_file.exists():
                creds = Credentials.from_authorized_user_file(
                    str(self.token_file), self.SCOPES
                )

            # Refresh or re-authenticate
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    self.logger.info("Refreshing expired token...")
                    creds.refresh(Request())
                else:
                    if not self.credentials_file.exists():
                        self.logger.error(
                            f"credentials.json not found at {self.credentials_file}\n"
                            "Please download from Google Cloud Console and place in vault root."
                        )
                        return False

                    self.logger.info("Starting OAuth flow...")
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), self.SCOPES
                    )
                    creds = flow.run_local_server(port=0, open_browser=False)

                # Save token
                with open(self.token_file, 'w', encoding='utf-8') as f:
                    f.write(creds.to_json())
                    self.logger.info(f"Token saved to {self.token_file}")

            # Build service
            self.service = build('gmail', 'v1', credentials=creds)
            self.logger.info("Gmail API authentication successful")
            return True

        except Exception as e:
            self.logger.error(f"Authentication failed: {e}")
            return False

    def check_emails(self) -> List[Dict[str, Any]]:
        """
        Fetch unread + important emails from Gmail.

        Returns:
            List of email data dictionaries
        """
        if not GMAIL_API_AVAILABLE:
            self.logger.warning("Gmail API not available, returning empty list")
            return []

        if self.dry_run:
            self.log_action("check_emails", f"Would query: {self.query}")
            return self._generate_mock_emails()

        try:
            if not self.service:
                self.logger.error("Not authenticated. Call authenticate() first.")
                return []

            # Query Gmail
            results = self.service.users().messages().list(
                userId='me',
                q=self.query,
                maxResults=self.max_results
            ).execute()

            messages = results.get('messages', [])

            if not messages:
                self.logger.info("No new emails found")
                return []

            self.logger.info(f"Found {len(messages)} email(s)")

            # Fetch full message data
            emails = []
            for msg in messages:
                if msg['id'] in self.processed_messages:
                    continue

                email_data = self._fetch_message(msg['id'])
                if email_data:
                    emails.append(email_data)
                    self.processed_messages.add(msg['id'])

            return emails

        except HttpError as error:
            self.logger.error(f"Gmail API error: {error}")
            return []
        except Exception as e:
            self.logger.error(f"Error checking emails: {e}")
            return []

    def _fetch_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch full message data from Gmail API.

        Args:
            message_id: Gmail message ID

        Returns:
            Dictionary with email data or None if failed
        """
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            # Extract headers
            headers = {h['name']: h['value'] for h in message['payload']['headers']}

            # Extract body
            body = self._extract_body(message['payload'])

            # Extract attachments
            attachments = self._extract_attachments(message['payload'])

            return {
                'id': message['id'],
                'thread_id': message['threadId'],
                'from': headers.get('From', ''),
                'to': headers.get('To', ''),
                'subject': headers.get('Subject', ''),
                'date': headers.get('Date', ''),
                'snippet': message.get('snippet', ''),
                'body': body,
                'labels': message.get('labelIds', []),
                'attachments': attachments,
                'raw': message  # Keep full message for reference
            }

        except Exception as e:
            self.logger.error(f"Failed to fetch message {message_id}: {e}")
            return None

    def _extract_body(self, payload: Dict) -> str:
        """
        Extract email body from payload.

        Args:
            payload: Message payload dictionary

        Returns:
            Email body text
        """
        body = ""

        # Try multipart
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        data = part['body']['data']
                        body = base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')
                        break
        # Try single part
        elif payload['mimeType'] == 'text/plain' and 'body' in payload:
            data = payload['body'].get('data', '')
            if data:
                body = base64.urlsafe_b64decode(data).decode('utf-8', errors='replace')

        # Fallback to snippet
        if not body:
            body = "No plain text body available. Check HTML version or attachments."

        return body

    def _extract_attachments(self, payload: Dict) -> List[Dict[str, Any]]:
        """
        Extract attachment metadata from payload.

        Args:
            payload: Message payload dictionary

        Returns:
            List of attachment metadata
        """
        attachments = []

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] != 'text/plain' and part['mimeType'] != 'text/html':
                    if 'attachmentId' in part.get('body', {}):
                        attachments.append({
                            'filename': part.get('filename', 'unnamed'),
                            'mimeType': part['mimeType'],
                            'size': part['body'].get('size', 0),
                            'attachment_id': part['body']['attachmentId']
                        })

        return attachments

    def _generate_mock_emails(self) -> List[Dict[str, Any]]:
        """
        Generate mock email data for dry-run testing.

        Returns:
            List of mock email dictionaries
        """
        mock_emails = [
            {
                'id': 'mock_001',
                'thread_id': 'thread_001',
                'from': 'John Doe <john.doe@example.com>',
                'to': 'you@example.com',
                'subject': 'Meeting Tomorrow at 10 AM',
                'date': 'Mon, 23 Mar 2026 09:30:00 -0700',
                'snippet': 'Hi, Just a reminder about our meeting tomorrow at 10 AM...',
                'body': 'Hi,\n\nJust a reminder about our meeting tomorrow at 10 AM to discuss the Silver tier project.\n\nPlease bring your updates.\n\nBest regards,\nJohn',
                'labels': ['UNREAD', 'IMPORTANT', 'INBOX'],
                'attachments': []
            },
            {
                'id': 'mock_002',
                'thread_id': 'thread_002',
                'from': 'Sarah Manager <sarah@example.com>',
                'to': 'you@example.com',
                'subject': 'Urgent: Budget Review Needed',
                'date': 'Mon, 23 Mar 2026 11:15:00 -0700',
                'snippet': 'Can you please review the Q2 budget and provide feedback...',
                'body': 'Hi,\n\nCan you please review the Q2 budget and provide feedback by EOD?\n\nThanks,\nSarah',
                'labels': ['UNREAD', 'IMPORTANT', 'INBOX'],
                'attachments': [{'filename': 'Q2_Budget.xlsx', 'mimeType': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'size': 45678, 'attachment_id': 'att_001'}]
            }
        ]

        self.logger.info(f"Generated {len(mock_emails)} mock email(s)")
        return mock_emails

    def create_email_file(self, email_data: Dict[str, Any]) -> Optional[Path]:
        """
        Create markdown file in Needs_Action/ folder.

        Args:
            email_data: Dictionary with email data

        Returns:
            Path to created file or None if failed
        """
        self.ensure_folders()

        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        short_id = email_data['id'][:8] if len(email_data['id']) > 8 else email_data['id']
        filename = f"email_{timestamp}_{short_id}.md"
        filepath = self.needs_action_path / filename

        # Parse from field
        from_name, from_email = self._parse_email_address(email_data['from'])

        # Generate content
        content = self._generate_email_markdown(email_data, from_name, from_email)

        if self.dry_run:
            self.log_action("create_email_file", f"Would create {filename}")
            return filepath

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"Created email file: {filename}")
            return filepath

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create email file: {e}")
            return None

    def _parse_email_address(self, address: str) -> Tuple[str, str]:
        """
        Parse email address string into name and email.

        Args:
            address: Email address string (e.g., "John Doe <john@example.com>")

        Returns:
            Tuple of (name, email)
        """
        if '<' in address and '>' in address:
            name = address.split('<')[0].strip()
            email = address.split('<')[1].split('>')[0].strip()
        else:
            name = address.split('@')[0] if '@' in address else address
            email = address

        return name, email

    def _generate_email_markdown(
        self,
        email_data: Dict[str, Any],
        from_name: str,
        from_email: str
    ) -> str:
        """
        Generate markdown content for email file.

        Args:
            email_data: Email data dictionary
            from_name: Sender name
            from_email: Sender email

        Returns:
            Formatted markdown string
        """
        timestamp = datetime.now().isoformat()
        received_date = email_data['date']

        # Format labels
        labels = email_data.get('labels', [])
        labels_str = ', '.join(labels)

        # Format attachments
        attachments = email_data.get('attachments', [])
        if attachments:
            attachments_md = "\n".join([
                f"- [{att['filename']}]({att.get('download_url', '')}) - {att.get('size', 0)} bytes"
                for att in attachments
            ])
        else:
            attachments_md = "- (none)"

        # Truncate body for snippet
        snippet = email_data.get('snippet', '')[:500]
        if len(email_data.get('snippet', '')) > 500:
            snippet += "..."

        content = f"""---
type: gmail_email
status: new
received: {timestamp}
message_id: <{email_data['id']}@gmail.com>
thread_id: {email_data['thread_id']}
labels: [{', '.join([f'"{l}"' for l in labels])}]
priority: high
from_name: {from_name}
from_email: {from_email}
---

# Email: {email_data['subject']}

## Metadata
| Field | Value |
|-------|-------|
| **From** | {from_name} <{from_email}> |
| **To** | {email_data['to']} |
| **Date** | {received_date} |
| **Message ID** | {email_data['id']} |
| **Thread ID** | {email_data['thread_id']} |
| **Labels** | {labels_str} |

## Content

### Snippet
{snippet}

### Full Body
```
{email_data['body']}
```

## Attachments
{attachments_md}

## Suggested Actions
<!-- Check applicable actions -->
- [ ] Reply required
- [ ] Forward to team
- [ ] Create task from email
- [ ] Archive after reading
- [ ] Schedule follow-up
- [ ] No action needed

## Claude Analysis
<!-- Auto-generated by process_tasks.py -->
<!-- Add reasoning about email intent and required actions -->

---
*Created by Gmail Watcher | {timestamp}*
"""
        return content

    def create_draft_file(
        self,
        original_email: Path,
        draft_type: str,
        content: str,
        recipient: str = "",
        subject: str = ""
    ) -> Optional[Path]:
        """
        Create draft reply/forward in Pending_Approval/.

        Args:
            original_email: Path to original email file
            draft_type: 'reply' or 'forward'
            content: Draft content
            recipient: Recipient email
            subject: Email subject

        Returns:
            Path to draft file or None
        """
        self.ensure_folders()

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"email_{draft_type}_{timestamp}.md"
        filepath = self.pending_approval_path / filename

        if self.dry_run:
            self.log_action("create_draft_file", f"Would create {filename}")
            return filepath

        try:
            draft_content = f"""---
type: email_draft
draft_type: {draft_type}
original_email: {original_email.name}
status: pending_approval
created: {datetime.now().isoformat()}
recipient: {recipient}
subject: {subject}
---

# Draft: {draft_type.title()} to {subject or 'Email'}

## Original Email
- **File**: {original_email.name}
- **Created**: {original_email.stat().st_mtime}

## Proposed {draft_type.title()}

```
To: {recipient}
Subject: {subject}

{content}
```

## Approval
- [ ] **Approve & Send** (Check to send)
- [ ] **Edit & Send** (Modify above, then send manually)
- [ ] **Reject** (Move to Rejected/)

---
*Draft created by Gmail Watcher | Awaiting human approval*
"""
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(draft_content)

            self.logger.info(f"Created draft: {filename}")
            return filepath

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create draft: {e}")
            return None

    def mark_as_processed(self, message_id: str) -> bool:
        """
        Mark email as processed (remove UNREAD label).

        Args:
            message_id: Gmail message ID

        Returns:
            bool: True if successful
        """
        if self.dry_run:
            self.log_action("mark_as_processed", f"Would mark {message_id} as read")
            return True

        try:
            if not self.service:
                self.logger.error("Not authenticated")
                return False

            # Remove UNREAD label
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()

            self.logger.info(f"Marked {message_id} as read")
            return True

        except Exception as e:
            self.logger.error(f"Failed to mark as processed: {e}")
            return False

    def run(self, single: bool = False, interval: int = None) -> None:
        """
        Start watching for emails.

        Args:
            single: If True, run once and exit
            interval: Seconds between polls (overrides env var)
        """
        if not self.enabled:
            self.logger.info("Gmail Watcher is disabled via GMAIL_WATCH_ENABLED=false")
            return

        interval = interval or self.poll_interval

        self.logger.info("=" * 50)
        self.logger.info("Gmail Watcher Starting...")
        self.logger.info("=" * 50)
        self.logger.info(f"Vault: {self.vault_path}")
        self.logger.info(f"Query: {self.query}")
        self.logger.info(f"Max Results: {self.max_results}")
        self.logger.info(f"Poll Interval: {interval}s")
        self.logger.info(f"Dry Run: {self.dry_run}")
        self.logger.info(f"Single Run: {single}")
        self.logger.info("=" * 50)

        # Authenticate
        if not self.authenticate():
            self.logger.error("Authentication failed. Exiting.")
            return

        # Main loop
        iteration = 0
        try:
            while True:
                iteration += 1
                self.logger.info(f"\n📬 Poll {iteration} - Checking for new emails...")

                # Check emails
                emails = self.check_emails()

                if emails:
                    self.logger.info(f"Processing {len(emails)} email(s)...")

                    for email_data in emails:
                        # Create file
                        filepath = self.create_email_file(email_data)

                        if filepath:
                            # Mark as processed
                            self.mark_as_processed(email_data['id'])
                        else:
                            self.logger.error(f"Failed to create file for {email_data['id']}")
                else:
                    self.logger.info("No new emails")

                if single:
                    self.logger.info("\nSingle run complete. Exiting.")
                    break

                # Wait for next poll
                self.logger.info(f"Waiting {interval}s for next poll...")
                time.sleep(interval)

        except KeyboardInterrupt:
            self.logger.info("\n\nInterrupted by user. Stopping watcher.")
        except Exception as e:
            self.logger.error(f"Watcher error: {e}")
            raise
        finally:
            self.logger.info("=" * 50)
            self.logger.info("Gmail Watcher Stopped")
            self.logger.info("=" * 50)


# =============================================================================
# GmailSender Class
# =============================================================================

class GmailSender:
    """
    Send emails via Gmail API (MCP style).
    
    Provides simple interface for sending emails with optional
    attachments and reply threading.
    """

    SCOPES = ['https://www.googleapis.com/auth/gmail.send']

    def __init__(self, vault_path: str = None):
        """
        Initialize Gmail Sender.

        Args:
            vault_path: Path to vault directory
        """
        # Vault path
        env_path = os.getenv("VAULT_PATH")
        self.vault_path = Path(env_path) if env_path else (
            Path(vault_path) if vault_path else Path(__file__).parent.parent.parent.parent.resolve()
        )

        # Credentials
        self.credentials_file = self.vault_path / "credentials.json"
        self.token_file = self.vault_path / "token.json"
        self.service = None

        # Setup logging
        self.logger = logging.getLogger(self.__class__.__name__)
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('%(levelname)-8s | %(message)s'))
            self.logger.addHandler(handler)

    def _authenticate(self) -> bool:
        """Authenticate with Gmail API."""
        if not GMAIL_API_AVAILABLE:
            self.logger.error("Gmail API libraries not available")
            return False

        try:
            creds = None

            if self.token_file.exists():
                creds = Credentials.from_authorized_user_file(
                    str(self.token_file), self.SCOPES
                )

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.credentials_file.exists():
                        self.logger.error(f"credentials.json not found")
                        return False

                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_file), self.SCOPES
                    )
                    creds = flow.run_local_server(port=0, open_browser=False)

                with open(self.token_file, 'w', encoding='utf-8') as f:
                    f.write(creds.to_json())

            self.service = build('gmail', 'v1', credentials=creds)
            return True

        except Exception as e:
            self.logger.error(f"Authentication failed: {e}")
            return False

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        attachments: List[str] = None,
        in_reply_to: str = None
    ) -> Dict[str, Any]:
        """
        Send an email via Gmail API.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (plain text)
            attachments: List of file paths to attach
            in_reply_to: Message-ID to reply to

        Returns:
            Dict with send status and message_id
        """
        if not self.service and not self._authenticate():
            return {'success': False, 'error': 'Authentication failed'}

        try:
            # Create message
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject
            message.attach(MIMEText(body, 'plain'))

            # Add reply headers
            if in_reply_to:
                message['In-Reply-To'] = in_reply_to
                message['References'] = in_reply_to

            # Add attachments
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, 'rb') as f:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(f.read())
                            encoders.encode_base64(part)
                            part.add_header(
                                'Content-Disposition',
                                f'attachment; filename="{os.path.basename(file_path)}"'
                            )
                            message.attach(part)
                    else:
                        self.logger.warning(f"Attachment not found: {file_path}")

            # Encode and send
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

            sent_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()

            self.logger.info(f"Email sent: {sent_message['id']}")

            return {
                'success': True,
                'message_id': sent_message['id'],
                'thread_id': sent_message.get('threadId')
            }

        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            return {'success': False, 'error': str(e)}


# =============================================================================
# Ralph Wiggum Loop
# =============================================================================

def ralph_wiggum_loop(max_iterations: int = 10, vault_path: str = None) -> None:
    """
    Process tasks until complete.

    Like Ralph Wiggum: "I'm not done until I'm done!"

    Args:
        max_iterations: Maximum loop iterations
        vault_path: Path to vault directory
    """
    logger = logging.getLogger("RalphWiggumLoop")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter('%(levelname)-8s | %(message)s'))
        logger.addHandler(handler)

    if vault_path is None:
        env_path = os.getenv("VAULT_PATH")
        vault_path = Path(env_path) if env_path else Path(__file__).parent.parent.parent.parent.resolve()

    needs_action = Path(vault_path) / "Needs_Action"
    plans = Path(vault_path) / "Plans"

    logger.info("=" * 50)
    logger.info("🔄 Ralph Wiggum Loop Starting...")
    logger.info("=" * 50)

    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        logger.info(f"\n🔄 Loop {iteration}/{max_iterations}")

        # Check Needs_Action folder
        pending_files = list(needs_action.glob("email_*.md"))

        if not pending_files:
            logger.info("✅ All emails processed! I'm done!")
            break

        logger.info(f"📧 Found {len(pending_files)} pending email(s)")

        # Check Plans
        plans_created = list(plans.glob("plan_email_*.md"))
        if plans_created:
            logger.info(f"📋 Plans created: {len(plans_created)}")

        # Wait before next iteration
        logger.info("⏳ Waiting 5s before next iteration...")
        time.sleep(5)

    logger.info("\n🎉 Ralph says: Good job!")
    logger.info("=" * 50)


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Gmail Watcher & Email Processor")
    parser.add_argument('--dry-run', '-n', action='store_true', help='Log actions without making changes')
    parser.add_argument('--single', '-1', action='store_true', help='Run once and exit')
    parser.add_argument('--interval', '-i', type=int, help='Poll interval in seconds')
    parser.add_argument('--vault-path', '-v', type=str, help='Path to vault directory')

    args = parser.parse_args()

    # Override dry_run from environment
    dry_run = args.dry_run or os.getenv("DRY_RUN", "false").lower() == "true"

    # Create watcher
    watcher = GmailWatcher(
        vault_path=args.vault_path,
        dry_run=dry_run
    )

    # Run watcher
    watcher.run(single=args.single, interval=args.interval)


if __name__ == "__main__":
    main()
