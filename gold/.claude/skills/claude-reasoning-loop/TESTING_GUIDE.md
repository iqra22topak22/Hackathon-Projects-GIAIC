# Silver Tier - Claude Reasoning Loop Integration

## Quick Start

### Prerequisites

1. **Install Claude Code CLI:**
```bash
npm install -g @anthropic-ai/claude-code
```

2. **Authenticate with Claude:**
```bash
claude login
```

3. **Set Environment Variables** (in `.env`):
```env
VAULT_PATH=D:\shn\AI_Employee_Vault
LOG_LEVEL=INFO
CLAUDE_MODEL=claude-sonnet-4-20250514
MAX_ITERATIONS=8
CLAUDE_TIMEOUT=120
```

---

## Testing Commands

### Basic Usage

```bash
# Process all files in Needs_Action/
python process_tasks.py

# Process single file
python process_tasks.py --file Needs_Action\email_demo_request_001.md

# Process one file only (single run mode)
python process_tasks.py --single

# Dry-run mode (test without changes)
python process_tasks.py --dry-run

# Verbose logging (debug mode)
python process_tasks.py --verbose

# Combine flags
python process_tasks.py --single --dry-run --verbose
```

### Advanced Testing

```bash
# Test with specific file
python process_tasks.py --file Needs_Action\whatsapp_customer_query.md

# Test Claude integration only
python -c "from process_tasks import ClaudeReasoningEngine, Config, setup_logging; config = Config(); logger = setup_logging(config); engine = ClaudeReasoningEngine(config, logger); print('Claude OK' if engine else 'Claude FAIL')"

# Check folder structure
python -c "from pathlib import Path; vault = Path('.'); print('Needs_Action:', (vault / 'Needs_Action').exists()); print('Plans:', (vault / 'Plans').exists()); print('Pending_Approval:', (vault / 'Pending_Approval').exists()); print('Done:', (vault / 'Done').exists())"
```

---

## Example Workflow

### 1. Create Test Email

Create file: `Needs_Action/email_test_001.md`

```markdown
---
type: email
from_name: Test Client
from_email: test@example.com
subject: Quick Question
received: 2026-03-25T01:00:00
---

# Email: Quick Question

Hi,

I have a question about your AI Employee system. Can you help?

Thanks,
Test Client
```

### 2. Run Processor

```bash
python process_tasks.py --verbose
```

### 3. Expected Output

```
INFO     | ============================================================
INFO     | 🤖 AI Employee Vault - Task Processor (SILVER TIER)
INFO     | ============================================================
INFO     | 📁 Vault Path: D:\shn\AI_Employee_Vault
INFO     | 📥 Needs_Action: D:\shn\AI_Employee_Vault\Needs_Action
INFO     | 🧪 Dry Run: False
INFO     | 🔢 Single Run: False
INFO     | 🤖 Claude Model: claude-sonnet-4-20250514
INFO     | 🔁 Max Iterations: 8
INFO     | ============================================================
INFO     | 📊 Found 1 file(s) to process
INFO     | --------------------------------------------------
INFO     | 📁 Processing: email_test_001.md
INFO     | ============================================================
INFO     | 🔄 Ralph Wiggum Reasoning Loop Starting
INFO     | 📁 File: email_test_001.md
INFO     | 🔢 Max iterations: 8
INFO     | ============================================================
INFO     | ----------------------------------------------------------
INFO     | 🔁 Iteration 1/8
INFO     | 🧠 Calling Claude Code CLI for analysis...
INFO     | ✓ Claude Code CLI call successful (1234 chars)
INFO     | ✓ Claude analysis parsed successfully
INFO     | 📊 Priority: Medium
INFO     | 📝 File type: Email
INFO     | ✅ Requires approval: True
INFO     | ✓ Created plan: plan_email_test_001_20260325_014500.md
INFO     | ✓ Created approval: approval_email_test_001_20260325_014500.md
INFO     | ✓ Approval created: approval_email_test_001_20260325_014500.md
INFO     | 📊 Progress: 1/7 steps completed
INFO     | ...
```

### 4. Check Output Files

**Plans/ folder:**
```
plan_email_test_001_20260325_014500.md
```

**Pending_Approval/ folder:**
```
approval_email_test_001_20260325_014500.md
```

---

## Troubleshooting

### Claude Code CLI Not Found

**Error:**
```
ERROR    | Claude Code CLI not found. Install with: npm install -g @anthropic-ai/claude-code
```

