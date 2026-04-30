@echo off
REM =============================================================================
# AI Employee Vault - Automatic Docker Setup (Gold Tier)
# =============================================================================
# This script automatically sets up and starts all Docker services
# No manual configuration required - uses default passwords
# =============================================================================

echo ========================================
echo AI Employee Vault - Automatic Setup
echo ========================================
echo.

REM Step 1: Check if Docker is running
echo [1/5] Checking Docker...
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)
echo OK - Docker is running
echo.

REM Step 2: Create .env.docker if it doesn't exist
echo [2/5] Configuring environment...
if not exist ".env.docker" (
    if exist ".env.docker.example" (
        copy .env.docker.example .env.docker >nul
        echo Created .env.docker from template
    ) else (
        echo WARNING: .env.docker.example not found
        echo Creating default .env.docker...
        (
            echo POSTGRES_DB=odoo
            echo POSTGRES_USER=odoo
            echo POSTGRES_PASSWORD=odoo_secure_password_123
            echo REDIS_PASSWORD=redis_secure_password_456
            echo DOCKER_ENV=production
            echo ODOO_ADMIN_PASSWORD=admin
        ) > .env.docker
        echo Created .env.docker with defaults
    )
) else (
    echo OK - .env.docker already exists
)
echo.

REM Step 3: Create required directories
echo [3/5] Creating directories...
if not exist "odoo\custom_addons" mkdir "odoo\custom_addons"
if not exist ".docker" mkdir ".docker"
echo OK - Directories ready
echo.

REM Step 4: Build and start services
echo [4/5] Starting Docker services...
echo This may take a few minutes on first run...
echo.
docker compose up -d
if errorlevel 1 (
    echo.
    echo ERROR: Failed to start services. Check logs:
    echo   docker compose logs
    pause
    exit /b 1
)
echo.

REM Step 5: Show status
echo [5/5] Checking service status...
timeout /t 5 /nobreak >nul
echo.
docker compose ps
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Services:
echo   - Odoo:           http://localhost:8069
echo   - MCP Email:      http://localhost:3001
echo   - PostgreSQL:     localhost:5432
echo   - Redis:          localhost:6379
echo.
echo Next Steps:
echo   1. Open http://localhost:8069 in your browser
echo   2. Complete Odoo setup wizard
echo   3. View logs: docker compose logs -f
echo.
pause
