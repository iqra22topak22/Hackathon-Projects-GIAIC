# Cron Scheduler Setup Guide

**Purpose**: Automate `process_tasks.py` to run every 5 minutes  
**Created**: 2026-03-29  
**Platform**: Linux/macOS (WSL on Windows)

---

## Quick Setup (One Command)

```bash
# Add to crontab automatically
(crontab -l 2>/dev/null | grep -v "scheduler.sh"; echo "*/5 * * * * cd /d/shn/AI_Employee_Vault && /bin/bash /d/shn/AI_Employee_Vault/scheduler.sh") | crontab -
```

---

## Manual Setup Steps

### Step 1: Make Script Executable

```bash
chmod +x /d/shn/AI_Employee_Vault/scheduler.sh
```

### Step 2: Open Crontab Editor

```bash
crontab -e
```

### Step 3: Add Cron Line

Add this line at the bottom of the file:

```bash
*/5 * * * * cd /d/shn/AI_Employee_Vault && /bin/bash scheduler.sh
```

### Step 4: Save and Exit

- **nano**: `Ctrl+O`, `Enter`, `Ctrl+X`
- **vim**: `:wq` then `Enter`
- **vi**: `:wq` then `Enter`

### Step 5: Verify Cron Job

```bash
# List all cron jobs
crontab -l

# Check if scheduler.sh is listed
crontab -l | grep scheduler
```

---

## Cron Schedule Options

| Schedule | Cron Expression | Description |
|----------|----------------|-------------|
| Every 5 min | `*/5 * * * *` | **Recommended** - Fast response |
| Every 10 min | `*/10 * * * *` | Balanced |
| Every 15 min | `*/15 * * * *` | Light load |
| Every 30 min | `*/30 * * * *` | Minimal resources |
| Every hour | `0 * * * *` | Very light |
| Business hours | `*/5 9-18 * * 1-5` | Mon-Fri, 9AM-6PM |

---

## Verify It's Working

### 1. Check Log File

```bash
# View recent logs
tail -f /d/shn/AI_Employee_Vault/Logs/scheduler.log

# View all logs
cat /d/shn/AI_Employee_Vault/Logs/scheduler.log
```

### 2. Check Cron Service Status

```bash
# Check if cron is running
systemctl status cron          # Ubuntu/Debian
sudo service cron status       # Alternative

# View cron logs
grep CRON /var/log/syslog      # Ubuntu/Debian
tail -f /var/log/cron          # RHEL/CentOS
```

### 3. Test Manually

```bash
# Run scheduler manually to test
/d/shn/AI_Employee_Vault/scheduler.sh

# Check if it processed files
ls -la /d/shn/AI_Employee_Vault/Done/
```

---

## Troubleshooting

### Issue: Cron job not running

**Solution 1**: Check cron service
```bash
sudo systemctl start cron
sudo systemctl enable cron
```

**Solution 2**: Check script permissions
```bash
chmod +x /d/shn/AI_Employee_Vault/scheduler.sh
```

**Solution 3**: Check cron logs
```bash
grep CRON /var/log/syslog | tail -20
```

### Issue: Python not found

**Solution**: Use full path to Python
```bash
# Find Python path
which python3
# Output: /usr/bin/python3

# Update crontab with full path
*/5 * * * * cd /d/shn/AI_Employee_Vault && /usr/bin/python3 process_tasks.py
```

### Issue: Environment variables not loaded

**Solution**: Source .env file in script
```bash
# Add to scheduler.sh before running python
set -a
source .env
set +a
```

### Issue: Permission denied

**Solution**: Ensure user has execute permissions
```bash
chmod 755 /d/shn/AI_Employee_Vault/scheduler.sh
```

---

## Windows Task Scheduler Alternative

If you're on **native Windows** (not WSL), use Task Scheduler:

### Option 1: Using PowerShell

```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute "C:\Python39\python.exe" `
    -Argument "D:\shn\AI_Employee_Vault\process_tasks.py" `
    -WorkingDirectory "D:\shn\AI_Employee_Vault"

$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) `
    -RepetitionInterval (New-TimeSpan -Minutes 5)

Register-ScheduledTask -TaskName "AI_Employee_Processor" `
    -Action $action -Trigger $trigger -User "YourUsername"
```

