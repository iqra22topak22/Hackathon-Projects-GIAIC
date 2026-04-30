#!/usr/bin/env python3
"""
watcher.py
==========
File System Watcher for AI Employee Vault - Bronze Tier

Monitors the Inbox folder for new files and automatically processes them
by copying to Needs_Action with appropriate metadata.

Usage:
    python watcher.py [--vault-path <path>] [--dry-run]

Environment Variables:
    VAULT_PATH: Path to the vault directory (default: script directory)
    DRY_RUN: If "true", only log actions without making changes
    LOG_LEVEL: Logging level (DEBUG, INFO, WARNING, ERROR)
    WATCHER_TIMEOUT: Seconds to wait between checks (default: 1)

Features:
    - Continuous monitoring using watchdog
    - Safe file handling with error recovery
    - YAML frontmatter metadata generation
    - Comprehensive logging
"""

import os
import sys
import io
import time
import shutil
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# watchdog imports
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent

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
        self.logs_path = self.vault_path / "Logs"
        
        # Settings
        self.dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.watcher_timeout = float(os.getenv("WATCHER_TIMEOUT", "1"))
        
        # File extensions to process (empty = all files)
        self.allowed_extensions = os.getenv(
            "ALLOWED_EXTENSIONS", ""
        ).split(",") if os.getenv("ALLOWED_EXTENSIONS") else None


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
    # Create logger
    logger = logging.getLogger("AI_Employee_Watcher")
    logger.setLevel(getattr(logging, config.log_level, logging.INFO))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter(
        '%(levelname)-8s | %(message)s'
    )
    
    # File handler - logs to daily log file
    log_file = config.logs_path / f"watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
    try:
        config.logs_path.mkdir(parents=True, exist_ok=True)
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
# Metadata Generation
# =============================================================================

def generate_frontmatter(file_path: Path) -> str:
    """
    Generate YAML frontmatter for a processed file.
    
    Args:
        file_path: Path to the original file
        
    Returns:
        YAML frontmatter string
    """
    timestamp = datetime.now().isoformat()
    
    frontmatter = f"""---
type: file_drop
status: pending
created: {timestamp}
source_file: {file_path.name}
source_path: {str(file_path)}
processed_by: watcher.py
---
"""
    return frontmatter


def create_metadata_file(
    original_file: Path,
    destination_path: Path,
    config: Config,
    logger: logging.Logger
) -> Optional[Path]:
    """
    Create a metadata markdown file alongside the copied file.
    
    Args:
        original_file: Path to the original file
        destination_path: Path where file was copied
        config: Configuration object
        logger: Logger instance
        
    Returns:
        Path to metadata file if successful, None otherwise
    """
    # Create metadata filename
    metadata_filename = f"{destination_path.stem}_metadata.md"
    metadata_path = destination_path.parent / metadata_filename
    
    if config.dry_run:
        logger.info(f"[DRY RUN] Would create metadata: {metadata_filename}")
        return metadata_path
    
    try:
        frontmatter = generate_frontmatter(original_file)
        
        # Add basic content
        content = f"""{frontmatter}
# File Processing Metadata

## Original File
- **Name**: {original_file.name}
- **Path**: {original_file}
- **Size**: {original_file.stat().st_size} bytes

## Processing Info
- **Copied To**: {destination_path}
- **Processed At**: {datetime.now().isoformat()}
- **Status**: Pending review in Needs_Action

## Next Steps
- [ ] Review file content
- [ ] Create action plan
- [ ] Process and move to Done
"""
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Created metadata file: {metadata_filename}")
        return metadata_path
        
    except (OSError, IOError) as e:
        logger.error(f"Failed to create metadata file: {e}")
        return None


# =============================================================================
# File Processing
# =============================================================================

def is_valid_file(file_path: Path, config: Config) -> bool:
    """
    Check if a file should be processed based on configuration.
    
    Args:
        file_path: Path to check
        config: Configuration object
        
    Returns:
        bool: True if file should be processed
    """
    # Skip hidden files
    if file_path.name.startswith('.'):
        return False
    
    # Skip metadata files we create
    if file_path.name.endswith('_metadata.md'):
        return False
    
    # Check extension filter if configured
    if config.allowed_extensions:
        ext = file_path.suffix.lower()
        if ext not in config.allowed_extensions:
            return False
    
    return True


