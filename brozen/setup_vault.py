#!/usr/bin/env python3
"""
setup_vault.py
==============
Creates the complete Obsidian Vault folder structure and initializes
all required markdown files for the AI Employee Bronze Tier.

Usage:
    python setup_vault.py [--vault-path <path>]

Environment Variables:
    VAULT_PATH: Optional. Override default vault location.
"""

import os
import sys
import io
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Fix Windows console encoding for Unicode characters
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Load environment variables from .env file
load_dotenv()


# =============================================================================
# Configuration
# =============================================================================

# Default vault folder structure
VAULT_FOLDERS = [
    "Needs_Action",
    "Plans",
    "Done",
    "Logs",
    "Pending_Approval",
    "Approved",
    "Rejected",
    "Inbox",  # Watcher monitors this folder
]

# Root-level markdown files to create
VAULT_FILES = {
    "Dashboard.md": """---
type: dashboard
created: {timestamp}
last_updated: {timestamp}
---

# Dashboard

> Central hub for the AI Employee system

## Active Tasks

| Task | Status | Priority | Due Date |
|------|--------|----------|----------|
| *No active tasks* | - | - | - |

## Recent Activity

| Date | Action | Details |
|------|--------|---------|
| {timestamp} | System Initialized | Vault created |

## Quick Stats

- **Total Tasks Processed**: 0
- **Pending Approval**: 0
- **Completed Today**: 0

---
*Last updated: {timestamp}*
""",

    "Company_Handbook.md": """---
type: handbook
version: 1.0.0
created: {timestamp}
---

# Company Handbook

## Core Values

1. **Integrity** - Always act with honesty and transparency
2. **Excellence** - Deliver high-quality work consistently
3. **Responsibility** - Own your actions and decisions

## Rules and Policies

### Financial Rules

- **Rule**: Always require approval for payments
  - No payment shall be processed without explicit approval
  - All payment requests must be documented in Pending_Approval/
  - Approval must be recorded in Approved/ folder

### Communication Standards

- **Rule**: Be professional in communication
  - Use clear, respectful language in all interactions
  - Respond to requests in a timely manner
  - Document all significant communications

### Data Handling

- Maintain confidentiality of sensitive information
- Store all records in the appropriate vault folders
- Follow the state machine flow for task processing

## Workflow

```
Inbox → Needs_Action → Plans → Done
                        ↓
                  Pending_Approval → Approved/Rejected
```

---
*Version 1.0.0 | Created: {timestamp}*
""",

    "Business_Goals.md": """---
type: goals
quarter: Q1
year: 2026
created: {timestamp}
---

# Business Goals

## Monthly Revenue Goal

| Month | Target | Actual | Status |
|-------|--------|--------|--------|
| January | $0 | $0 | ⏳ Pending |
| February | $0 | $0 | ⏳ Pending |
| March | $0 | $0 | ⏳ Pending |

### Revenue Streams

1. **Primary Service** - Target: $0/month
2. **Secondary Service** - Target: $0/month
3. **Consulting** - Target: $0/month

## Active Projects

| Project | Status | Priority | Deadline |
|---------|--------|----------|----------|
| AI Employee Setup | 🟡 In Progress | High | TBD |
| *Add new projects* | ⚪ Not Started | - | - |

### Project Details

#### AI Employee Setup
- **Objective**: Build a functional AI Employee system
- **Current Phase**: Bronze Tier Foundation
- **Next Steps**: 
  - [ ] Complete watcher implementation
  - [ ] Test file processing flow
  - [ ] Document usage patterns

## Key Performance Indicators (KPIs)

- Tasks completed per day
- Response time to requests
- Customer satisfaction score
- Revenue growth rate

---
*Last updated: {timestamp}*
""",
}


def get_vault_path() -> Path:
    """
    Determine the vault path from environment or use default.
    
    Returns:
        Path: Absolute path to the vault directory
    """
    env_path = os.getenv("VAULT_PATH")
    if env_path:
        return Path(env_path).resolve()
    
    # Default: Create in current directory
    return Path(__file__).parent.resolve()


