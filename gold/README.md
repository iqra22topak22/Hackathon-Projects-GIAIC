# AI Employee Vault

**Silver Tier Hackathon Project**

Automated task processing system that monitors multiple sources (File System, Gmail, WhatsApp) and creates actionable items in your Obsidian vault.

---

## 📁 Project Structure

```
AI_Employee_Vault/
├── Inbox/              # Drop files here for processing
├── Needs_Action/       # New tasks appear here
├── Plans/              # Generated action plans
├── Done/               # Completed tasks
├── Pending_Approval/   # Sensitive items requiring approval
├── Approved/           # Approved items
├── Rejected/           # Rejected items
├── Logs/               # Daily logs
└── .claude/skills/     # AI agent skills
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Environment

Copy `.env.example` to `.env` and configure:

```bash
# Essential settings
VAULT_PATH=D:\shn\AI_Employee_Vault
DRY_RUN=false
LOG_LEVEL=INFO
```

### 3. Start Monitoring

```bash
# File watcher (always on)
python watcher.py

# Gmail watcher (Silver tier)
python gmail_watcher.py

# WhatsApp watcher (Silver tier)
python whatsapp_watcher.py
```

---

## 📋 Command Reference

### File System Watcher Commands

| Command | Description | Use Case |
|---------|-------------|----------|
| `python watcher.py` | Start continuous file monitoring | Monitor Inbox folder for new files |
| `python watcher.py --dry-run` | Test mode (no files modified) | Safe testing without changes |
| `python watcher.py -n` | Short form for --dry-run | Quick test mode |
| `python watcher.py --vault-path <path>` | Custom vault path | Override default location |

**What it does:** Watches `Inbox/` folder → copies new files to `Needs_Action/` with metadata

---

### Gmail Watcher Commands

| Command | Description | Use Case |
|---------|-------------|----------|
| `python auth_gmail.py` | Authenticate with Gmail API | First-time setup (QR/OAuth) |
| `python gmail_watcher.py` | Start Gmail monitoring | Check for new emails |
| `python gmail_watcher.py --dry-run` | Test Gmail without creating files | Verify email detection |
| `python gmail_watcher.py --single` | Process once and exit | Single check mode |

**What it does:** Monitors Gmail → creates email files in `Needs_Action/` for important/unread emails

**First Time Setup:**
```bash
python auth_gmail.py
# Browser opens → Sign in with Google → Allow permissions → Done!
```

---

### WhatsApp Watcher Commands

| Command | Description | Use Case |
|---------|-------------|----------|
| `python whatsapp_watcher.py` | Start WhatsApp Web monitoring | Monitor WhatsApp messages |
| `python whatsapp_watcher.py --dry-run` | Test mode (no files created) | Safe keyword testing |
| `python whatsapp_watcher.py -n` | Short form for --dry-run | Quick test mode |
| `python whatsapp_watcher.py --single` | Process once and exit | Single check mode |
| `python whatsapp_watcher.py --headless` | Run browser without UI | Background operation |

**⚠️ Warning:** First run requires QR code scan with WhatsApp phone app

**What it does:** Monitors WhatsApp Web → detects keywords (urgent, invoice, payment, etc.) → creates files in `Needs_Action/` and `Pending_Approval/`

---

### Task Processor Commands

| Command | Description | Use Case |
|---------|-------------|----------|
| `python process_tasks.py` | Process all files in Needs_Action | Move tasks through workflow |
| `python process_tasks.py --single` | Process one file only | Step-by-step processing |
| `python process_tasks.py -1` | Short form for --single | Quick single process |
| `python process_tasks.py --dry-run` | Test mode (no files moved) | Verify before processing |
| `python process_tasks.py --gmail` | Enable Gmail email processing | Process emails with AI analysis |

**What it does:** `Needs_Action/` → Creates plan in `Plans/` → Moves to `Done/`

---

### PM2 Service Commands (Background Processes)

| Command | Description | Use Case |
|---------|-------------|----------|
| `pm2 start watcher.py --name file-agent` | Start file watcher service | Run file monitoring in background |
| `pm2 start gmail_watcher.py --name gmail-agent` | Start Gmail service | Run Gmail monitoring in background |
| `pm2 start whatsapp_watcher.py --name whatsapp-agent` | Start WhatsApp service | Run WhatsApp monitoring in background |
| `pm2 start ecosystem.config.js` | Start all services at once | Launch complete system |
| `pm2 list` | Show all running services | Check service status |
| `pm2 logs <service-name>` | View service logs | Debug issues |
| `pm2 stop <service-name>` | Stop a service | Pause monitoring |
| `pm2 restart <service-name>` | Restart a service | Apply configuration changes |
| `pm2 delete <service-name>` | Remove a service | Clean up |
| `pm2 startup` | Configure auto-start on boot | Persistent services |
| `pm2 save` | Save current service list | Persist configuration |

---

### Playwright Commands (WhatsApp Browser)

| Command | Description | Use Case |
|---------|-------------|----------|
| `playwright install chromium` | Install Chromium browser | Required for WhatsApp watcher |
| `playwright install firefox` | Install Firefox browser | Alternative browser |
| `playwright install webkit` | Install WebKit browser | Safari-like browser |

---

### Utility Commands

| Command | Description | Use Case |
|---------|-------------|----------|
| `pip install -r requirements.txt` | Install all Python dependencies | Initial setup |
| `pip install --upgrade playwright` | Update Playwright | Fix browser issues |
| `pip list` | Show installed packages | Check dependencies |
| `python --version` | Check Python version | Verify installation |
| `rmdir /s whatsapp_session` | Delete WhatsApp session | Re-authenticate WhatsApp |

---

## 🔄 Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                     INPUT SOURCES                           │
├─────────────┬──────────────┬────────────────────────────────┤
│ Inbox/      │ Gmail API    │ WhatsApp Web                   │
│ (File Drop) │ (Emails)     │ (Messages)                     │
└──────┬──────┴──────┬───────┴────────┬───────────────────────┘
       │             │                │
       ▼             ▼                ▼
┌─────────────────────────────────────────────────────────────┐
│                  Needs_Action/                              │
│              (New tasks appear here)                        │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              process_tasks.py                               │
│         (Creates plans, moves to Done)                      │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│   Plans/          Done/          Pending_Approval/          │
│  (Action plans)  (Completed)     (Sensitive items)          │
└─────────────────────────────────────────────────────────────┘
```

