"""Quick verification test for AI Employee Vault"""
import re
import sys
import io
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("=" * 60)
print("AI Employee Vault - Quick Verification")
print("=" * 60)

# Test 1: JSON extraction
print("\n1. Testing JSON extraction...")
markdown = '```json\n{"test": "value", "number": 42}\n```'
match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', markdown, re.DOTALL)
assert match is not None, "Markdown JSON extraction failed"
assert "test" in match.group(1), "JSON content extraction failed"
print("   ✓ JSON extraction from markdown works")

# Test 2: Raw JSON
raw_json = '{"test": "value"}'
match = re.search(r'(\{.*\})', raw_json, re.DOTALL)
assert match is not None, "Raw JSON extraction failed"
print("   ✓ Raw JSON extraction works")

# Test 3: Import all modules
print("\n2. Testing module imports...")
from watcher import Config as WatcherConfig
print("   ✓ watcher.py imports OK")

from gmail_watcher import BaseWatcher, GmailWatcher
print("   ✓ gmail_watcher.py imports OK")

from whatsapp_watcher import Config as WhatsAppConfig
print("   ✓ whatsapp_watcher.py imports OK")

from process_tasks import Config as ProcessorConfig, QwenReasoningEngine, TaskProcessor
print("   ✓ process_tasks.py imports OK")

from setup_vault import main as setup_main
print("   ✓ setup_vault.py imports OK")

# Test 4: Config initialization
print("\n3. Testing configuration...")
config = ProcessorConfig()
assert config.vault_path.exists(), "Vault path doesn't exist"
assert config.qwen_model == "qwen-max", "Default model incorrect"
assert config.max_iterations == 8, "Default iterations incorrect"
print(f"   ✓ Config initialized: {config.vault_path}")

# Test 5: Folder structure
print("\n4. Testing folder structure...")
required_folders = [
    config.plans_path,
    config.pending_approval_path,
    config.done_path,
    config.logs_path,
    config.needs_action_path
]
for folder in required_folders:
    assert folder.exists(), f"Folder missing: {folder}"
print(f"   ✓ All {len(required_folders)} required folders exist")

# Test 6: Documentation files
print("\n5. Testing documentation...")
vault = Path(__file__).parent
docs = [
    "README.md",
    "Dashboard.md", 
    "Company_Handbook.md",
    "Business_Goals.md",
    "LICENSE",
    "CHANGELOG.md",
    "CONTRIBUTING.md"
]
for doc in docs:
    doc_path = vault / doc
    assert doc_path.exists(), f"Missing: {doc}"
print(f"   ✓ All {len(docs)} documentation files exist")

# Test 7: Test files
print("\n6. Testing test suite...")
tests_path = vault / "tests"
test_files = [
    "test_watcher.py",
    "test_gmail_watcher.py",
    "test_whatsapp_watcher.py",
    "test_process_tasks.py",
    "simple_tests.py"
]
for test in test_files:
    test_path = tests_path / test
    assert test_path.exists(), f"Missing test: {test}"
print(f"   ✓ All {len(test_files)} test files exist")

# Test 8: Skills directory
print("\n7. Testing AI skills...")
skills_path = vault / ".claude" / "skills"
skill_dirs = ["claude-reasoning-loop", "gmail-watcher", "whatsapp-watcher", "linkedin-poster"]
for skill in skill_dirs:
    skill_path = skills_path / skill
    assert skill_path.exists(), f"Missing skill: {skill}"
print(f"   ✓ All {len(skill_dirs)} AI skills exist")

print("\n" + "=" * 60)
print("ALL TESTS PASSED! ✓")
print("=" * 60)
print("\nYour AI Employee Vault is ready for the hackathon!")
