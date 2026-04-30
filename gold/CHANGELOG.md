# Changelog

All notable changes to the AI Employee Vault project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Complete test suite for all watcher scripts and task processor
- pytest configuration for running tests
- LICENSE file (MIT License)
- CONTRIBUTING.md for contribution guidelines
- CHANGELOG.md for tracking changes

### Changed
- Fixed Qwen CLI integration to use stdin instead of command-line arguments
- Improved JSON extraction to handle markdown code blocks
- Enhanced error handling in process_tasks.py with better logging

### Fixed
- Qwen CLI prompt passing issue that caused empty responses
- JSON parsing errors when Qwen returns markdown-wrapped JSON
- Variable scoping issues in exception handlers

## [1.1.0] - 2026-03-27

### Added
- Silver Tier features implementation
- Qwen CLI integration for intelligent reasoning
- Ralph Wiggum iterative reasoning loop (max 8 iterations)
- HITL (Human-in-the-Loop) approval workflow
- Context-aware analysis using Company_Handbook.md & Business_Goals.md
- Sensitive action detection (replies, posts, payments, refunds)

### Changed
- Updated process_tasks.py with Silver Tier features
- Enhanced logging with file and console handlers
- Improved plan generation with structured checkboxes

## [1.0.0] - 2026-03-26

### Added
- Initial Bronze Tier release
- File system watcher (watcher.py)
- Gmail API watcher (gmail_watcher.py)
- WhatsApp Web watcher (whatsapp_watcher.py)
- Task processor with AI integration (process_tasks.py)
- Vault setup script (setup_vault.py)
- Gmail authentication script (auth_gmail.py)
- PM2 service configuration (ecosystem.config.js)
- Complete documentation (README.md, Dashboard.md, Company_Handbook.md, Business_Goals.md)
- Environment configuration (.env.example)
- Python dependencies (requirements.txt)

### Folder Structure
- `/Inbox` - Drop zone for new files
- `/Needs_Action` - New tasks appear here
- `/Plans` - Generated action plans
- `/Done` - Completed tasks
- `/Pending_Approval` - Sensitive items requiring approval
- `/Approved` - Approved items
- `/Rejected` - Rejected items
- `/Logs` - Daily logs (JSON + log files)
- `/.claude/skills/` - AI skill definitions

---

## Version History Summary

| Version | Date | Tier | Key Features |
|---------|------|------|--------------|
| 1.0.0 | 2026-03-26 | Bronze | Foundation, Watchers, Basic Processing |
| 1.1.0 | 2026-03-27 | Silver | Qwen Integration, HITL, Reasoning Loop |
| Unreleased | - | Gold | MCP Servers, Autonomous Actions |

---

## Upcoming Features (Gold Tier)

- [ ] MCP server integration for external actions
- [ ] Automated LinkedIn posting
- [ ] Bank transaction monitoring
- [ ] Monday Morning CEO Briefing feature
- [ ] Advanced scheduling via cron/Task Scheduler
- [ ] Web dashboard for vault monitoring
- [ ] Multi-vault support
- [ ] Plugin architecture for custom skills
