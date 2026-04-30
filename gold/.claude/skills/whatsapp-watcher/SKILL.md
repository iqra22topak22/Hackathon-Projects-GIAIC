# WhatsApp Message Watcher Skill

**Tier:** Silver  
**Status:** Active  
**Last Updated:** 2026-03-23

---

## ⚠️ WARNING: Terms of Service Risk

> **IMPORTANT:** Using automated tools with WhatsApp Web may violate WhatsApp's Terms of Service. This could result in:
> - Temporary account suspension
> - Permanent account ban
> - Loss of access to WhatsApp services
>
> **Use at your own risk.** Consider using the official WhatsApp Business API for production use cases.

---

## Overview

This skill monitors WhatsApp Web for new messages and automatically creates action items in your AI Employee Vault when keywords are detected.

### Features

- **Persistent Session:** Remembers your WhatsApp login across restarts
- **Keyword Detection:** Automatically flags messages containing important keywords
- **Dual Filing:** Creates files in both `Needs_Action/` and `Pending_Approval/` for sensitive topics
- **Dry-Run Mode:** Test without creating files
- **Configurable Intervals:** Adjust check frequency via `.env`

---

## Setup Instructions

### 1. Install Dependencies

```bash
pip install playwright
playwright install chromium
```

### 2. Configure Environment Variables

Add these lines to your `.env` file:

```ini
# WhatsApp Watcher Settings
WHATSAPP_WATCH_ENABLED=true
WHATSAPP_SESSION_PATH=D:\shn\AI_Employee_Vault\whatsapp_session
WHATSAPP_CHECK_INTERVAL=60
WHATSAPP_HEADLESS_FIRST_RUN=false
WHATSAPP_KEYWORDS=urgent,invoice,payment,help,pricing,asap,refund
```

### 3. First-Time Authentication

1. Run the watcher for the first time:
   ```bash
   python whatsapp_watcher.py
   ```

2. A browser window will open showing WhatsApp Web QR code

3. Open WhatsApp on your phone:
   - **Android:** Settings → Linked Devices → Link a Device
   - **iPhone:** Settings → Linked Devices → Link a Device

4. Scan the QR code with your phone

