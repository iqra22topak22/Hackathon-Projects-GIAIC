# Contributing to AI Employee Vault

Thank you for your interest in contributing to the AI Employee Vault project! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Project Structure](#project-structure)
- [Coding Standards](#coding-standards)

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Keep discussions professional and on-topic

## Getting Started

1. **Fork the repository** (if applicable)
2. **Clone your fork**:
   ```bash
   git clone https://github.com/your-username/AI_Employee_Vault.git
   cd AI_Employee_Vault
   ```
3. **Create a branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

### Prerequisites

- Python 3.13 or higher
- Node.js v24+ LTS
- Claude Code subscription (or use free Gemini API with Claude Code Router)
- Obsidian v1.10.6+ (optional, for vault viewing)

### Install Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-cov pytest-timeout
```

### Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your configuration
# VAULT_PATH, API keys, etc.
```

## Making Changes

### Before You Start

1. Check existing issues and pull requests
2. Create a new issue for your feature/bug if one doesn't exist
3. Discuss complex changes before implementing

### Code Guidelines

1. **Follow existing code style**:
   - Use 4 spaces for indentation
   - Maximum line length: 100 characters
   - Use type hints for function signatures

2. **Write clear docstrings**:
   ```python
   def process_file(file_path: Path) -> bool:
       """Process a single task file.
       
       Args:
           file_path: Path to the task file
           
       Returns:
           True if processing succeeded, False otherwise
       """
   ```

3. **Add logging**:
   ```python
   self.logger.info(f"Processing: {file_path.name}")
   self.logger.debug(f"Content length: {len(content)}")
   ```

4. **Handle errors gracefully**:
   ```python
   try:
       # Operation
   except SpecificError as e:
       self.logger.error(f"Specific error: {e}")
       return fallback_value
   ```

## Testing

### Running Tests

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v

# Run specific test file
pytest tests/test_watcher.py -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

### Writing Tests

1. **Test file naming**: `test_*.py`
2. **Test class naming**: `Test*`
3. **Test function naming**: `test_*`
4. **Use fixtures** for common setup
5. **Mock external services** (APIs, file systems)

Example:
```python
class TestWatcherConfig:
    """Test watcher configuration handling."""

    def test_default_vault_path(self):
        """Test default vault path resolution."""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            assert config.vault_path is not None
```

## Submitting Changes

### Commit Messages

Follow the [Conventional Commits](https://www.conventionalcommits.org/) format:

```
feat: Add WhatsApp keyword detection
fix: Resolve JSON parsing error in Qwen integration
docs: Update README with installation steps
test: Add tests for Gmail watcher
refactor: Improve error handling in process_tasks.py
```

### Pull Request Checklist

- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] CHANGELOG.md updated
- [ ] No linting errors
- [ ] All tests pass

### PR Description Template

```markdown
## Description
Brief description of changes

## Related Issue
Fixes #123

## Changes
- List key changes
- Include breaking changes if any

## Testing
- How to test these changes
- Test cases covered

## Screenshots (if applicable)
```

## Project Structure

```
AI_Employee_Vault/
├── watcher.py              # File system watcher (Bronze)
├── gmail_watcher.py        # Gmail API watcher (Silver)
├── whatsapp_watcher.py     # WhatsApp Web watcher (Silver)
├── process_tasks.py        # Task processor with AI
├── setup_vault.py          # Vault initialization
├── auth_gmail.py           # Gmail OAuth setup
├── tests/                  # Test suite
│   ├── test_watcher.py
│   ├── test_gmail_watcher.py
│   ├── test_whatsapp_watcher.py
│   └── test_process_tasks.py
├── .claude/skills/         # AI skill definitions
├── Inbox/                  # Drop zone
├── Needs_Action/           # Pending tasks
├── Plans/                  # Generated plans
├── Done/                   # Completed tasks
└── Logs/                   # Log files
```

## Coding Standards

### Python Style Guide

- Follow [PEP 8](https://pep8.org/)
- Use type hints (Python 3.10+)
- Write docstrings for all public functions
- Keep functions focused (single responsibility)

### Logging Standards

```python
# Use appropriate log levels
self.logger.debug("Detailed info for debugging")
self.logger.info("General operational messages")
self.logger.warning("Unexpected but handled situations")
self.logger.error("Errors that don't stop execution")
self.logger.critical("Severe errors requiring immediate attention")
```

### Error Handling

```python
# Specific exception handling
try:
    result = api_call()
except ConnectionError as e:
    self.logger.error(f"Connection failed: {e}")
    return None
except TimeoutError as e:
    self.logger.error(f"Request timed out: {e}")
    return None
except Exception as e:
    self.logger.error(f"Unexpected error: {e}")
    return None
```

## Questions?

- Open an issue for questions
- Join the Wednesday Research Meeting (Zoom link in README.md)
- Check existing documentation in README.md and wiki

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