---

## 📝 Environment Variables (.env)

### Core Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `VAULT_PATH` | Script directory | Path to vault folder |
| `DRY_RUN` | false | Log only, no changes |
| `LOG_LEVEL` | INFO | DEBUG, INFO, WARNING, ERROR |
| `WATCHER_TIMEOUT` | 1 | File watcher check interval (seconds) |

### Gmail Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `GMAIL_WATCH_ENABLED` | false | Enable Gmail watcher |
| `GMAIL_POLL_INTERVAL` | 60 | Check interval (seconds) |
| `GMAIL_MAX_RESULTS` | 10 | Max emails per poll |
| `GMAIL_QUERY` | is:unread is:important | Gmail search query |
| `GMAIL_PROCESS_ENABLED` | true | Enable email processing |

### WhatsApp Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `WHATSAPP_WATCH_ENABLED` | false | Enable WhatsApp watcher |
| `WHATSAPP_SESSION_PATH` | ./whatsapp_session | Session storage path |
| `WHATSAPP_CHECK_INTERVAL` | 60 | Check interval (seconds) |
| `WHATSAPP_KEYWORDS` | urgent,invoice,payment... | Keywords to detect |
| `WHATSAPP_HEADLESS_FIRST_RUN` | false | Headless mode for first run |

---

## 🎯 Keyword Detection (WhatsApp)

**Default Keywords:**
- `urgent` - High priority tasks
- `invoice` - Financial (creates Pending_Approval file)
- `payment` - Financial (creates Pending_Approval file)
- `help` - Support requests
- `pricing` - Sales inquiries
- `asap` - Urgent tasks
- `refund` - Financial (creates Pending_Approval file)

**Custom Keywords:**
Edit `WHATSAPP_KEYWORDS` in `.env` (comma-separated)

---

## 🔧 Troubleshooting

### Common Issues

