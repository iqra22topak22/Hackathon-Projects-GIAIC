"""
Tests for process_tasks.py - Task Processor with Qwen Integration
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


class TestProcessorConfig:
    """Test processor configuration."""

    def test_default_model(self):
        """Test default Qwen model."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import process_tasks
            importlib.reload(process_tasks)
            from process_tasks import Config
            config = Config()
            assert config.qwen_model == "qwen-max"

    def test_custom_model(self):
        """Test custom model from environment."""
        with patch.dict(os.environ, {"QWEN_MODEL": "qwen-plus"}):
            import importlib
            import process_tasks
            importlib.reload(process_tasks)
            from process_tasks import Config
            config = Config()
            assert config.qwen_model == "qwen-plus"

    def test_max_iterations(self):
        """Test max iterations setting."""
        with patch.dict(os.environ, {"MAX_ITERATIONS": "10"}):
            import importlib
            import process_tasks
            importlib.reload(process_tasks)
            from process_tasks import Config
            config = Config()
            assert config.max_iterations == 10

    def test_default_iterations(self):
        """Test default max iterations."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import process_tasks
            importlib.reload(process_tasks)
            from process_tasks import Config
            config = Config()
            assert config.max_iterations == 8

    def test_dry_run_default(self):
        """Test dry run defaults to False."""
        with patch.dict(os.environ, {}, clear=True):
            import importlib
            import process_tasks
            importlib.reload(process_tasks)
            from process_tasks import Config
            config = Config()
            assert config.dry_run is False


class TestQwenReasoningEngine:
    """Test Qwen reasoning engine."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Plans").mkdir()
        (vault / "Logs").mkdir()
        (vault / "Company_Handbook.md").write_text("# Handbook")
        (vault / "Business_Goals.md").write_text("# Goals")
        yield vault
        shutil.rmtree(tmpdir)

    def test_engine_class_exists(self, temp_vault):
        """Test QwenReasoningEngine class exists."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        
        assert hasattr(process_tasks, 'QwenReasoningEngine')

    def test_json_extraction_from_markdown(self):
        """Test JSON extraction from markdown code blocks."""
        import re
        
        # Test markdown-wrapped JSON
        markdown_json = '''```json
{"test": "value", "number": 42}
```'''
        
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', markdown_json, re.DOTALL)
        assert json_match is not None
        assert "test" in json_match.group(1)

    def test_raw_json_extraction(self):
        """Test raw JSON extraction without markdown."""
        import re
        
        raw_json = '{"test": "value", "number": 42}'
        json_match = re.search(r'(\{.*\})', raw_json, re.DOTALL)
        
        assert json_match is not None
        assert "test" in json_match.group(1)


class TestPlanCreation:
    """Test plan creation functionality."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Plans").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_plan_file_creation(self, temp_vault):
        """Test plan file is created with correct structure."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        from process_tasks import Config, QwenReasoningEngine
        import logging
        
        config = Config()
        logger = logging.getLogger("test")
        engine = QwenReasoningEngine(config, logger)
        
        analysis = {
            "priority": "high",
            "file_type": "email",
            "requires_approval": True,
            "plan_title": "Test Plan",
            "objective": "Test objective",
            "steps": ["Step 1", "Step 2", "Step 3"],
            "reasoning": "Test reasoning",
            "approval_reason": "Test approval"
        }
        
        file_path = temp_vault / "Needs_Action" / "test_task.txt"
        file_path.write_text("Test content")
        
        plan_path = engine.create_plan(analysis, file_path)
        
        assert plan_path.exists()
        content = plan_path.read_text()
        assert "Test Plan" in content
        assert "Test objective" in content
        assert "- [ ] Step 1" in content

    def test_plan_yaml_frontmatter(self, temp_vault):
        """Test plan has correct YAML frontmatter."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        from process_tasks import Config, QwenReasoningEngine
        import logging
        
        config = Config()
        logger = logging.getLogger("test")
        engine = QwenReasoningEngine(config, logger)
        
        analysis = {
            "priority": "high",
            "plan_title": "Test Plan",
            "objective": "Test",
            "steps": ["Step 1"],
            "file_type": "email"
        }
        
        file_path = temp_vault / "Needs_Action" / "test.txt"
        file_path.write_text("Test")
        
        plan_path = engine.create_plan(analysis, file_path)
        content = plan_path.read_text()
        
        assert content.startswith("---")
        assert "type: plan" in content
        assert "status: active" in content
        assert "priority: high" in content


class TestTaskProcessor:
    """Test main task processor class."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Plans").mkdir()
        (vault / "Done").mkdir()
        (vault / "Logs").mkdir()
        (vault / "Company_Handbook.md").write_text("# Handbook\n\nContent")
        (vault / "Business_Goals.md").write_text("# Goals\n\nContent")
        yield vault
        shutil.rmtree(tmpdir)

    def test_processor_class_exists(self, temp_vault):
        """Test TaskProcessor class exists."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        
        assert hasattr(process_tasks, 'TaskProcessor')

    def test_get_task_files(self, temp_vault):
        """Test task file discovery."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        from process_tasks import Config, TaskProcessor
        import logging
        
        # Create test files
        (temp_vault / "Needs_Action" / "task1.txt").write_text("Task 1")
        (temp_vault / "Needs_Action" / "task2.md").write_text("Task 2")
        (temp_vault / "Needs_Action" / "ignore.pdf").write_text("Ignore")
        
        config = Config()
        logger = logging.getLogger("test")
        processor = TaskProcessor(config, logger)
        
        files = processor.get_task_files()
        
        assert len(files) == 2
        assert all(f.suffix in ['.txt', '.md'] for f in files)


class TestBasicPlanFallback:
    """Test basic plan creation when AI fails."""

    @pytest.fixture
    def temp_vault(self):
        """Create temporary vault structure."""
        tmpdir = tempfile.mkdtemp()
        vault = Path(tmpdir)
        (vault / "Needs_Action").mkdir()
        (vault / "Plans").mkdir()
        (vault / "Logs").mkdir()
        yield vault
        shutil.rmtree(tmpdir)

    def test_basic_plan_creation(self, temp_vault):
        """Test basic plan is created as fallback."""
        import importlib
        import process_tasks
        importlib.reload(process_tasks)
        from process_tasks import Config, TaskProcessor
        import logging
        
        config = Config()
        logger = logging.getLogger("test")
        processor = TaskProcessor(config, logger)
        
        file_path = temp_vault / "Needs_Action" / "test_task.txt"
        file_path.write_text("Test content")
        
        plan_path = processor._create_basic_plan(file_path, "Test content")
        
        assert plan_path.exists()
        content = plan_path.read_text()
        assert "Plan: Process test_task.txt" in content
        assert "Basic plan created" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