5. Wait for the session to save (you'll see "Session saved" in logs)

6. The browser will close automatically after successful authentication

### 4. Subsequent Runs

After first authentication, just run:

```bash
python whatsapp_watcher.py
```

The session will be restored automatically - no QR scan needed!

---

## Usage

### Basic Commands

| Command | Description |
|---------|-------------|
| `python whatsapp_watcher.py` | Start WhatsApp watcher |
| `python whatsapp_watcher.py --dry-run` | Test mode (no files created) |
| `python whatsapp_watcher.py --single` | Process once and exit |
| `pm2 start whatsapp_watcher.py --name whatsapp-agent` | Run as background service |

### Command Line Options

```
--dry-run, -n      Dry run mode (log only, no file creation)
--single, -1       Single run mode (process once and exit)
--vault-path PATH  Custom vault path override
--headless         Run browser in headless mode
```

---

## How It Works

### Message Detection Flow

```
1. Browser launches with persistent session
2. Connects to WhatsApp Web
3. Scans for unread chats (aria-label contains "unread")
4. Opens each unread chat
5. Extracts message text
6. Checks against keywords list
7. Creates markdown files for matches
8. Marks message as read
9. Returns to chat list
10. Repeats every N seconds
```

### Keyword Matching

**Default Keywords:**
- `urgent`
- `invoice`
- `payment`
- `help`
- `pricing`
- `asap`
- `refund`

**Custom Keywords:**
Edit `WHATSAPP_KEYWORDS` in `.env` (comma-separated)

### File Creation Logic

| Condition | Destination | Priority |
|-----------|-------------|----------|
| Keyword match (general) | `Needs_Action/whatsapp_[timestamp].md` | Medium |
| Sensitive keyword (invoice/payment/refund) | `Needs_Action/whatsapp_[timestamp].md` + `Pending_Approval/whatsapp_[timestamp].md` | High |

---

## Output File Format

### Needs_Action File

```markdown
---
type: whatsapp
from: [sender name/number]
time: [isoformat]
message: [full text]
priority: high if keyword else medium
status: pending
---
## Message Content
[full message text]

## Suggested Actions
- [ ] Reply
- [ ] Forward
- [ ] Archive
- [ ] Flag for human
```

### Pending_Approval File (Sensitive Keywords)

```markdown
---
type: whatsapp_sensitive
from: [sender name/number]
time: [isoformat]
sensitive_keywords: [invoice, payment]
priority: high
status: requires_approval
---
## ⚠️ Sensitive Message Detected

**Keywords Found:** invoice, payment

## Message Content
[full message text]

## Required Actions
- [ ] Review for financial implications
- [ ] Forward to finance team
- [ ] Get approval before responding
- [ ] Document decision

## Warning
This message contains sensitive keywords related to financial transactions.
Ensure proper approval before taking any action.
```

---

## Integration with process_tasks.py

The WhatsApp watcher creates files in `Needs_Action/` folder, which are automatically picked up by `process_tasks.py`:

```bash
# Run processor to handle WhatsApp messages
python process_tasks.py --single
```

This will:
1. Create a plan in `Plans/`
2. Move the WhatsApp file to `Done/`
3. Update the Dashboard

---

## Troubleshooting

### QR Code Not Showing

**Problem:** Browser opens but no QR code appears

**Solutions:**
1. Delete the session folder and re-authenticate:
   ```bash
   rmdir /s whatsapp_session
   python whatsapp_watcher.py
   ```

2. Ensure WhatsApp Web works in regular browser first

3. Check if WhatsApp is logged in on too many devices (max 4 linked devices)

### Messages Not Detected

**Problem:** Unread messages exist but no files created

**Solutions:**
1. Check if keywords match (case-insensitive)
2. Verify `WHATSAPP_WATCH_ENABLED=true` in `.env`
3. Increase `WHATSAPP_CHECK_INTERVAL` to 120 seconds
4. Check logs for errors: `Logs/watcher_YYYY-MM-DD.log`

### Session Expired

**Problem:** "Session invalid" or constant QR code loops

**Solutions:**
1. Clear session and re-authenticate:
   ```bash
   rmdir /s whatsapp_session
   python whatsapp_watcher.py
   ```

2. Check if phone has internet connection

3. Re-link WhatsApp Web from phone settings

### Browser Crashes

**Problem:** Chromium crashes on startup

**Solutions:**
1. Close all Chrome/Chromium instances
2. Update Playwright:
   ```bash
   pip install --upgrade playwright
   playwright install chromium
   ```

3. Try running with `--headless` flag

### Detection Issues

**Problem:** Unread chats not being detected

**Solutions:**
1. WhatsApp may have changed their UI selectors
2. Check browser console for JavaScript errors
3. Verify chat list is loaded (not in a chat view)
4. Increase initial load timeout in code

---

## Security Best Practices

### Session Protection

```ini
# .gitignore - DO NOT COMMIT THESE
whatsapp_session/
*.log
.env
```

**Never share or commit:**
- `whatsapp_session/` folder (contains authentication tokens)
- `.env` file (contains paths and settings)
- Log files (may contain message content)

### Access Control

- Run watcher on trusted machines only
- Use dedicated WhatsApp account if possible
- Regularly review `Pending_Approval/` files
- Enable notifications for high-priority messages

---

## PM2 Service Configuration

### Start as Background Service

```bash
# Install PM2 globally
npm install -g pm2

# Start WhatsApp watcher
pm2 start whatsapp_watcher.py --name whatsapp-agent --interpreter python

# View logs
pm2 logs whatsapp-agent

# Stop service
pm2 stop whatsapp-agent

# Restart service
pm2 restart whatsapp-agent

# Auto-start on system boot
pm2 startup
pm2 save
```

### PM2 Config File (Optional)

Create `ecosystem.config.js`:

```javascript
module.exports = {
  apps: [{
    name: 'whatsapp-agent',
    script: 'whatsapp_watcher.py',
    interpreter: 'python',
    cwd: 'D:\\shn\\AI_Employee_Vault',
    env: {
      PYTHONUNBUFFERED: '1'
    },
    error_file: './Logs/pm2_whatsapp.err.log',
    out_file: './Logs/pm2_whatsapp.out.log',
    log_date_format: 'YYYY-MM-DD HH:mm:ss'
  }]
};
```

Start with:
```bash
pm2 start ecosystem.config.js
```

---

## Advanced Configuration

### Custom Keywords by Category

```python
# Add to whatsapp_watcher.py for advanced filtering
KEYWORD_CATEGORIES = {
    'urgent': ['urgent', 'asap', 'emergency', 'immediately'],
    'financial': ['invoice', 'payment', 'refund', 'pricing', 'bill'],
    'support': ['help', 'issue', 'problem', 'broken'],
    'sales': ['pricing', 'quote', 'proposal', 'demo']
}
```

### Auto-Reply Stub (Future Enhancement)

```python
def send_reply(self, chat_id: str, message: str) -> bool:
    """
    Send a reply to a WhatsApp chat.
    
    WARNING: Use sparingly to avoid detection and ToS violations.
    Recommended for automated acknowledgments only.
    """
    try:
        # Navigate to chat
        # Find message input
        # Type and send
        # Log action
        pass
    except Exception as e:
        self.logger.error(f"Reply failed: {e}")
        return False
```

---

## Performance Considerations

| Setting | Recommended | Impact |
|---------|-------------|--------|
| `WHATSAPP_CHECK_INTERVAL` | 60-120 seconds | Lower = more responsive, higher detection risk |
| `WHATSAPP_HEADLESS_FIRST_RUN` | false | Headless may trigger anti-bot detection |
| Random sleep between actions | 2-5 seconds | Prevents detection as automation |

---

## Testing Checklist

- [ ] First-time QR scan successful
- [ ] Session persists after closing browser
- [ ] Keyword detection works (test with "urgent")
- [ ] File created in `Needs_Action/`
- [ ] Sensitive keywords create `Pending_Approval/` file
- [ ] Dry-run mode doesn't create files
- [ ] PM2 service starts automatically
- [ ] Logs are being written

---

## Related Skills

- **Gmail Watcher:** Monitor Gmail for important emails
- **File System Watcher:** Monitor Inbox folder for dropped files
- **Task Processor:** Move files through workflow states

---

## License & Disclaimer

This skill is provided as-is for educational and personal productivity purposes. 

**You are responsible for:**
- Compliance with WhatsApp Terms of Service
- Proper handling of message content and privacy
- Obtaining consent for message monitoring
- Any consequences of automated WhatsApp interactions

**Not recommended for:**
- Production business use (use WhatsApp Business API instead)
- High-volume messaging
- Unsolicited automated responses
