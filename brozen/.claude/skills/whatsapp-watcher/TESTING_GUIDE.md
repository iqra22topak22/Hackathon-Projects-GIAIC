# WhatsApp Watcher - Testing & Setup Guide

**Quick Start:** Follow these steps to set up and test the WhatsApp Watcher skill.

---

## 1. Installation

### Install Python Dependencies

```bash
cd D:\shn\AI_Employee_Vault
pip install -r requirements.txt
```

### Install Playwright Browsers

```bash
playwright install chromium
```

This downloads Chromium browser (~150MB) for automation.

---

## 2. First-Time Setup

### Step 1: Verify .env Configuration

Make sure these lines exist in `.env`:

```ini
WHATSAPP_WATCH_ENABLED=true
WHATSAPP_SESSION_PATH=D:\shn\AI_Employee_Vault\whatsapp_session
WHATSAPP_CHECK_INTERVAL=60
WHATSAPP_KEYWORDS=urgent,invoice,payment,help,pricing,asap,refund
WHATSAPP_HEADLESS_FIRST_RUN=false
```

### Step 2: Run First Authentication

```bash
python whatsapp_watcher.py
```

**What happens:**
1. Browser window opens automatically
2. WhatsApp Web QR code appears
3. **Scan QR code with your phone:**
   - **Android:** WhatsApp → Settings → Linked Devices → Link a Device
   - **iPhone:** WhatsApp → Settings → Linked Devices → Link a Device
4. After successful scan, browser shows chat list
5. Session is saved to `whatsapp_session/` folder
6. Watcher starts monitoring

### Step 3: Test Keyword Detection

1. Keep the watcher running
2. Send yourself a WhatsApp message with a keyword:
   - Example: "This is **urgent**"
   - Or: "Check the **invoice** I sent"
3. Wait 60 seconds (check interval)
4. Check `Needs_Action/` folder for new file

### Step 4: Verify File Creation

Expected file: `Needs_Action/whatsapp_20260323_155813.md`

Content format:
```markdown
---
type: whatsapp
from: Your Name
time: 2026-03-23T15:58:13
keywords: [urgent]
priority: high
status: pending
---
## Message Content
This is urgent

## Suggested Actions
- [ ] Reply
- [ ] Forward
- [ ] Archive
- [ ] Flag for human
```

---

## 3. Testing Sensitive Keywords

### Test Financial Keywords

Send a message with: `invoice`, `payment`, or `refund`

**Expected Result:**
- File created in `Needs_Action/whatsapp_*.md`
- **Also** file created in `Pending_Approval/whatsapp_*_sensitive.md`

Example sensitive file:
```markdown
---
type: whatsapp_sensitive
from: Contact Name
time: 2026-03-23T16:00:00
sensitive_keywords: [invoice, payment]
priority: high
status: requires_approval
---
## ⚠️ Sensitive Message Detected

**Keywords Found:** invoice, payment

## Message Content
Please check the invoice and process payment

## Required Actions
- [ ] Review for financial implications
- [ ] Forward to finance team
- [ ] Get approval before responding
- [ ] Document decision
```

---

## 4. Testing Dry-Run Mode

Test without creating files:

```bash
python whatsapp_watcher.py --dry-run
```

**Expected:**
- Logs show "Would create file: whatsapp_*.md"
- No actual files created
- Good for testing keyword detection safely

---

## 5. Testing Single Run Mode

Process once and exit:

```bash
python whatsapp_watcher.py --single
```

**Use case:** Testing without continuous monitoring

---

## 6. PM2 Service Setup

### Install PM2

```bash
npm install -g pm2
```

### Start WhatsApp Watcher as Service

```bash
cd D:\shn\AI_Employee_Vault
pm2 start ecosystem.config.js
```

### View Logs

```bash
pm2 logs whatsapp-agent
```

### Stop Service

```bash
pm2 stop whatsapp-agent
```

### Restart Service

```bash
pm2 restart whatsapp-agent
```

### Auto-Start on Windows Boot

```bash
pm2 startup
pm2 save
```

---

## 7. Troubleshooting

### Problem: QR Code Not Showing

**Symptoms:** Browser opens but blank page or error

**Solutions:**
1. Close browser and try again
2. Delete session and re-authenticate:
   ```bash
   rmdir /s whatsapp_session
   python whatsapp_watcher.py
   ```
3. Check if WhatsApp Web works in regular Chrome first
4. Ensure phone has internet connection

### Problem: "Session Expired"

**Symptoms:** Constant QR code loops

**Solutions:**
1. Clear session folder:
   ```bash
   rmdir /s whatsapp_session
   ```
2. Re-authenticate:
   ```bash
   python whatsapp_watcher.py
   ```
3. Check WhatsApp → Linked Devices (max 4 devices allowed)
4. Remove old linked devices from phone

### Problem: Messages Not Detected

**Symptoms:** Unread messages exist but no files created

**Solutions:**
1. Verify keywords match (case-insensitive):
   ```bash
   # Check .env
   WHATSAPP_KEYWORDS=urgent,invoice,payment,help,pricing,asap,refund
   ```
2. Check logs for errors:
   ```bash
   type Logs\whatsapp_watcher_*.log
   ```
