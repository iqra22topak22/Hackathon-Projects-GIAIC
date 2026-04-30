#!/usr/bin/env python3
"""
whatsapp_watcher.py
===================
WhatsApp Web Monitor for AI Employee Vault - Silver Tier

Monitors WhatsApp Web for new messages and automatically creates
action items in Needs_Action folder when keywords are detected.

WARNING: Using automated tools with WhatsApp Web may violate
WhatsApp's Terms of Service. Use at your own risk.

Usage:
    python whatsapp_watcher.py [--dry-run] [--single] [--vault-path <path>]

Environment Variables:
    VAULT_PATH: Path to the vault directory
    WHATSAPP_WATCH_ENABLED: Enable/disable watcher (true/false)
    WHATSAPP_SESSION_PATH: Path to store persistent session
    WHATSAPP_CHECK_INTERVAL: Seconds between checks (60-120)
    WHATSAPP_KEYWORDS: Comma-separated keywords to detect
    WHATSAPP_HEADLESS_FIRST_RUN: Headless mode for first run (true/false)
    DRY_RUN: If "true", only log actions without making changes
    LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR)
"""

import os
import sys
import io
import time
import random
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Playwright imports
from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext
from playwright.sync_api import TimeoutError as PlaywrightTimeout

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32' and not isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Load environment variables
load_dotenv()


# =============================================================================
# Configuration
# =============================================================================

class Config:
    """Centralized configuration management."""

    def __init__(self):
        # Vault path from environment or default
        env_path = os.getenv("VAULT_PATH")
        if env_path:
            self.vault_path = Path(env_path).resolve()
        else:
            self.vault_path = Path(__file__).parent.resolve()

        # Folder paths
        self.inbox_path = self.vault_path / "Inbox"
        self.needs_action_path = self.vault_path / "Needs_Action"
        self.pending_approval_path = self.vault_path / "Pending_Approval"
        self.done_path = self.vault_path / "Done"
        self.logs_path = self.vault_path / "Logs"

        # WhatsApp settings
        self.whatsapp_enabled = os.getenv("WHATSAPP_WATCH_ENABLED", "false").lower() == "true"
        self.session_path = os.getenv(
            "WHATSAPP_SESSION_PATH",
            str(self.vault_path / "whatsapp_session")
        )
        self.check_interval = int(os.getenv("WHATSAPP_CHECK_INTERVAL", "60"))
        self.headless_first_run = os.getenv("WHATSAPP_HEADLESS_FIRST_RUN", "false").lower() == "true"

        # Keywords
        keywords_str = os.getenv(
            "WHATSAPP_KEYWORDS",
            "urgent,invoice,payment,help,pricing,asap,refund"
        )
        self.keywords = [k.strip().lower() for k in keywords_str.split(",") if k.strip()]

        # Sensitive keywords (trigger dual filing)
        self.sensitive_keywords = ["invoice", "payment", "refund", "bill", "pricing"]

        # General settings
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.single_run = "--single" in sys.argv or "-1" in sys.argv

        # Command line overrides
        if "--dry-run" in sys.argv or "-n" in sys.argv:
            self.dry_run = True

        # Random sleep range to avoid detection (seconds)
        self.sleep_min = 2
        self.sleep_max = 5


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(config: Config) -> logging.Logger:
    """
    Configure logging with file and console handlers.

    Args:
        config: Configuration object

    Returns:
        Logger instance
    """
    logger = logging.getLogger("WhatsApp_Watcher")
    logger.setLevel(getattr(logging, config.log_level, logging.INFO))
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
        config.logs_path.mkdir(parents=True, exist_ok=True)
        log_file = config.logs_path / f"whatsapp_watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except (OSError, IOError) as e:
        print(f"Warning: Could not create log file: {e}")

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, config.log_level, logging.INFO))
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger


# =============================================================================
# Base Watcher Class
# =============================================================================

