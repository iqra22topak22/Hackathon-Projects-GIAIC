import os
import time
import logging
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request

# Load environment variables
load_dotenv()

# Ensure Logs folder exists before setting up logging
logs_path = Path("Logs")
logs_path.mkdir(exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler(logs_path / "gmail_watcher.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BaseWatcher:
    def __init__(self, vault_path: str, check_interval: int = 120):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / 'Needs_Action'
        self.needs_action.mkdir(exist_ok=True)
        self.check_interval = check_interval
        self.processed_ids = set()  # Track processed message IDs

    def check_for_updates(self):
        raise NotImplementedError

    def create_action_file(self, item):
        raise NotImplementedError

    def run(self):
        logger.info("Starting Gmail Watcher")
        logger.info(f"Watching vault: {self.vault_path}")
        logger.info("Press Ctrl+C to stop...")
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    self.create_action_file(item)
            except Exception as e:
                logger.error(f"Error in watcher loop: {e}")
            time.sleep(self.check_interval)

class GmailWatcher(BaseWatcher):
    SCOPES = ['https://www.googleapis.com/auth/gmail.modify']  # modify for mark as read later if needed

    def __init__(self, vault_path: str, credentials_path: str, check_interval: int = 120):
        super().__init__(vault_path, check_interval)
        self.credentials_path = Path(credentials_path)
        self.creds = None
        self.service = None
        self._authenticate()

    def _authenticate(self):
        token_path = self.vault_path / 'token.json'

        if token_path.exists():
            self.creds = Credentials.from_authorized_user_file(token_path, self.SCOPES)

        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                logger.info("Token expired, refreshing...")
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES)
                self.creds = flow.run_local_server(port=0)
            # Save the credentials for the next run
            with open(token_path, 'w') as token:
                token.write(self.creds.to_json())

        self.service = build('gmail', 'v1', credentials=self.creds)
        logger.info("Gmail service built successfully")

    def check_for_updates(self):
        try:
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread is:important',  # ← Yeh key line hai! Unread + Important
                maxResults=10  # Limit to recent ones to avoid overload
            ).execute()

            messages = results.get('messages', [])
            new_messages = [m for m in messages if m['id'] not in self.processed_ids]

            if new_messages:
                logger.info(f"Found {len(new_messages)} new unread important messages")
            return new_messages
        except Exception as e:
            logger.error(f"API error: {e}")
            return []

    def create_action_file(self, message):
        try:
            msg = self.service.users().messages().get(
                userId='me', id=message['id'], format='metadata'
            ).execute()

            headers = {h['name']: h['value'] for h in msg['payload']['headers']}
            from_email = headers.get('From', 'Unknown')
            subject = headers.get('Subject', 'No Subject')
            date_str = headers.get('Date', datetime.now().isoformat())
            snippet = msg.get('snippet', '')

            content = f"""---
type: email
from: {from_email}
subject: {subject}
received: {date_str}
priority: high
status: pending
message_id: {message['id']}
---
## Email Content
{snippet}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
- [ ] Mark as read (optional)

**Note:** Move this file to /Done/ after handling. For reply, create approval in Pending_Approval/.
"""

            filename = f"EMAIL_{message['id']}.md"
            filepath = self.needs_action / filename
            filepath.write_text(content, encoding='utf-8')

            self.processed_ids.add(message['id'])
            logger.info(f"Created action file: {filename}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to process message {message['id']}: {e}")
            return None


if __name__ == "__main__":
    vault = os.getenv('VAULT_PATH', str(Path(__file__).parent.resolve()))
    creds_file = os.getenv('GMAIL_CREDENTIALS', 'credentials.json')
    interval = int(os.getenv('CHECK_INTERVAL', 120))

    watcher = GmailWatcher(vault, creds_file, interval)

    # Dry-run mode (optional flag)
    import sys
    if '--dry-run' in sys.argv:
        logger.info("DRY RUN MODE - No files will be created")
        # In dry-run, just log instead of writing
        def dry_create(*args, **kwargs):
            logger.info("[DRY-RUN] Would create file for message")
        watcher.create_action_file = dry_create

    watcher.run()