3. Increase check interval to 120 seconds
4. Ensure WhatsApp Web is not in a chat view (should be on chat list)

### Problem: Browser Crashes

**Symptoms:** Chromium crashes on startup

**Solutions:**
1. Close all Chrome/Chromium instances
2. Update Playwright:
   ```bash
   pip install --upgrade playwright
   playwright install chromium
   ```
3. Try running with `--headless` flag (not recommended for first run)
4. Check Windows Event Viewer for crash details

### Problem: Detection Too Slow

**Symptoms:** Messages detected after long delay

**Solutions:**
1. Reduce `WHATSAPP_CHECK_INTERVAL` to 30 seconds (higher detection risk)
2. Ensure good internet connection
3. Check if browser is running in background

### Problem: WhatsApp Detects Automation

**Symptoms:** "Something went wrong" errors or account warnings

**Solutions:**
1. Increase random sleep duration in code
2. Increase check interval to 120+ seconds
3. Use non-headless mode
4. Consider using official WhatsApp Business API for production

---

## 8. Integration Testing

### Test with process_tasks.py

After WhatsApp watcher creates files:

```bash
python process_tasks.py --single
```

**Expected:**
1. Plan created in `Plans/`
2. WhatsApp file moved to `Done/`
3. Dashboard.md updated

### Test with Gmail Watcher

Both watchers can run simultaneously:

```bash
# Terminal 1
python gmail_watcher.py

# Terminal 2
python whatsapp_watcher.py
```

**Note:** Each creates files in `Needs_Action/` which are processed by `process_tasks.py`

---

## 9. Security Checklist

- [ ] `whatsapp_session/` folder is in `.gitignore`
- [ ] `.env` file is not committed to git
- [ ] Session folder has restricted permissions
- [ ] Logs don't contain sensitive message content
- [ ] Running on trusted machine only

---

## 10. Performance Tuning

### Recommended Settings by Use Case

| Use Case | Check Interval | Headless | Keywords |
|----------|---------------|----------|----------|
| Personal (safe) | 120s | false | 5-7 |
| Business (responsive) | 60s | false | 7-10 |
| Testing | 30s | false | all |
| Production (risky) | 300s | true | critical only |

### Memory Optimization

If PM2 shows high memory usage:

```javascript
// In ecosystem.config.js
max_memory_restart: '300M'  // Reduce from 500M
```

---

## 11. Custom Keyword Configuration

### Add Custom Keywords

Edit `.env`:

```ini
WHATSAPP_KEYWORDS=urgent,invoice,payment,help,pricing,asap,refund,deadline,tomorrow,meeting
```

### Category-Based Keywords (Advanced)

Edit `whatsapp_watcher.py`:

```python
KEYWORD_CATEGORIES = {
    'urgent': ['urgent', 'asap', 'emergency', 'immediately', 'deadline'],
    'financial': ['invoice', 'payment', 'refund', 'pricing', 'bill', 'budget'],
    'support': ['help', 'issue', 'problem', 'broken', 'error'],
    'sales': ['pricing', 'quote', 'proposal', 'demo', 'client']
}
```

---

## 12. Log Analysis

### View Today's Logs

```bash
type Logs\whatsapp_watcher_%date:~-4,4%%date:~-7,2%%date:~-10,2%.log
```

### Search for Keywords in Logs

```bash
findstr /i "keyword" Logs\whatsapp_watcher_*.log
```

### Check Error Count

```bash
findstr /c:"ERROR" Logs\whatsapp_watcher_*.log | find /c /v ""
```

---

## 13. Success Criteria

**Watcher is working correctly if:**

- [ ] First-time QR scan completes successfully
- [ ] Session persists after closing browser
- [ ] Keyword messages create files in `Needs_Action/`
- [ ] Sensitive keywords create files in `Pending_Approval/`
- [ ] Dry-run mode doesn't create files
- [ ] Logs show successful checks every N seconds
- [ ] PM2 service restarts on crash

---

## 14. Next Steps

After successful testing:

1. **Add to daily workflow:**
   - Start watcher in background with PM2
   - Check `Needs_Action/` folder regularly
   - Run `process_tasks.py` periodically

2. **Customize keywords:**
   - Add domain-specific keywords
   - Adjust sensitivity based on false positives

3. **Monitor performance:**
   - Check logs weekly
   - Adjust check interval based on needs
   - Review `Pending_Approval/` files regularly

4. **Consider production deployment:**
   - Use dedicated WhatsApp Business account
   - Implement rate limiting
   - Add alerting for critical keywords

---

## Quick Reference Commands

```bash
# First-time setup
pip install -r requirements.txt
playwright install chromium

# Run watcher
python whatsapp_watcher.py

# Test without creating files
python whatsapp_watcher.py --dry-run

# Process once and exit
python whatsapp_watcher.py --single

# PM2 commands
pm2 start ecosystem.config.js
pm2 logs whatsapp-agent
pm2 stop whatsapp-agent
pm2 restart whatsapp-agent

# Clear session (re-authenticate)
rmdir /s whatsapp_session
```

---

**⚠️ Reminder:** Using automated tools with WhatsApp Web may violate Terms of Service. Use responsibly and at your own risk. For production use, consider the official WhatsApp Business API.
