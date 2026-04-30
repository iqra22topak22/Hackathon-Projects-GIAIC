"""
Simple Tests for AI Employee Vault - Silver Tier

These tests verify that all core components exist and work correctly.
Run with: python -m pytest tests/simple_tests.py -v
"""

import os
import sys
import re
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_watcher_exists():
    """Test that watcher.py exists and has required components."""
    import watcher
    assert hasattr(watcher, 'Config')
    assert hasattr(watcher, 'InboxEventHandler')
    assert hasattr(watcher, 'main')
    print("✓ watcher.py has all required components")


def test_gmail_watcher_exists():
    """Test that gmail_watcher.py exists and has required components."""
    import gmail_watcher
    assert hasattr(gmail_watcher, 'BaseWatcher')
    assert hasattr(gmail_watcher, 'GmailWatcher')
    print("✓ gmail_watcher.py has all required components")


def test_whatsapp_watcher_exists():
    """Test that whatsapp_watcher.py exists and has required components."""
    import whatsapp_watcher
    assert hasattr(whatsapp_watcher, 'Config')
    assert hasattr(whatsapp_watcher, 'BaseWatcher')
    assert hasattr(whatsapp_watcher, 'WhatsAppWatcher')
    print("✓ whatsapp_watcher.py has all required components")


def test_process_tasks_exists():
    """Test that process_tasks.py exists and has required components."""
    import process_tasks
    assert hasattr(process_tasks, 'Config')
    assert hasattr(process_tasks, 'QwenReasoningEngine')
    assert hasattr(process_tasks, 'TaskProcessor')
    assert hasattr(process_tasks, 'main')
    print("✓ process_tasks.py has all required components")


def test_setup_vault_exists():
    """Test that setup_vault.py exists and has required components."""
    import setup_vault
    assert hasattr(setup_vault, 'main')
    print("✓ setup_vault.py has main function")


def test_qwen_json_extraction():
    """Test JSON extraction from markdown code blocks."""
    # Test markdown-wrapped JSON
    markdown_json = '''```json
{"test": "value", "number": 42}
```'''
    
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', markdown_json, re.DOTALL)
    assert json_match is not None
    assert "test" in json_match.group(1)
    print("✓ JSON extraction from markdown works")


def test_raw_json_extraction():
    """Test raw JSON extraction without markdown."""
    raw_json = '{"test": "value", "number": 42}'
    json_match = re.search(r'(\{.*\})', raw_json, re.DOTALL)
    
    assert json_match is not None
    assert "test" in json_match.group(1)
    print("✓ Raw JSON extraction works")


def test_config_loading():
    """Test configuration loading from environment."""
    os.environ['DRY_RUN'] = 'true'
    os.environ['QWEN_MODEL'] = 'qwen-test'
    
    import process_tasks
    config = process_tasks.Config()
    
    assert config.dry_run is True
    assert config.qwen_model == 'qwen-test'
    print("✓ Configuration loading works")
    
    # Cleanup
    del os.environ['DRY_RUN']
    del os.environ['QWEN_MODEL']


def test_folder_structure():
    """Test that required folders exist."""
    import process_tasks
    config = process_tasks.Config()
    
    required_folders = [
        config.plans_path,
        config.pending_approval_path,
        config.done_path,
        config.logs_path
    ]
    
    for folder in required_folders:
        assert folder.exists(), f"Folder {folder} does not exist"
    
    print("✓ All required folders exist")


def test_documentation_files():
    """Test that required documentation files exist."""
    vault_path = Path(__file__).parent.parent
    
    required_files = [
        vault_path / "README.md",
        vault_path / "Dashboard.md",
        vault_path / "Company_Handbook.md",
        vault_path / "Business_Goals.md",
        vault_path / "LICENSE",
        vault_path / "CHANGELOG.md",
        vault_path / "CONTRIBUTING.md"
    ]
    
    for file_path in required_files:
        assert file_path.exists(), f"File {file_path} does not exist"
    
    print("✓ All documentation files exist")


def test_test_files_exist():
    """Test that test files exist."""
    tests_path = Path(__file__).parent
    
    required_files = [
        tests_path / "test_watcher.py",
        tests_path / "test_gmail_watcher.py",
        tests_path / "test_whatsapp_watcher.py",
        tests_path / "test_process_tasks.py"
    ]
    
    for file_path in required_files:
        assert file_path.exists(), f"Test file {file_path} does not exist"
    
    print("✓ All test files exist")


def test_requirements_file():
    """Test that requirements.txt exists and has content."""
    vault_path = Path(__file__).parent.parent
    req_file = vault_path / "requirements.txt"
    
    assert req_file.exists()
    
    content = req_file.read_text()
    assert len(content) > 0
    assert 'watchdog' in content or 'google' in content
    print("✓ requirements.txt exists and has content")


if __name__ == "__main__":
    print("=" * 60)
    print("Running AI Employee Vault - Simple Tests")
    print("=" * 60)
    
    tests = [
        test_watcher_exists,
        test_gmail_watcher_exists,
        test_whatsapp_watcher_exists,
        test_process_tasks_exists,
        test_setup_vault_exists,
        test_qwen_json_extraction,
        test_raw_json_extraction,
        test_config_loading,
        test_folder_structure,
        test_documentation_files,
        test_test_files_exist,
        test_requirements_file
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"✗ {test.__name__} FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test.__name__} ERROR: {e}")
            failed += 1
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    sys.exit(0 if failed == 0 else 1)