class BaseWatcher:
    """
    Base class for all watchers in the AI Employee Vault system.
    Provides common functionality for file creation and logging.
    """

    def __init__(self, config: Config, logger: logging.Logger):
        """
        Initialize base watcher.

        Args:
            config: Configuration object
            logger: Logger instance
        """
        self.config = config
        self.logger = logger

    def ensure_folders_exist(self) -> bool:
        """Ensure all required folders exist."""
        folders = [
            self.config.needs_action_path,
            self.config.pending_approval_path,
            self.config.logs_path
        ]

        for folder in folders:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                self.logger.debug(f"Ensured folder exists: {folder}")
            except OSError as e:
                self.logger.error(f"Failed to create folder {folder}: {e}")
                return False

        return True

    def generate_timestamp(self) -> str:
        """Generate unique timestamp for filenames."""
        return datetime.now().strftime('%Y%m%d_%H%M%S')

    def create_whatsapp_file(
        self,
        sender: str,
        message: str,
        timestamp: datetime,
        keywords_found: List[str],
        is_sensitive: bool = False
    ) -> Optional[Path]:
        """
        Create a WhatsApp message file in Needs_Action.

        Args:
            sender: Sender name or number
            message: Full message text
            timestamp: Message timestamp
            keywords_found: List of matched keywords
            is_sensitive: Whether sensitive keywords were found

        Returns:
            Path to created file, or None if failed
        """
        # Generate filename
        file_timestamp = timestamp.strftime('%Y%m%d_%H%M%S')
        filename = f"whatsapp_{file_timestamp}.md"

        # Determine destination
        if is_sensitive:
            # Also create in Pending_Approval
            self._create_sensitive_file(sender, message, timestamp, keywords_found)

        destination = self.config.needs_action_path / filename

        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create file: {filename}")
            return destination

        try:
            # Generate frontmatter
            priority = "high" if keywords_found else "medium"
            frontmatter = f"""---
type: whatsapp
from: {sender}
time: {timestamp.isoformat()}
keywords: [{', '.join(keywords_found)}]
priority: {priority}
status: pending
---
"""

            # Generate content
            content = f"""{frontmatter}
## Message Content
{message}

## Suggested Actions
- [ ] Reply
- [ ] Forward
- [ ] Archive
- [ ] Flag for human

## Metadata
- **Detected Keywords**: {', '.join(keywords_found) if keywords_found else 'None'}
- **Processed By**: whatsapp_watcher.py
- **File Created**: {datetime.now().isoformat()}
"""

            with open(destination, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"Created WhatsApp file: {filename}")
            return destination

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create WhatsApp file: {e}")
            return None

    def _create_sensitive_file(
        self,
        sender: str,
        message: str,
        timestamp: datetime,
        keywords_found: List[str]
    ) -> Optional[Path]:
        """
        Create a sensitive message file in Pending_Approval.

        Args:
            sender: Sender name or number
            message: Full message text
            timestamp: Message timestamp
            keywords_found: List of matched keywords

        Returns:
            Path to created file, or None if failed
        """
        file_timestamp = timestamp.strftime('%Y%m%d_%H%M%S')
        filename = f"whatsapp_{file_timestamp}_sensitive.md"
        destination = self.config.pending_approval_path / filename

        if self.config.dry_run:
            self.logger.info(f"[DRY RUN] Would create sensitive file: {filename}")
            return destination

        try:
            # Find which keywords are sensitive
            sensitive_found = [k for k in keywords_found if k in self.config.sensitive_keywords]

            frontmatter = f"""---
type: whatsapp_sensitive
from: {sender}
time: {timestamp.isoformat()}
sensitive_keywords: [{', '.join(sensitive_found)}]
priority: high
status: requires_approval
---
"""

            content = f"""{frontmatter}
## ⚠️ Sensitive Message Detected

**Keywords Found:** {', '.join(sensitive_found)}

## Message Content
{message}

## Required Actions
- [ ] Review for financial implications
- [ ] Forward to finance team
- [ ] Get approval before responding
- [ ] Document decision

## Warning
This message contains sensitive keywords related to financial transactions.
Ensure proper approval before taking any action.

## Metadata
- **Detected At**: {datetime.now().isoformat()}
- **Processed By**: whatsapp_watcher.py
"""

            with open(destination, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"Created sensitive file: {filename}")
            return destination

        except (OSError, IOError) as e:
            self.logger.error(f"Failed to create sensitive file: {e}")
            return None

    def random_sleep(self) -> None:
        """Sleep for random duration to avoid detection."""
        duration = random.uniform(self.config.sleep_min, self.config.sleep_max)
        time.sleep(duration)


# =============================================================================
# WhatsApp Watcher
# =============================================================================