def process_new_file(file_path: Path, config: Config, logger: logging.Logger) -> bool:
    """
    Process a newly detected file in the Inbox.
    
    Args:
        file_path: Path to the new file
        config: Configuration object
        logger: Logger instance
        
    Returns:
        bool: True if processing successful
    """
    logger.info(f"Detected new file: {file_path.name}")
    
    # Validate file
    if not is_valid_file(file_path, config):
        logger.debug(f"Skipping file (filtered): {file_path.name}")
        return True
    
    # Ensure destination folder exists
    try:
        config.needs_action_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        logger.error(f"Failed to create Needs_Action folder: {e}")
        return False
    
    # Create destination path (handle duplicates)
    destination = config.needs_action_path / file_path.name
    counter = 1
    while destination.exists():
        stem = file_path.stem
        suffix = file_path.suffix
        destination = config.needs_action_path / f"{stem}_{counter}{suffix}"
        counter += 1
    
    if config.dry_run:
        logger.info(f"[DRY RUN] Would copy {file_path.name} → {destination.name}")
        return True
    
    # Copy file to Needs_Action
    try:
        shutil.copy2(file_path, destination)
        logger.info(f"Copied file: {file_path.name} → {destination.name}")
    except (OSError, IOError, shutil.Error) as e:
        logger.error(f"Failed to copy file: {e}")
        return False
    
    # Create metadata file
    create_metadata_file(file_path, destination, config, logger)
    
    # Log to daily JSON log
    log_processing_entry(file_path, destination, config, logger)
    
    return True


def log_processing_entry(
    original: Path,
    destination: Path,
    config: Config,
    logger: logging.Logger
) -> bool:
    """
    Append processing entry to daily JSON log.
    
    Args:
        original: Original file path
        destination: Destination file path
        config: Configuration object
        logger: Logger instance
        
    Returns:
        bool: True if logging successful
    """
    import json
    
    today = datetime.now().strftime('%Y-%m-%d')
    log_file = config.logs_path / f"{today}.json"
    
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": "file_processed",
        "original_file": str(original),
        "destination_file": str(destination),
        "file_size": destination.stat().st_size if destination.exists() else 0,
        "status": "pending"
    }
    
    if config.dry_run:
        logger.info(f"[DRY RUN] Would log entry to {today}.json")
        return True
    
    try:
        # Ensure logs folder exists
        config.logs_path.mkdir(parents=True, exist_ok=True)
        
        # Read existing entries or create new
        entries = []
        if log_file.exists():
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    entries = json.load(f)
            except (json.JSONDecodeError, IOError):
                entries = []
        
        # Append new entry
        entries.append(entry)
        
        # Write back
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(entries, f, indent=2)
        
        logger.debug(f"Logged entry to {today}.json")
        return True
        
    except (OSError, IOError) as e:
        logger.error(f"Failed to write log entry: {e}")
        return False


# =============================================================================
# Event Handler
# =============================================================================

class InboxEventHandler(FileSystemEventHandler):
    """
    Handles file system events in the Inbox folder.
    
    Processes new files by copying them to Needs_Action with metadata.
    """
    
    def __init__(self, config: Config, logger: logging.Logger):
        """
        Initialize the event handler.
        
        Args:
            config: Configuration object
            logger: Logger instance
        """
        super().__init__()
        self.config = config
        self.logger = logger
        self._processing_lock = set()  # Track files being processed
    
    def _should_process(self, path: str) -> bool:
        """
        Check if event should be processed.
        
        Args:
            path: File path from event
            
        Returns:
            bool: True if should process
        """
        # Ignore directories
        if os.path.isdir(path):
            return False
        
        # Ignore hidden files
        if os.path.basename(path).startswith('.'):
            return False
        
        # Check if already processing
        if path in self._processing_lock:
            return False
        
        return True
    
    def _process_event(self, path: str, event_type: str) -> None:
        """
        Process a file system event with error handling.
        
        Args:
            path: File path
            event_type: Type of event
        """
        if not self._should_process(path):
            return
        
        file_path = Path(path)
        self._processing_lock.add(path)
        
        try:
            # Small delay to ensure file is fully written
            time.sleep(0.1)
            
            self.logger.info(f"Event: {event_type} | File: {file_path.name}")
            
            if file_path.exists():
                success = process_new_file(file_path, self.config, self.logger)
                if success:
                    self.logger.info(f"✓ Successfully processed: {file_path.name}")
                else:
                    self.logger.error(f"✗ Failed to process: {file_path.name}")
            else:
                self.logger.warning(f"File no longer exists: {file_path.name}")
                
        except Exception as e:
            # Catch-all to prevent watcher from crashing
            self.logger.exception(f"Unexpected error processing {file_path.name}: {e}")
            
        finally:
            self._processing_lock.discard(path)
    
    def on_created(self, event) -> None:
        """Handle file creation events."""
        if isinstance(event, FileCreatedEvent):
            self._process_event(event.src_path, "CREATED")
    
    def on_moved(self, event) -> None:
        """Handle file move events (file moved into inbox)."""
        if isinstance(event, FileMovedEvent):
            self._process_event(event.dest_path, "MOVED")


