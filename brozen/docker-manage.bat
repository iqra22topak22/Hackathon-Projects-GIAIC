@echo off
REM =============================================================================
REM AI Employee Vault - Docker Management Script (Windows)
REM =============================================================================
REM Usage: docker-manage.bat [command]
REM
REM Commands:
REM   start       - Start all services
REM   stop        - Stop all services
REM   restart     - Restart all services
REM   rebuild     - Rebuild and restart all services
REM   logs        - View all logs
REM   status      - Check service status
REM   clean       - Stop and remove everything (WARNING: deletes data)
REM   backup      - Backup PostgreSQL database
REM   shell       - Open shell in task-processor
REM =============================================================================

set COMPOSE_CMD=docker compose

if "%1"=="" goto menu
goto %1

:start
    echo ========================================
    echo Starting AI Employee Vault Services...
    echo ========================================
    %COMPOSE_CMD% up -d
    echo.
    echo Services started. Use 'docker-manage.bat status' to check.
    goto end

:stop
    echo ========================================
    echo Stopping AI Employee Vault Services...
    echo ========================================
    %COMPOSE_CMD% down
    echo.
    echo Services stopped.
    goto end

:restart
    echo ========================================
    echo Restarting AI Employee Vault Services...
    echo ========================================
    %COMPOSE_CMD% restart
    echo.
    echo Services restarted.
    goto end

:rebuild
    echo ========================================
    echo Rebuilding AI Employee Vault Services...
    echo ========================================
    %COMPOSE_CMD% up -d --build
    echo.
    echo Services rebuilt and restarted.
    goto end

:logs
    echo ========================================
    echo Viewing Logs (Ctrl+C to exit)...
    echo ========================================
    %COMPOSE_CMD% logs -f
    goto end

:status
    echo ========================================
    echo Service Status
    echo ========================================
    %COMPOSE_CMD% ps
    goto end

:clean
    echo ========================================
    echo WARNING: This will delete all data!
    echo ========================================
    set /p "CONFIRM=Are you sure? (y/N): "
    if /i "%CONFIRM%"=="y" (
        echo Cleaning up...
        %COMPOSE_CMD% down -v
        echo.
        echo All containers and volumes removed.
    ) else (
        echo Operation cancelled.
    )
    goto end

:backup
    echo ========================================
    echo Backing up PostgreSQL Database...
    echo ========================================
    set BACKUP_FILE=postgres_backup_%date:~-4%%date:~-7,2%%date:~-10,2%.sql
    %COMPOSE_CMD% exec postgres pg_dump -U odoo odoo > %BACKUP_FILE%
    echo.
    echo Backup saved to: %BACKUP_FILE%
    goto end

:shell
    echo ========================================
    echo Opening Shell in Task Processor...
    echo ========================================
    %COMPOSE_CMD% exec task-processor sh
    goto end

:menu
    echo ========================================
    echo AI Employee Vault - Docker Management
    echo ========================================
    echo.
    echo Available Commands:
    echo   start       - Start all services
    echo   stop        - Stop all services
    echo   restart     - Restart all services
    echo   rebuild     - Rebuild and restart all services
    echo   logs        - View all logs
    echo   status      - Check service status
    echo   clean       - Stop and remove everything
    echo   backup      - Backup PostgreSQL database
    echo   shell       - Open shell in task-processor
    echo.
    set /p "CHOICE=Enter command: "
    goto %CHOICE%

:end
    echo.
    echo Done.
