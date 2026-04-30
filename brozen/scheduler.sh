#!/bin/bash
# =============================================================================
# AI Employee Vault - Task Scheduler Script
# =============================================================================
# Purpose: Run process_tasks.py every 5 minutes via cron job
# Usage: Add to crontab or run manually
# 
# Cron Schedule: Every 5 minutes
# Log File: Logs/scheduler.log
# =============================================================================

# Vault directory path (update if needed)
VAULT_PATH="/d/shn/AI_Employee_Vault"

# Change to vault directory
cd "$VAULT_PATH" || exit 1

# Log file path
LOG_FILE="$VAULT_PATH/Logs/scheduler.log"

# Create Logs directory if it doesn't exist
mkdir -p "$VAULT_PATH/Logs"

# Timestamp for logging
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

# Log function
log_message() {
    echo "[$TIMESTAMP] $1" >> "$LOG_FILE"
}

# Start processing
log_message "🔄 Starting task processor..."

# Run process_tasks.py
# Use python3 or python depending on your system
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    PYTHON_CMD="python"
fi

# Execute the processor
$PYTHON_CMD "$VAULT_PATH/process_tasks.py" >> "$LOG_FILE" 2>&1

# Check exit status
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    log_message "✅ Task processor completed successfully"
else
    log_message "❌ Task processor failed with exit code: $EXIT_CODE"
fi

log_message "📋 ----------------------------------------"

# Exit with same code as processor
exit $EXIT_CODE
