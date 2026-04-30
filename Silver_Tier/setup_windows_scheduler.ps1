# =============================================================================
# AI Employee Vault - Windows Task Scheduler Setup
# =============================================================================
# Purpose: Create scheduled task to run process_tasks.py every 5 minutes
# Usage: Run this script as Administrator
# =============================================================================

# Configuration
$TaskName = "AI_Employee_TaskProcessor"
$TaskPath = "\AI_Employee_Vault\"
$ScriptPath = "D:\shn\AI_Employee_Vault\scheduler.bat"
$WorkingDirectory = "D:\shn\AI_Employee_Vault"
$RunInterval = 5  # Minutes

# Check if running as administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $isAdmin) {
    Write-Host "❌ Error: Please run this script as Administrator" -ForegroundColor Red
    Write-Host "   Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    exit 1
}

Write-Host "🔧 AI Employee Vault - Task Scheduler Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Create task folder if it doesn't exist
try {
    $existingFolder = Get-ScheduledTask -TaskPath $TaskPath -ErrorAction SilentlyContinue
    if (-not $existingFolder) {
        Write-Host "📁 Creating task folder: $TaskPath" -ForegroundColor Yellow
    }
} catch {
    Write-Host "📁 Task folder will be created" -ForegroundColor Yellow
}

# Create scheduled task action
Write-Host "⚙️  Creating task action..." -ForegroundColor Yellow
$Action = New-ScheduledTaskAction -Execute $ScriptPath `
    -WorkingDirectory $WorkingDirectory

# Create scheduled task trigger (every 5 minutes)
Write-Host "⏰ Creating trigger (every $RunInterval minutes)..." -ForegroundColor Yellow
$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) `
    -RepetitionInterval (New-TimeSpan -Minutes $RunInterval) `
    -RepetitionDuration ([TimeSpan]::MaxValue)

# Create task settings
Write-Host "🔧 Configuring settings..." -ForegroundColor Yellow
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1)

# Create task principal (run with highest privileges)
Write-Host "👤 Configuring principal..." -ForegroundColor Yellow
$Principal = New-ScheduledTaskPrincipal `
    -UserId "SYSTEM" `
    -LogonType ServiceAccount `
    -RunLevel Highest

# Register the scheduled task
Write-Host "📝 Registering task: $TaskName" -ForegroundColor Yellow
try {
    Register-ScheduledTask `
        -TaskName $TaskName `
        -TaskPath $TaskPath `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Principal $Principal `
        -Description "AI Employee Vault - Automated task processor. Runs process_tasks.py every $RunInterval minutes." `
        -ErrorAction Stop
    
    Write-Host ""
    Write-Host "✅ Task created successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Task Details:" -ForegroundColor Cyan
    Write-Host "  Name: $TaskName"
    Write-Host "  Path: $TaskPath"
    Write-Host "  Script: $ScriptPath"
    Write-Host "  Interval: Every $RunInterval minutes"
    Write-Host ""
    
    # Start the task
    Write-Host "🚀 Starting task..." -ForegroundColor Yellow
    Start-ScheduledTask -TaskName $TaskName -TaskPath $TaskPath
    
    Write-Host "✅ Task started!" -ForegroundColor Green
    Write-Host ""
    
    # Show task status
    Write-Host "📊 Task Status:" -ForegroundColor Cyan
    Get-ScheduledTask -TaskName $TaskName -TaskPath $TaskPath | 
        Select-Object TaskName, State, LastRunTime, NextRunTime | 
        Format-List
    
} catch {
    Write-Host ""
    Write-Host "❌ Error creating task: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "Troubleshooting:" -ForegroundColor Yellow
    Write-Host "  1. Make sure you're running as Administrator"
    Write-Host "  2. Check if Task Scheduler service is running"
    Write-Host "  3. Verify script path exists: $ScriptPath"
    exit 1
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "Useful Commands:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  # View task status"
Write-Host "  Get-ScheduledTask -TaskName '$TaskName' -TaskPath '$TaskPath'"
Write-Host ""
Write-Host "  # View task history"
Write-Host "  Get-ScheduledTaskInfo -TaskName '$TaskName' -TaskPath '$TaskPath'"
Write-Host ""
Write-Host "  # Run task manually"
Write-Host "  Start-ScheduledTask -TaskName '$TaskName' -TaskPath '$TaskPath'"
Write-Host ""
Write-Host "  # Stop task"
Write-Host "  Stop-ScheduledTask -TaskName '$TaskName' -TaskPath '$TaskPath'"
Write-Host ""
Write-Host "  # Remove task"
Write-Host "  Unregister-ScheduledTask -TaskName '$TaskName' -TaskPath '$TaskPath' -Confirm"
Write-Host ""
Write-Host "  # Open Task Scheduler GUI"
Write-Host "  taskschd.msc"
Write-Host ""