| Problem | Solution |
|---------|----------|
| Gmail auth fails | Run `python auth_gmail.py` and re-authenticate |
| WhatsApp QR not showing | Delete `whatsapp_session/` folder and retry |
| Files not detected | Check `Inbox/` folder path in .env |
| Keywords not matching | Verify spelling in `WHATSAPP_KEYWORDS` |
| Browser crashes | Run `playwright install chromium` |
| Session expired | Clear session and re-authenticate |

### Log Files

```bash
# View today's watcher log
type Logs\watcher_YYYY-MM-DD.log

# View today's processor log
type Logs\processor_YYYY-MM-DD.log

# View today's WhatsApp log
type Logs\whatsapp_watcher_YYYY-MM-DD.log

# View PM2 logs
pm2 logs <service-name>
```

---

## 📦 Dependencies

### Bronze Tier (Core)
- `watchdog` - File system monitoring
- `PyYAML` - YAML frontmatter parsing
- `python-dotenv` - Environment variables
- `python-dateutil` - Date/time handling

### Silver Tier (Advanced)
- `google-auth` - Google authentication
- `google-auth-oauthlib` - OAuth2 flow
- `google-api-python-client` - Gmail API
- `playwright` - Browser automation (WhatsApp)

---

## 🔐 Security

### Never Commit These Files

```bash
.env                    # Contains paths and settings
whatsapp_session/       # Authentication tokens
token.json              # Gmail OAuth token
credentials.json        # Gmail API credentials
Logs/*.log              # May contain sensitive data
```

All above are in `.gitignore` by default.

---

## 📊 Tier Features

| Feature | Bronze | Silver |
|---------|--------|--------|
| File System Watcher | ✓ | ✓ |
| Task Processing | ✓ | ✓ |
| Plans Generation | ✓ | ✓ |
| Gmail Watcher | - | ✓ |
| WhatsApp Watcher | - | ✓ |
| Email Analysis | - | ✓ |
| Sensitive Keyword Detection | - | ✓ |
| Pending_Approval Folder | - | ✓ |

---

## 🎓 Usage Examples

### Example 1: Process Dropped File

```bash
# 1. Drop file in Inbox
copy document.pdf Inbox\

# 2. Watcher detects and moves to Needs_Action
# (automatic if watcher.py is running)

# 3. Process the file
python process_tasks.py --single

# 4. Check Done folder
dir Done\
```

### Example 2: Monitor Gmail

```bash
# 1. Authenticate (first time only)
python auth_gmail.py

# 2. Start Gmail watcher
python gmail_watcher.py

# 3. New important emails → Needs_Action/email_*.md
```

### Example 3: Monitor WhatsApp

```bash
# 1. Start WhatsApp watcher
python whatsapp_watcher.py

# 2. Scan QR code with phone

# 3. Send test message with "urgent" keyword

# 4. Check Needs_Action for whatsapp_*.md file
```

### Example 4: Run All Services with PM2

```bash
# Start all watchers as background services
pm2 start ecosystem.config.js

# Check status
pm2 list

# View all logs
pm2 logs
```

---

## 📖 Additional Documentation

- **[Business_Goals.md](./Business_Goals.md)** - Project objectives
- **[Company_Handbook.md](./Company_Handbook.md)** - Guidelines and processes
- **[Dashboard.md](./Dashboard.md)** - Activity overview
- **[.claude/skills/whatsapp-watcher/SKILL.md](./.claude/skills/whatsapp-watcher/SKILL.md)** - WhatsApp skill details
- **[.claude/skills/whatsapp-watcher/TESTING_GUIDE.md](./.claude/skills/whatsapp-watcher/TESTING_GUIDE.md)** - Testing instructions

---

## 🤝 Contributing

1. Create feature branch
2. Make changes
3. Test thoroughly
4. Submit pull request

---

## 📄 License

This project is for educational and personal productivity purposes.

**⚠️ WhatsApp Warning:** Using automated tools with WhatsApp Web may violate WhatsApp's Terms of Service. Use at your own risk. For production use, consider the official WhatsApp Business API.

---

## 📞 Support

For issues or questions:
1. Check logs in `Logs/` folder
2. Review troubleshooting section above
3. Check skill documentation in `.claude/skills/`

---

**Made with ❤️ for Silver Tier Hackathon**