# =============================================================================
# Main Watcher
# =============================================================================

def ensure_folders_exist(config: Config, logger: logging.Logger) -> bool:
    """
    Ensure all required folders exist.
    
    Args:
        config: Configuration object
        logger: Logger instance
        
    Returns:
        bool: True if successful
    """
    folders = [config.inbox_path, config.needs_action_path, config.logs_path]
    
    for folder in folders:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Ensured folder exists: {folder}")
        except OSError as e:
            logger.error(f"Failed to create folder {folder}: {e}")
            return False
    
    return True


def process_existing_files(config: Config, logger: logging.Logger) -> int:
    """
    Process any files already in the Inbox on startup.
    
    Args:
        config: Configuration object
        logger: Logger instance
        
    Returns:
        int: Number of files processed
    """
    processed = 0
    
    if not config.inbox_path.exists():
        return processed
    
    for file_path in config.inbox_path.iterdir():
        if file_path.is_file() and is_valid_file(file_path, config):
            if process_new_file(file_path, config, logger):
                processed += 1
    
    if processed > 0:
        logger.info(f"Processed {processed} existing file(s) in Inbox")
    
    return processed


def run_watcher(config: Config, logger: logging.Logger) -> None:
    """
    Run the file system watcher continuously.
    
    Args:
        config: Configuration object
        logger: Logger instance
    """
    # Ensure folders exist
    if not ensure_folders_exist(config, logger):
        logger.error("Failed to set up required folders")
        return
    
    # Process existing files first
    process_existing_files(config, logger)
    
    # Set up the observer
    event_handler = InboxEventHandler(config, logger)
    observer = Observer()
    observer.schedule(
        event_handler,
        str(config.inbox_path),
        recursive=False
    )
    
    # Start watching
    observer.start()
    logger.info(f"Watching folder: {config.inbox_path}")
    logger.info("Press Ctrl+C to stop...")
    
    if config.dry_run:
        logger.warning("DRY RUN MODE - No files will be modified")
    
    try:
        while True:
            time.sleep(config.watcher_timeout)
    except KeyboardInterrupt:
        logger.info("Shutdown signal received")
    except Exception as e:
        logger.exception(f"Watcher error: {e}")
    finally:
        observer.stop()
        observer.join()
        logger.info("Watcher stopped")


def main():
    """Entry point."""
    # Parse command line arguments
    dry_run_arg = "--dry-run" in sys.argv or "-n" in sys.argv
    
    # Initialize configuration
    config = Config()
    
    # Override dry_run from command line
    if dry_run_arg:
        config.dry_run = True
    
    # Set up logging
    logger = setup_logging(config)
    
    # Log startup
    logger.info("=" * 50)
    logger.info("AI Employee Vault - File Watcher")
    logger.info("=" * 50)
    logger.info(f"Vault Path: {config.vault_path}")
    logger.info(f"Inbox Path: {config.inbox_path}")
    logger.info(f"Dry Run: {config.dry_run}")
    logger.info(f"Log Level: {config.log_level}")
    logger.info("=" * 50)
    
    # Run the watcher
    run_watcher(config, logger)


if __name__ == "__main__":
    main()