### Option 2: Using schtasks Command

```cmd
schtasks /create /tn "AI_Employee_Processor" `
    /tr "python D:\shn\AI_Employee_Vault\process_tasks.py" `
    /sc minute /mo 5 `
    /sd 03/29/2026 /st 00:00 `
    /ru "YourUsername" `
    /rp "YourPassword"
```

### Option 3: GUI Method

1. Press `Win+R`, type `taskschd.msc`, press Enter
2. Click **Create Basic Task** (right panel)
3. Name: `AI Employee Processor`
4. Trigger: **Daily**
5. Advanced: Check **Repeat task every** → `5 minutes`
6. Action: **Start a program**
   - Program: `python.exe` (full path)
   - Arguments: `process_tasks.py`
   - Start in: `D:\shn\AI_Employee_Vault`
7. Finish

---

## PM2 Alternative (Recommended for Production)

For more reliable scheduling, use **PM2**:

### Install PM2

```bash
npm install -g pm2
```

### Create PM2 Schedule Config

```bash
# Create ecosystem.config.js (already exists in your vault)
```

### Start with PM2

```bash
# Start with cron-like schedule
pm2 start process_tasks.py --name "task-processor" --interpreter python3

# Or use pm2-schedule module
pm2 install pm2-schedule
pm2-schedule start process_tasks.py --cron "*/5 * * * *"
```

### PM2 Commands

```bash
# View status
pm2 status

# View logs
pm2 logs task-processor

# Restart
pm2 restart task-processor

# Stop
pm2 stop task-processor

# Auto-start on boot
pm2 startup
pm2 save
```

---

## Best Practices

### 1. Log Rotation

Prevent logs from growing too large:

```bash
# Add to crontab (rotate logs daily)
0 0 * * * find /d/shn/AI_Employee_Vault/Logs -name "*.log" -mtime +7 -delete
```

### 2. Error Notifications

Get email on errors (if mail configured):

```bash
# Add to crontab
MAILTO="your-email@example.com"
*/5 * * * * cd /d/shn/AI_Employee_Vault && /bin/bash scheduler.sh
```

### 3. Overlap Prevention

Prevent multiple instances running simultaneously:

```bash
# Add to scheduler.sh (before main logic)
LOCKFILE="/tmp/task_processor.lock"

if [ -f "$LOCKFILE" ]; then
    echo "Another instance is running. Exiting."
    exit 1
fi

touch "$LOCKFILE"
trap "rm -f $LOCKFILE" EXIT
```

### 4. Health Check

Monitor if scheduler is running:

```bash
# Check last run time
tail -1 /d/shn/AI_Employee_Vault/Logs/scheduler.log

# Should be within last 5 minutes
```

---

## Environment Variables

Ensure these are set in `.env`:

```bash
# Vault path
VAULT_PATH=/d/shn/AI_Employee_Vault

# Processing settings
DRY_RUN=false
LOG_LEVEL=INFO
MAX_ITERATIONS=8

# MCP settings
MCP_EMAIL_URL=http://localhost:3001
```

---

## File Locations

| File | Purpose |
|------|---------|
| `scheduler.sh` | Main scheduler script |
| `crontab.example` | Example crontab entries |
| `Logs/scheduler.log` | Scheduler execution logs |
| `Logs/silver_processor_*.log` | Task processor logs |

---

## Quick Reference Commands

```bash
# Add to crontab
crontab -e

# View crontab
crontab -l

# Remove all cron jobs
crontab -r

# Test scheduler manually
./scheduler.sh

# View logs
tail -f Logs/scheduler.log

# Check cron service
systemctl status cron

# Restart cron
sudo systemctl restart cron
```

---

## Summary

✅ **Files Created**:
- `scheduler.sh` - Main scheduler script
- `crontab.example` - Cron configuration examples
- `CRON_SETUP_GUIDE.md` - This guide

✅ **Next Steps**:
1. Make script executable: `chmod +x scheduler.sh`
2. Add to crontab: `crontab -e`
3. Add line: `*/5 * * * * cd /d/shn/AI_Employee_Vault && /bin/bash scheduler.sh`
4. Verify: `crontab -l`
5. Check logs after 5 minutes: `tail -f Logs/scheduler.log`

---

*Created for AI Employee Vault - Silver Tier Automation*
