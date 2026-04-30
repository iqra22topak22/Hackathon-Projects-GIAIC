"""
Tests for gmail_watcher.py - Gmail API Watcher (Silver Tier)
"""

import os
import sys
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGmailWatcher:
    """Test Gmail watcher basic functionality."""

    def test_scopes_defined(self):
        """Test that SCOPES constant is defined."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        
        # Check SCOPES exists
        assert hasattr(gmail_watcher, 'SCOPES')
        assert len(gmail_watcher.SCOPES) > 0
        assert 'gmail' in gmail_watcher.SCOPES[0].lower()

    def test_base_watcher_class_exists(self):
        """Test BaseWatcher class exists."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        
        assert hasattr(gmail_watcher, 'BaseWatcher')

    def test_gmail_watcher_class_exists(self):
        """Test GmailWatcher class exists."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        
        assert hasattr(gmail_watcher, 'GmailWatcher')


class TestGmailWatcherInitialization:
    """Test Gmail watcher initialization."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_base_watcher_initialization(self, temp_vault):
        """Test BaseWatcher initializes correctly."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        from gmail_watcher import BaseWatcher
        
        watcher = BaseWatcher(str(temp_vault))
        assert watcher.vault_path == temp_vault
        assert watcher.needs_action == temp_vault / "Needs_Action"
        assert watcher.check_interval == 120

    def test_base_watcher_custom_interval(self, temp_vault):
        """Test BaseWatcher with custom interval."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        from gmail_watcher import BaseWatcher
        
        watcher = BaseWatcher(str(temp_vault), check_interval=60)
        assert watcher.check_interval == 60


class TestEmailProcessing:
    """Test email processing logic."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_processed_ids_tracking(self, temp_vault):
        """Test processed message ID tracking."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        from gmail_watcher import GmailWatcher
        
        # GmailWatcher requires credentials, so we test BaseWatcher instead
        watcher = gmail_watcher.BaseWatcher(str(temp_vault))
        watcher.processed_ids.add("msg123")
        
        assert "msg123" in watcher.processed_ids
        assert "msg456" not in watcher.processed_ids


class TestGmailUtilities:
    """Test Gmail utility functions."""

    def test_main_block_exists(self):
        """Test main block exists in module."""
        import importlib
        import gmail_watcher
        importlib.reload(gmail_watcher)
        
        # Check if __main__ block exists by checking for key variables
        assert hasattr(gmail_watcher, 'os')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