class WhatsAppWatcher(BaseWatcher):
    """
    WhatsApp Web monitor using Playwright.

    Monitors for unread messages and creates action items
    when keywords are detected.
    """

    def __init__(self, config: Config, logger: logging.Logger):
        """
        Initialize WhatsApp watcher.

        Args:
            config: Configuration object
            logger: Logger instance
        """
        super().__init__(config, logger)
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.processed_messages: set = set()  # Track processed message IDs

    def start_browser(self) -> bool:
        """
        Start Chromium browser with persistent session.

        Returns:
            bool: True if successful
        """
        try:
            self.logger.info("Starting Playwright browser...")

            # Start Playwright
            self.playwright = sync_playwright().start()

            # Determine headless mode
            # First run should be non-headless for QR code scanning
            headless = self.config.headless_first_run

            self.logger.info(f"Browser headless: {headless}")

            # Launch browser with persistent user data
            self.browser = self.playwright.chromium.launch_persistent_context(
                user_data_dir=self.config.session_path,
                headless=headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process'
                ],
                ignore_default_args=['--enable-automation']
            )

            self.logger.info("Browser started successfully")
            return True

        except Exception as e:
            self.logger.error(f"Failed to start browser: {e}")
            return False

    def navigate_to_whatsapp(self) -> bool:
        """
        Navigate to WhatsApp Web.

        Returns:
            bool: True if successful
        """
        try:
            self.logger.info("Navigating to WhatsApp Web...")

            # Create new page
            self.page = self.browser.new_page()

            # Navigate to WhatsApp Web
            self.page.goto("https://web.whatsapp.com", wait_until="networkidle", timeout=60000)

            # Wait for page to load
            self.page.wait_for_selector('div[data-testid="default-user"]', timeout=30000)

            self.logger.info("WhatsApp Web loaded")
            return True

        except PlaywrightTimeout:
            self.logger.error("Timeout loading WhatsApp Web")
            return False
        except Exception as e:
            self.logger.error(f"Failed to navigate to WhatsApp: {e}")
            return False

    def wait_for_qr_scan(self, timeout_seconds: int = 120) -> bool:
        """
        Wait for user to scan QR code (first-time authentication).

        Args:
            timeout_seconds: Maximum time to wait for QR scan

        Returns:
            bool: True if authenticated successfully
        """
        self.logger.info("Waiting for QR code scan...")
        self.logger.info("Please open WhatsApp on your phone and scan the QR code")

        try:
            # Check if already logged in (session restored)
            if self._is_logged_in():
                self.logger.info("Already logged in (session restored)")
                return True

            # Wait for QR code to appear
            self.logger.info("Waiting for QR code to appear...")

            # Wait for main chat list (indicates successful login)
            self.page.wait_for_selector(
                'div[role="navigation"][aria-label="Chat list"]',
                timeout=timeout_seconds * 1000
            )

            self.logger.info("✓ QR code scanned successfully!")
            self.logger.info("✓ WhatsApp Web authenticated")

            # Save session confirmation
            self._save_session_state()

            return True

        except PlaywrightTimeout:
            self.logger.error("QR code scan timeout")
            return False
        except Exception as e:
            self.logger.error(f"QR scan failed: {e}")
            return False

    def _is_logged_in(self) -> bool:
        """
        Check if already logged in to WhatsApp Web.

        Returns:
            bool: True if logged in
        """
        try:
            # Check for main chat list element
            self.page.wait_for_selector(
                'div[role="navigation"][aria-label="Chat list"]',
                timeout=5000
            )
            return True
        except:
            return False

    def _save_session_state(self) -> None:
        """Save session state to file for tracking."""
        session_info = {
            "last_authenticated": datetime.now().isoformat(),
            "session_path": str(self.config.session_path)
        }

        session_file = Path(self.config.session_path) / "session_info.json"
        try:
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_info, f, indent=2)
            self.logger.debug(f"Session info saved: {session_file}")
        except Exception as e:
            self.logger.warning(f"Could not save session info: {e}")

    def get_unread_chats(self) -> List[Dict[str, Any]]:
        """
        Get list of unread chats.

        Returns:
            List of chat information dictionaries
        """
        unread_chats = []

        try:
            # Wait for chat list to be visible
            self.page.wait_for_selector(
                'div[role="navigation"]',
                timeout=10000
            )

            # Find unread chat elements using aria-label
            # WhatsApp marks unread chats with specific aria-labels
            unread_selectors = [
                'div[role="listitem"][aria-label*="unread"]',
                'div[role="listitem"] span[aria-label*="unread"]',
                'div[role="listitem"] div[data-testid="unread"]'
            ]

            for selector in unread_selectors:
                try:
                    elements = self.page.query_selector_all(selector)
                    for element in elements:
                        try:
                            # Extract chat information
                            chat_info = self._extract_chat_info(element)
                            if chat_info and chat_info.get('sender'):
                                unread_chats.append(chat_info)
                        except Exception as e:
                            self.logger.debug(f"Could not extract chat info: {e}")
                except Exception:
                    continue

            if unread_chats:
                self.logger.info(f"Found {len(unread_chats)} unread chat(s)")

        except Exception as e:
            self.logger.error(f"Failed to get unread chats: {e}")

        return unread_chats

    def _extract_chat_info(self, element) -> Optional[Dict[str, Any]]:
        """
        Extract chat information from DOM element.

        Args:
            element: Playwright element handle

        Returns:
            Dictionary with chat information
        """
        try:
            # Get sender name
            sender_elem = element.query_selector('span[title]')
            sender = sender_elem.get_attribute('title') if sender_elem else "Unknown"

            # Get last message preview
            message_elem = element.query_selector('span[data-testid="last-message-content"]')
            message = message_elem.inner_text() if message_elem else ""

            # Get timestamp if available
            time_elem = element.query_selector('span[data-testid="message-timestamp"]')
            time_str = time_elem.inner_text() if time_elem else ""

            return {
                'sender': sender,
                'message': message,
                'time_str': time_str,
                'element': element
            }

        except Exception as e:
            self.logger.debug(f"Error extracting chat info: {e}")
            return None

    def open_chat(self, chat_info: Dict[str, Any]) -> bool:
        """
        Open a specific chat.

        Args:
            chat_info: Chat information dictionary

        Returns:
            bool: True if successful
        """
        try:
            # Click on the chat element
            element = chat_info.get('element')
            if element:
                element.click()
                self.random_sleep()
                return True

            # Fallback: search by sender name
            sender = chat_info.get('sender', '')
            if sender and sender != "Unknown":
                search_box = self.page.query_selector('div[contenteditable="true"][data-tab="3"]')
                if search_box:
                    search_box.fill(sender)
                    self.random_sleep()
                    # Click first result
                    first_result = self.page.query_selector('div[role="listitem"]')
                    if first_result:
                        first_result.click()
                        self.random_sleep()
                        return True

            return False

        except Exception as e:
            self.logger.error(f"Failed to open chat: {e}")
            return False

    def get_full_message(self) -> str:
        """
        Get the full message from currently open chat.

        Returns:
            Full message text
        """
        try:
            # Get all message bubbles
            message_elements = self.page.query_selector_all(
                'div[data-testid="message-container"] span[data-testid="message-text"]'
            )

            messages = []
            for elem in message_elements[-10:]:  # Last 10 messages
                try:
                    text = elem.inner_text()
                    if text:
                        messages.append(text)
                except:
                    continue

            return '\n'.join(messages) if messages else ""

        except Exception as e:
            self.logger.error(f"Failed to get full message: {e}")
            return ""

    def check_keywords(self, text: str) -> List[str]:
        """
        Check text for configured keywords.

        Args:
            text: Text to analyze

        Returns:
            List of matched keywords
        """
        text_lower = text.lower()
        matched = []

        for keyword in self.config.keywords:
            if keyword in text_lower:
                matched.append(keyword)

        if matched:
            self.logger.debug(f"Keywords matched: {matched}")

        return matched

    def mark_as_read(self) -> bool:
        """
        Mark current chat as read.

        Returns:
            bool: True if successful
        """
        try:
            # WhatsApp usually marks as read automatically when opened
            # But we can explicitly mark it by clicking elsewhere
            self.random_sleep()

            # Go back to chat list
            back_button = self.page.query_selector('button[title="Back"]')
            if back_button:
                back_button.click()
                self.random_sleep()

            return True

        except Exception as e:
            self.logger.error(f"Failed to mark as read: {e}")
            return False

    def go_back_to_chat_list(self) -> bool:
        """
        Navigate back to chat list from open chat.

        Returns:
            bool: True if successful
        """
        try:
            back_button = self.page.query_selector('button[title="Back"]')
            if back_button:
                back_button.click()
                self.random_sleep()
                return True

            # Alternative: reload the page
            self.page.reload(wait_until="networkidle")
            self.random_sleep()
            return True

        except Exception as e:
            self.logger.error(f"Failed to go back: {e}")
            return False

    def process_unread_messages(self) -> int:
        """
        Process all unread messages.

        Returns:
            Number of messages processed
        """
        processed_count = 0

        try:
            # Get unread chats
            unread_chats = self.get_unread_chats()

            for chat_info in unread_chats:
                sender = chat_info.get('sender', 'Unknown')
                preview = chat_info.get('message', '')

                self.logger.info(f"Processing chat from: {sender}")

                # Open the chat
                if not self.open_chat(chat_info):
                    self.logger.warning(f"Could not open chat from {sender}")
                    continue

                # Get full message content
                full_message = self.get_full_message()
                if not full_message:
                    full_message = preview

                # Check for keywords
                keywords_found = self.check_keywords(full_message)

                if keywords_found:
                    self.logger.info(f"✓ Keywords detected: {keywords_found}")

                    # Check if sensitive
                    is_sensitive = any(
                        k in self.config.sensitive_keywords
                        for k in keywords_found
                    )

                    # Create file
                    self.create_whatsapp_file(
                        sender=sender,
                        message=full_message,
                        timestamp=datetime.now(),
                        keywords_found=keywords_found,
                        is_sensitive=is_sensitive
                    )

                    processed_count += 1
                else:
                    self.logger.debug(f"No keywords found in message from {sender}")

                # Mark as read and go back
                self.mark_as_read()
                self.go_back_to_chat_list()

        except Exception as e:
            self.logger.error(f"Error processing unread messages: {e}")

        return processed_count

    def run(self) -> None:
        """
        Main watcher loop.
        """
        self.logger.info("=" * 60)
        self.logger.info("WhatsApp Message Watcher")
        self.logger.info("=" * 60)
        self.logger.info(f"Vault Path: {self.config.vault_path}")
        self.logger.info(f"Session Path: {self.config.session_path}")
        self.logger.info(f"Keywords: {', '.join(self.config.keywords)}")
        self.logger.info(f"Check Interval: {self.config.check_interval}s")
        self.logger.info(f"Dry Run: {self.config.dry_run}")
        self.logger.info("=" * 60)

        # Ensure folders exist
        if not self.ensure_folders_exist():
            self.logger.error("Failed to set up required folders")
            return

        # Start browser
        if not self.start_browser():
            self.logger.error("Failed to start browser")
            return

        try:
            # Navigate to WhatsApp
            if not self.navigate_to_whatsapp():
                self.logger.error("Failed to navigate to WhatsApp")
                return

            # Wait for QR scan / authentication
            if not self.wait_for_qr_scan():
                self.logger.error("QR code scan failed or timed out")
                return

            self.logger.info("✓ WhatsApp Web ready for monitoring")
            self.logger.info("Press Ctrl+C to stop...")

            # Main monitoring loop
            iteration = 0
            while True:
                iteration += 1
                self.logger.info(f"\n--- Check #{iteration} ---")

                try:
                    # Process unread messages
                    count = self.process_unread_messages()

                    if count > 0:
                        self.logger.info(f"✓ Processed {count} message(s) with keywords")
                    else:
                        self.logger.info("No new messages with keywords")

                except Exception as e:
                    self.logger.error(f"Error during check: {e}")

                # Single run mode
                if self.config.single_run:
                    self.logger.info("Single run mode: exiting")
                    break

                # Wait for next check
                self.logger.info(f"Waiting {self.config.check_interval} seconds...")
                time.sleep(self.config.check_interval)

        except KeyboardInterrupt:
            self.logger.info("\nShutdown signal received")
        except Exception as e:
            self.logger.exception(f"Watcher error: {e}")
        finally:
            self.cleanup()

    def cleanup(self) -> None:
        """Clean up resources."""
        self.logger.info("Cleaning up...")

        try:
            if self.page:
                self.page.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            self.logger.warning(f"Error during cleanup: {e}")

        self.logger.info("WhatsApp watcher stopped")


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Entry point."""
    # Initialize configuration
    config = Config()

    # Set up logging
    logger = setup_logging(config)

    # Check if WhatsApp watcher is enabled
    if not config.whatsapp_enabled:
        logger.warning("WhatsApp watcher is disabled in .env")
        logger.warning("Set WHATSAPP_WATCH_ENABLED=true to enable")
        return

    # Create and run watcher
    watcher = WhatsAppWatcher(config, logger)
    watcher.run()


if __name__ == "__main__":
    main()
