# Gmail Watcher Testing Guide

**Tier**: Silver  
**Last Updated**: 2026-03-23

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Ensure credentials.json is in vault root
ls credentials.json

# 3. Run in dry-run mode first
python -m .claude.skills.gmail_watcher.gmail_watcher --dry-run --single

# 4. Check logs
cat Logs/gmail_watcher_*.log
```

---

## Complete Testing Workflow

### Phase 1: Setup Verification

#### Step 1.1: Check Prerequisites

```bash
# Verify credentials.json exists
python -c "import json; json.load(open('credentials.json'))" && echo "✓ credentials.json valid"

# Verify Python version (3.7+)
python --version

# Verify dependencies
pip list | grep -E "google-auth|google-api"
```

**Expected Output:**
```
✓ credentials.json valid
Python 3.9.x or higher
google-auth           2.x.x
google-auth-oauthlib  1.x.x
google-api-python-client 2.x.x
```

#### Step 1.2: Test Authentication (Dry Run)

```bash
python -m .claude.skills.gmail_watcher.gmail_watcher --dry-run --single
```

**Expected Output:**
```
INFO     | Gmail Watcher Starting...
INFO     | ==================================================
INFO     | Vault Path: D:\shn\AI_Employee_Vault
INFO     | Query: is:unread is:important
INFO     | Max Results: 10
INFO     | Dry Run: True
INFO     | Single Run: True
INFO     | ==================================================
INFO     | [DRY RUN] Would authenticate with Gmail API
INFO     | [DRY RUN] Would query: is:unread is:important
INFO     | [DRY RUN] Generated 2 mock email(s)
INFO     | [DRY RUN] Would create email_20260323_143022_mock_001.md
INFO     | [DRY RUN] Would mark mock_001 as read
INFO     | Dry run complete. No changes made.
```

#### Step 1.3: First Real Authentication

```bash
# This will generate token.json
python -m .claude.skills.gmail_watcher.gmail_watcher --single
```

**Process:**
1. Script starts and checks for `token.json`
2. If not found, displays OAuth URL
3. Open URL in browser
4. Sign in with Google account
5. Grant permissions
6. Copy authorization code
7. Paste code in terminal
8. `token.json` is generated

**⚠️ Important:** Never commit `token.json` to Git!

---

### Phase 2: Functional Testing

#### Step 2.1: Send Test Email

1. From a different email account (or same), send an email to your Gmail
2. Subject: `Test: Gmail Watcher Integration`
3. Body:
   ```
   Hi,
   
   This is a test email for the Gmail Watcher skill.
   
   Please confirm receipt.
   
   Best regards,
   Test User
   ```
4. Star the email (mark as important)
5. Leave it unread

#### Step 2.2: Run Gmail Watcher

```bash
# Single poll (check once)
python -m .claude.skills.gmail_watcher.gmail_watcher --single

# Check Needs_Action folder
ls Needs_Action/email_*.md
```

**Expected:** New file like `email_20260323_145530_abc12345.md`

#### Step 2.3: Verify Email File Content

```bash
# View the created file
cat Needs_Action/email_*.md
```

**Expected Content:**
```markdown
---
type: gmail_email
status: new
received: 2026-03-23T14:55:30Z
message_id: <abc12345@gmail.com>
thread_id: 18e5c3f2a1b9d4e7
labels: ["UNREAD", "IMPORTANT", "INBOX"]
priority: high
from_name: Test User
from_email: test@example.com
---

# Email: Test: Gmail Watcher Integration

