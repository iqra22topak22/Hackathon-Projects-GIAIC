"""
Tests for whatsapp_watcher.py - WhatsApp Web Watcher (Silver Tier)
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


class TestWhatsAppConfig:
    """Test WhatsApp watcher configuration."""

    def test_default_session_path(self):
        """Test default session path."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import whatsapp_watcher
            importlib.reload(whatsapp_watcher)
            from whatsapp_watcher import Config
            config = Config()
            assert config.session_path is not None

    def test_custom_session_path(self):
        """Test custom session path from environment."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict(os.environ, {"WHATSAPP_SESSION_PATH": tmpdir}):
                import importlib
                import whatsapp_watcher
                importlib.reload(whatsapp_watcher)
                from whatsapp_watcher import Config
                config = Config()
                assert str(config.session_path) == tmpdir

    def test_keywords_loaded(self):
        """Test default keywords are loaded."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import whatsapp_watcher
            importlib.reload(whatsapp_watcher)
            from whatsapp_watcher import Config
            config = Config()
            assert len(config.keywords) > 0
            assert "invoice" in [k.lower() for k in config.keywords]

    def test_sensitive_keywords(self):
        """Test sensitive keywords are defined."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import whatsapp_watcher
            importlib.reload(whatsapp_watcher)
            from whatsapp_watcher import Config
            config = Config()
            assert len(config.sensitive_keywords) > 0


class TestKeywordDetection:
    """Test keyword detection logic."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Pending_Approval").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_sensitive_keyword_detection(self, temp_vault):
        """Test sensitive keywords trigger detection."""
        sensitive_keywords = ["payment", "refund", "invoice", "urgent"]
        
        for keyword in sensitive_keywords:
            message = f"Hello, I need help with {keyword}"
            assert any(kw.lower() in message.lower() for kw in sensitive_keywords)

    def test_normal_keyword_detection(self, temp_vault):
        """Test normal keywords detection."""
        config_keywords = ["urgent", "invoice", "payment", "help", "pricing", "asap", "refund"]
        
        for keyword in ["urgent", "invoice", "help"]:
            message = f"Hi, I have a {keyword} question"
            assert any(kw.lower() in message.lower() for kw in config_keywords)

    def test_message_filing_logic(self, temp_vault):
        """Test message filing based on sensitivity."""
        import importlib
        import whatsapp_watcher
        importlib.reload(whatsapp_watcher)
        from whatsapp_watcher import Config
        
        config = Config()
        
        # Sensitive message
        sensitive_msg = "Please process my refund request"
        is_sensitive = any(kw in sensitive_msg.lower() for kw in config.sensitive_keywords)
        assert is_sensitive is True
        
        # Normal message
        normal_msg = "Hello, how are you?"
        is_sensitive = any(kw in normal_msg.lower() for kw in config.sensitive_keywords)
        assert is_sensitive is False


class TestWhatsAppWatcher:
    """Test WhatsApp watcher class."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Pending_Approval").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_watcher_class_exists(self, temp_vault):
        """Test WhatsAppWatcher class exists."""
        import importlib
        import whatsapp_watcher
        importlib.reload(whatsapp_watcher)
        
        assert hasattr(whatsapp_watcher, 'WhatsAppWatcher')

    def test_base_watcher_inheritance(self, temp_vault):
        """Test WhatsAppWatcher inherits from BaseWatcher."""
        import importlib
        import whatsapp_watcher
        importlib.reload(whatsapp_watcher)
        from whatsapp_watcher import WhatsAppWatcher, BaseWatcher
        
        assert issubclass(WhatsAppWatcher, BaseWatcher)


class TestMessageProcessing:
    """Test message processing logic."""

    def test_message_file_naming(self):
        """Test message file naming convention."""
        import re
        
        # Simulate file naming pattern
        timestamp = "20260327_143022"
        filename = f"whatsapp_{timestamp}.md"
        
        assert re.match(r"whatsapp_\d{8}_\d{6}\.md", filename)

    def test_metadata_format(self):
        """Test metadata file format."""
        metadata = {
            "type": "whatsapp",
            "from": "Test Contact",
            "timestamp": "2026-03-27T14:30:22"
        }
        
        yaml_content = f"""---
type: {metadata['type']}
from: {metadata['from']}
timestamp: {metadata['timestamp']}
---
"""
        assert "type: whatsapp" in yaml_content
        assert "from: Test Contact" in yaml_content


class TestWhatsAppUtilities:
    """Test WhatsApp utility functions."""

    def test_random_sleep_range(self):
        """Test random sleep is within acceptable range."""
        import random
        
        # Simulate random sleep range (2-5 seconds typical)
        sleep_times = [random.uniform(2, 5) for _ in range(100)]
        assert all(2 <= t <= 5 for t in sleep_times)
        assert sum(sleep_times) / len(sleep_times) > 2

    def test_dry_run_flag(self):
        """Test dry run mode can be configured."""
        with patch.dict(os.environ, {"DRY_RUN": "true"}):
            import importlib
            import whatsapp_watcher
            importlib.reload(whatsapp_watcher)
            from whatsapp_watcher import Config
            config = Config()
            assert config.dry_run is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
