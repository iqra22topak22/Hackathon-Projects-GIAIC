"""
Tests for watcher.py - File System Watcher (Bronze Tier)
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


class TestWatcherConfig:
    """Test watcher configuration handling."""

    def test_default_vault_path(self):
        """Test default vault path resolution."""
        with patch.dict(os.environ, {}, clear=True):
            # Reload module to pick up env changes
            import importlib
            import watcher
            importlib.reload(watcher)
            from watcher import Config
            config = Config()
            assert config.vault_path is not None

    def test_dry_run_default(self):
        """Test dry run defaults to False."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import watcher
            importlib.reload(watcher)
            from watcher import Config
            config = Config()
            assert config.dry_run is False

    def test_dry_run_from_env(self):
        """Test dry run from environment variable."""
        with patch.dict(os.environ, {"DRY_RUN": "true"}):
            import importlib
            import watcher
            importlib.reload(watcher)
            from watcher import Config
            config = Config()
            assert config.dry_run is True


class TestWatcherUtilities:
    """Test watcher utility functions."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Inbox").mkdir()
        (vault / "Needs_Action").mkdir()
        (vault / "Done").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_ensure_folders(self, temp_vault):
        """Test folder creation utility."""
        folders = ["Inbox", "Needs_Action", "Done", "Plans", "Logs"]
        
        for folder in folders:
            folder_path = temp_vault / folder
            assert not folder_path.exists()
            folder_path.mkdir(parents=True, exist_ok=True)
            assert folder_path.exists()

    def test_generate_frontmatter(self, temp_vault):
        """Test YAML frontmatter generation."""
        import importlib
        import watcher
        importlib.reload(watcher)
        from watcher import generate_frontmatter
        
        test_file = temp_vault / "test.txt"
        test_file.write_text("Test content")
        
        frontmatter = generate_frontmatter(test_file)
        
        assert "---" in frontmatter
        assert "type: file_drop" in frontmatter
        assert "source_file: test.txt" in frontmatter

    def test_is_valid_file(self, temp_vault):
        """Test file validation."""
        import importlib
        import watcher
        importlib.reload(watcher)
        from watcher import Config, is_valid_file
        
        config = Config()
        
        # Valid file
        valid_file = temp_vault / "task.txt"
        valid_file.write_text("Test")
        assert is_valid_file(valid_file, config) is True
        
        # Hidden file (should be invalid)
        hidden_file = temp_vault / ".hidden.txt"
        hidden_file.write_text("Test")
        # Note: is_valid_file checks name.startswith('.')
        assert is_valid_file(hidden_file, config) is False


class TestFileProcessing:
    """Test file processing logic."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Inbox").mkdir()
        (vault / "Needs_Action").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_process_new_file_dry_run(self, temp_vault):
        """Test file processing in dry run mode."""
        import importlib
        import watcher
        importlib.reload(watcher)
        from watcher import Config, process_new_file
        import logging
        
        with patch.dict(os.environ, {"VAULT_PATH": str(temp_vault), "DRY_RUN": "true"}):
            importlib.reload(watcher)
            from watcher import Config, process_new_file
            
            config = Config()
            logger = logging.getLogger("test")
            
            test_file = temp_vault / "Inbox" / "test_task.txt"
            test_file.write_text("Test task content")
            
            # Should not raise exception
            result = process_new_file(test_file, config, logger)
            assert result is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
