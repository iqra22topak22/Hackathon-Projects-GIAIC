# =============================================================================
# AI Employee Vault - Pre-build Hook
# =============================================================================
# This script runs automatically before docker compose build
# Creates .env.docker if it doesn't exist
# =============================================================================

@echo off
if not exist ".env.docker" (
    if exist ".env.docker.example" (
        copy .env.docker.example .env.docker >nul
    ) else (
        echo POSTGRES_DB=odoo > .env.docker
        echo POSTGRES_USER=odoo >> .env.docker
        echo POSTGRES_PASSWORD=odoo_secure_password_123 >> .env.docker
        echo REDIS_PASSWORD=redis_secure_password_456 >> .env.docker
    )
)