**Solution:**
```bash
# Install Claude Code CLI
npm install -g @anthropic-ai/claude-code

# Verify installation
claude --version

# Login
claude login
```

---

### Claude Timeout

**Error:**
```
ERROR    | Claude Code CLI timeout after 120s
```

**Solution:**
1. Increase timeout in `.env`:
```env
CLAUDE_TIMEOUT=300
```

2. Check internet connection
3. Verify Claude API status

---

### Loop Stuck / Max Iterations Reached

**Error:**
```
ERROR    | ❌ Max iterations (8) reached
ERROR    | ⚠️  Task requires human intervention
INFO     | ⚠️  Escalation created: escalation_email_xxx.md
```

**Solution:**
1. Check the escalation file in `Pending_Approval/`
2. Review the plan in `Plans/`
3. Complete the task manually
4. Move file to `Done/` when complete

**To increase max iterations:**
```env
MAX_ITERATIONS=12
```

---

### JSON Parse Error

**Error:**
```
ERROR    | Failed to parse Claude JSON response: Expecting value: line 1 column 1
```

**Solution:**
- The system automatically falls back to keyword analysis
- Check logs for details: `Logs/silver_processor_YYYY-MM-DD.log`
- Verify Claude model is working: `claude --model claude-sonnet-4-20250514 --print "test"`

---

### Plan Not Moving to Done

**Issue:** File stays in Needs_Action/

**Reason:**
- Plan checkboxes not all ticked
- Approval pending in Pending_Approval/
- Loop didn't complete successfully

**Solution:**
1. Check plan file for incomplete steps
2. Review approval files
3. Manually move to Done/ when complete

---

### Permission Denied / Folder Creation Failed

**Error:**
```
ERROR    | Failed to create Plans folder: [WinError 5] Access is denied
```

**Solution:**
```bash
# Run as Administrator
# Or fix folder permissions
icacls "D:\shn\AI_Employee_Vault\Plans" /grant Users:F
```

---

## Plan.md Format Reference

```markdown
---
type: plan
source: EMAIL_19d1bb74b65679ab.md
created: 2026-03-25T01:45:00
status: in_progress
priority: high/medium/low
---

# Task Plan: [Short Title]

## Objective
[One sentence objective]

## Current Situation
[Summary of current situation]

## Context
- **File Type**: Email/WhatsApp/LinkedIn/File
- **Sender**: [Sender name]
- **Subject**: [Subject]
- **Priority**: High/Medium/Low

## Steps
- [ ] Step 1
- [ ] Step 2
- [x] Step 3 (completed)

## Approvals Required
- [ ] Action description (Pending_Approval/approval_xxx.md)

## Claude Reasoning
[Detailed Claude thinking about the task]

## Related Files
- Source: `Needs_Action/filename.md`
- Approval: `Pending_Approval/approval_xxx.md`
```

---

## Silver Tier Checklist

- [ ] Claude Code CLI installed and authenticated
- [ ] Environment variables configured
- [ ] Folders exist (Needs_Action, Plans, Pending_Approval, Done)
- [ ] Company_Handbook.md present
- [ ] Business_Goals.md present
- [ ] Test file created and processed successfully
- [ ] Plan.md generated with correct format
- [ ] Approval files created for sensitive actions
- [ ] Ralph Wiggum loop completes (or escalates)
- [ ] Files move to Done/ when complete

---

## Integration with Bronze Tier

The Silver Tier processor is backward compatible:

```bash
# Bronze tier (basic processing, no Claude)
python process_tasks.py  # Works without Claude

# Silver tier (with Claude)
python process_tasks.py  # Auto-detects Claude and uses it
```

---

## Performance Tips

1. **Use `--single` for testing:**
```bash
python process_tasks.py --single --verbose
```

2. **Set appropriate max iterations:**
```env
MAX_ITERATIONS=6  # Lower for simple tasks
```

3. **Enable dry-run for bulk testing:**
```bash
python process_tasks.py --dry-run --verbose
```

4. **Monitor logs:**
```bash
# Tail logs in real-time
Get-Content Logs/silver_processor_*.log -Wait -Tail 50
```

---

## Support

For issues:
1. Check logs: `Logs/silver_processor_YYYY-MM-DD.log`
2. Run with `--verbose` flag
3. Verify Claude authentication: `claude --version`
4. Test with simple file first

---

*Silver Tier Hackathon - Claude Reasoning Loop Integration*
*Last updated: 2026-03-25*