def create_folder_structure(vault_path: Path, dry_run: bool = False) -> bool:
    """
    Create all required folders in the vault.
    
    Args:
        vault_path: Base path for the vault
        dry_run: If True, only print what would be done
        
    Returns:
        bool: True if successful
    """
    print(f"\n📁 Creating folder structure at: {vault_path}")
    print("-" * 50)
    
    for folder in VAULT_FOLDERS:
        folder_path = vault_path / folder
        
        if dry_run:
            print(f"  [DRY RUN] Would create: {folder_path}")
            continue
            
        try:
            folder_path.mkdir(parents=True, exist_ok=True)
            print(f"  ✓ Created: {folder}/")
        except OSError as e:
            print(f"  ✗ Failed to create {folder}/: {e}")
            return False
    
    return True


def create_markdown_files(vault_path: Path, dry_run: bool = False) -> bool:
    """
    Create all required markdown files with content.
    
    Args:
        vault_path: Base path for the vault
        dry_run: If True, only print what would be done
        
    Returns:
        bool: True if successful
    """
    timestamp = datetime.now().isoformat()
    
    print(f"\n📄 Creating markdown files...")
    print("-" * 50)
    
    for filename, template in VAULT_FILES.items():
        file_path = vault_path / filename
        content = template.format(timestamp=timestamp)
        
        if dry_run:
            print(f"  [DRY RUN] Would create: {filename}")
            continue
            
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"  ✓ Created: {filename}")
        except IOError as e:
            print(f"  ✗ Failed to create {filename}: {e}")
            return False
    
    return True


def create_gitignore(vault_path: Path, dry_run: bool = False) -> bool:
    """
    Create a .gitignore file for the vault.
    
    Args:
        vault_path: Base path for the vault
        dry_run: If True, only print what would be done
        
    Returns:
        bool: True if successful
    """
    gitignore_content = """# AI Employee Vault - Git Ignore
# =================================

# Environment files
.env
.env.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
.venv/

# Logs
Logs/*.log
*.log

# OS files
.DS_Store
Thumbs.db
desktop.ini

# Editor files
.vscode/
.idea/
*.swp
*.swo

# Temporary files
*.tmp
*.temp
"""
    
    file_path = vault_path / ".gitignore"
    
    if dry_run:
        print(f"  [DRY RUN] Would create: .gitignore")
        return True
    
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(gitignore_content)
        print(f"  ✓ Created: .gitignore")
        return True
    except IOError as e:
        print(f"  ✗ Failed to create .gitignore: {e}")
        return False


def setup_vault(dry_run: bool = False) -> bool:
    """
    Main function to set up the complete vault structure.
    
    Args:
        dry_run: If True, only print what would be done
        
    Returns:
        bool: True if all operations successful
    """
    vault_path = get_vault_path()
    
    print("=" * 60)
    print("  AI Employee Vault Setup - Bronze Tier")
    print("=" * 60)
    print(f"\nVault Location: {vault_path}")
    
    if dry_run:
        print("\n⚠️  DRY RUN MODE - No changes will be made\n")
    
    # Create folders
    if not create_folder_structure(vault_path, dry_run):
        print("\n✗ Folder creation failed!")
        return False
    
    # Create markdown files
    if not create_markdown_files(vault_path, dry_run):
        print("\n✗ File creation failed!")
        return False
    
    # Create .gitignore
    if not create_gitignore(vault_path, dry_run):
        print("\n✗ .gitignore creation failed!")
        return False
    
    print("\n" + "=" * 60)
    if dry_run:
        print("  DRY RUN COMPLETE - No changes made")
    else:
        print("  ✓ Vault setup complete!")
        print(f"\n  Next steps:")
        print(f"  1. cd {vault_path}")
        print(f"  2. pip install -r requirements.txt")
        print(f"  3. python watcher.py")
    print("=" * 60 + "\n")
    
    return True


def main():
    """Entry point with argument parsing."""
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    
    success = setup_vault(dry_run=dry_run)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