## Metadata
| Field | Value |
|-------|-------|
| **From** | Test User <test@example.com> |
| **To** | you@example.com |
| **Date** | Mon, 23 Mar 2026 14:55:30 -0700 |
...
```

---

### Phase 3: Process Tasks Testing

#### Step 3.1: Run Process Tasks

```bash
# Process the email file
python process_tasks.py --single
```

**Expected Output:**
```
INFO     | ==================================================
INFO     | AI Employee Vault - Task Processor
INFO     | ==================================================
INFO     | Vault Path: D:\shn\AI_Employee_Vault
INFO     | Needs_Action: D:\shn\AI_Employee_Vault\Needs_Action
INFO     | Dry Run: False
INFO     | Single Run: True
INFO     | ==================================================
INFO     | Found 1 file(s) to process
INFO     | --------------------------------------------------
INFO     | Processing: email_20260323_145530_abc12345.md
INFO     | Created plan: plan_email_20260323_145530_abc12345_20260323_145600.md
INFO     | Moved to Done: email_20260323_145530_abc12345.md → email_20260323_145530_abc12345.md
INFO     | ✓ Completed: email_20260323_145530_abc12345.md
INFO     |
INFO     | ==================================================
INFO     | PROCESSING SUMMARY
INFO     | ==================================================
INFO     | Total files found: 1
INFO     | Successfully processed: 1
INFO     | Failed: 0
INFO     | Files:
INFO     |   ✓ email_20260323_145530_abc12345.md
INFO     | ==================================================
```

#### Step 3.2: Verify Output

```bash
# Check Plans folder
ls Plans/plan_email_*.md

# Check Done folder
ls Done/email_*.md

# Check Logs
cat Logs/processor_*.log
```

---

### Phase 4: Gmail-Specific Processing

#### Step 4.1: Test Claude Analysis

```bash
# Send another test email with questions
# Subject: "Urgent: Meeting Tomorrow?"
# Body: "Can you please confirm the meeting time? ASAP!"

# Run watcher
python -m .claude.skills.gmail_watcher.gmail_watcher --single

# Process with Gmail analysis
python -c "
from process_tasks import *
from pathlib import Path

config = Config()
logger = setup_logging(config)

# Find email files
email_files = list(config.needs_action_path.glob('email_*.md'))
if email_files:
    process_gmail_email(email_files[0], config, logger)
"
```

**Expected:** Email file updated with Claude Analysis section:

```markdown
## Claude Analysis

### Summary
This email from **Test User** with subject "Urgent: Meeting Tomorrow?" **requires urgent attention**. A **reply is required**.

### Questions Detected
- Can you please confirm the meeting time?

### Recommended Actions
1. **Draft Reply** - Create response in Pending_Approval/
2. **Priority: HIGH** - Handle immediately

**Sentiment**: Neutral
```

#### Step 4.2: Test Draft Creation

After processing an email that requires reply:

```bash
# Check Pending_Approval folder
ls Pending_Approval/email_reply_*.md

# View draft
cat Pending_Approval/email_reply_*.md
```

**Expected Draft:**
```markdown
---
type: email_draft
draft_type: reply
original_email: email_20260323_150000_abc12345.md
status: pending_approval
created: 2026-03-23T15:00:30Z
recipient: test@example.com
subject: Re: Urgent: Meeting Tomorrow?
---

# Draft: Reply to Urgent: Meeting Tomorrow?

## Proposed Reply

```
To: test@example.com
Subject: Re: Urgent: Meeting Tomorrow?

Hi Test User,

Thank you for your email regarding "Urgent: Meeting Tomorrow?".

I've received your message and will review it shortly...

Best regards,
AI Employee
```

## Approval
- [ ] **Approve & Send** (Check to send)
- [ ] **Edit & Send** (Modify above, then send manually)
- [ ] **Reject** (Move to Rejected/)
```

---

### Phase 5: Ralph Wiggum Loop Testing

#### Step 5.1: Test Continuous Processing

```bash
# Send 3 test emails
# (Mark all as important, leave unread)

# Run Ralph Wiggum loop
python -c "
from process_tasks import ralph_wiggum_process_loop
ralph_wiggum_process_loop(max_iterations=5)
"
```

**Expected Output:**
```
==================================================
🔄 Ralph Wiggum Process Loop Starting...
==================================================

🔄 Loop 1/5
📧 Found 3 pending email(s)
INFO     | Processing Gmail email: email_20260323_150000_001.md
INFO     | Analysis complete - Reply: True, Forward: False, Urgent: False
INFO     | Updated email_20260323_150000_001.md with analysis
INFO     | Created reply draft: email_reply_20260323_150030.md
INFO     | Created plan: plan_email_...
INFO     | ✓ Completed Gmail email: email_20260323_150000_001.md
...
⏳ Waiting 5s before next iteration...

🔄 Loop 2/5
✅ All emails processed! I'm done!

