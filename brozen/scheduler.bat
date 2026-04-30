@echo off
REM =============================================================================
REM AI Employee Vault - Task Scheduler Script (Windows Batch)
REM =============================================================================
REM Purpose: Run process_tasks.py every 5 minutes via Windows Task Scheduler
REM Usage: Schedule via Task Scheduler or run manually
REM =============================================================================

REM Vault directory path - uses environment variable if set, otherwise defaults
if "%VAULT_PATH%"=="" (
    set VAULT_PATH=%~dp0
)

REM Change to vault directory
cd /d "%VAULT_PATH%"

REM Log file path
set LOG_FILE=%VAULT_PATH%\Logs\scheduler.log

REM Create Logs directory if it doesn't exist
if not exist "%VAULT_PATH%\Logs" mkdir "%VAULT_PATH%\Logs"

REM Timestamp for logging
set TIMESTAMP=%date% %time%

REM Log function
echo [%TIMESTAMP%] Starting task processor... >> "%LOG_FILE%"

REM Run process_tasks.py
REM Try python first, then python3
where python >nul 2>nul
if %errorlevel% equ 0 (
    python process_tasks.py >> "%LOG_FILE%" 2>&1
) else (
    where python3 >nul 2>nul
    if %errorlevel% equ 0 (
        python3 process_tasks.py >> "%LOG_FILE%" 2>&1
    ) else (
        echo [%TIMESTAMP%] Python not found! >> "%LOG_FILE%"
        echo Python not found. Please install Python or add to PATH.
        exit /b 1
    )
)

REM Check exit status
if %errorlevel% equ 0 (
    echo [%TIMESTAMP%] Task processor completed successfully >> "%LOG_FILE%"
) else (
    echo [%TIMESTAMP%] Task processor failed with exit code: %errorlevel% >> "%LOG_FILE%"
)

echo [%TIMESTAMP%] ---------------------------------------- >> "%LOG_FILE%"

exit /b %errorlevel%