🎉 Ralph says: Good job!
==================================================
Total emails processed: 3
Total iterations: 2
Drafts created: 1
==================================================
```

---

### Phase 6: PM2 Production Testing

#### Step 6.1: Install PM2

```bash
npm install -g pm2
```

#### Step 6.2: Start Gmail Watcher Service

```bash
# Start as background service
pm2 start watcher.py --name "gmail-watcher" -- --skill gmail

# Or start gmail_watcher directly
pm2 start .claude/skills/gmail-watcher/gmail_watcher.py --name "gmail-watcher" --interpreter python
```

#### Step 6.3: Monitor Service

```bash
# View status
pm2 status

# View logs
pm2 logs gmail-watcher

# View detailed info
pm2 show gmail-watcher
```

#### Step 6.4: Stop/Restart

```bash
# Stop service
pm2 stop gmail-watcher

# Restart service
pm2 restart gmail-watcher

# Delete service
pm2 delete gmail-watcher
```

---

## Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'google'`

**Solution:**
```bash
pip install google-auth google-auth-oauthlib google-api-python-client
```

### Issue: `credentials.json not found`

**Solution:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create/select project
3. Enable Gmail API
4. Create OAuth credentials (Desktop app)
5. Download `credentials.json`
6. Place in vault root: `D:\shn\AI_Employee_Vault\credentials.json`

### Issue: `Token expired`

**Solution:**
```bash
# Delete old token
rm token.json

# Re-authenticate
python -m .claude.skills.gmail_watcher.gmail_watcher --single
```

### Issue: No emails found

**Solution:**
1. Ensure emails are **unread**
2. Ensure emails are marked as **important** (starred)
3. Check query in `.env`: `GMAIL_QUERY=is:unread is:important`
4. Check Gmail labels - ensure emails are in INBOX

### Issue: Emails not being marked as read

**Solution:**
Check Gmail API scopes include `gmail.modify`:
```python
# In gmail_watcher.py, verify SCOPES
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify'  # Required for marking as read
]
```

### Issue: Draft files not created

**Solution:**
1. Check email has questions or action words
2. Verify `analyze_email_for_actions()` detects them
3. Check logs for draft creation errors
4. Ensure `Pending_Approval/` folder exists

---

## Test Email Templates

### Template 1: Simple Reply Required

```
Subject: Quick Question

Hi,

Can you please send me the project status update?

Thanks,
John
```

**Expected Analysis:** Reply required, questions detected

---

### Template 2: Urgent Action Required

```
Subject: URGENT: Budget Approval Needed by EOD

Hi,

This is urgent. Please review and approve the Q2 budget by EOD.

Action required immediately.

Best,
Sarah
```

**Expected Analysis:** Urgent, reply required, create task

---

### Template 3: Forward to Team

```
Subject: FYI: New Company Policy

Hi,

Please see the new policy below and share with your team.

FYI for your information.

Regards,
HR
```

**Expected Analysis:** Forward suggested

---

## Test Checklist

- [ ] `credentials.json` in vault root
- [ ] Dependencies installed
- [ ] Dry-run test passes
- [ ] Authentication generates `token.json`
- [ ] Test email received and file created
- [ ] Email file has correct frontmatter
- [ ] Process tasks creates plan file
- [ ] Email moved to Done folder
- [ ] Claude analysis section added
- [ ] Draft created for reply-required emails
- [ ] Ralph Wiggum loop processes all emails
- [ ] PM2 service runs in background
- [ ] Logs written correctly

---

## Performance Benchmarks

| Metric | Target | Acceptable |
|--------|--------|------------|
| Email fetch time | < 2s | < 5s |
| File creation time | < 500ms | < 1s |
| Analysis time | < 1s | < 3s |
| Total processing per email | < 3s | < 10s |
| Memory usage | < 100MB | < 200MB |

---

## Security Checklist

- [ ] `token.json` in `.gitignore`
- [ ] `credentials.json` not committed
- [ ] API scopes minimized
- [ ] OAuth redirect URI set to `http://localhost`
- [ ] Service account used for production (if applicable)

---

*Gmail Watcher Testing Guide - Silver Tier Hackathon Project*
