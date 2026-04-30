# Docker Setup - AI Employee Vault (Gold Tier)

## Overview

This directory contains Docker configuration for running the AI Employee Vault as a production-ready, containerized system.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Network                           │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌────────────────────┐    │
│  │  Odoo    │───▶│PostgreSQL│    │  MCP Email Server  │    │
│  │  :8069   │    │   :5432  │    │       :3001        │    │
│  └──────────┘    └──────────┘    └────────────────────┘    │
│                            │                               │
│  ┌──────────────────┐     │    ┌────────────────────┐    │
│  │ Task Processor   │─────┘    │      Redis         │    │
│  │ (process_tasks)  │          │      :6379         │    │
│  └──────────────────┘          └────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Prerequisites

- Docker Desktop installed and running
- Docker Compose plugin installed (`docker compose version`)

### 2. Configuration

```bash
# Copy environment template
cp .env.docker.example .env.docker

# Edit with your values
# IMPORTANT: Change default passwords!
nano .env.docker
```

### 3. First-Time Setup

```bash
# Build and start all services
docker compose up -d

# Check service status
docker compose ps

# View logs
docker compose logs -f
```

### 4. Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Odoo | http://localhost:8069 | Setup wizard on first run |
| MCP Email Server | http://localhost:3001 | Internal service |
| PostgreSQL | localhost:5432 | From .env.docker |
| Redis | localhost:6379 | From .env.docker |

## Common Commands

### Start Services
```bash
docker compose up -d
```

### Stop Services
```bash
docker compose down
```

### Rebuild After Code Changes
```bash
docker compose up -d --build
```

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f task-processor
```

### Restart a Service
```bash
docker compose restart mcp-email
```

### Access Shell in Container
```bash
# Task Processor
docker compose exec task-processor sh

# PostgreSQL
docker compose exec postgres psql -U odoo -d odoo

# Redis
docker compose exec redis redis-cli -a <password>
```

### Clean Up (WARNING: Deletes Data)
```bash
# Stop and remove containers, networks
docker compose down

# Also remove volumes (DELETES ALL DATA)
docker compose down -v
```

## Service Details

### PostgreSQL
- **Image:** `postgres:15`
- **Data:** Persisted in `postgres_data` volume
- **Backup:** Use `pg_dump` or volume snapshots

### Odoo
- **Image:** `odoo:17` (Community Edition)
- **Port:** 8069
- **Data:** Persisted in `odoo_data` volume
- **Custom Addons:** Mount to `./odoo/custom_addons`

### MCP Email Server
- **Build:** `.mcp-servers/email-mcp`
- **Port:** 3001
- **Config:** Uses `.mcp-servers/email-mcp/.env`
- **Health Check:** `/health` endpoint

### Task Processor
- **Build:** Root project directory
- **Run:** `process_tasks.py` continuously
- **Config:** Uses root `.env` file
- **Volume:** Mounted for live code updates

### Redis (Optional)
- **Image:** `redis:7-alpine`
- **Port:** 6379 (internal only)
- **Use:** Caching, sessions, future task queue

## Production Deployment

### Security Checklist
- [ ] Change all default passwords in `.env.docker`
- [ ] Remove volume mount for task-processor (rebuild instead)
- [ ] Enable Docker secrets for sensitive data
- [ ] Set up SSL/TLS for Odoo (reverse proxy)
- [ ] Configure firewall rules
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Configure log aggregation
- [ ] Regular backups

### Production docker-compose Overrides

```bash
# Use production env file
docker compose --env-file .env.docker up -d

# Or export before running
export $(cat .env.docker | xargs)
docker compose up -d
```

## Troubleshooting

### Service Won't Start
```bash
# Check logs
docker compose logs <service-name>

# Rebuild from scratch
docker compose build --no-cache <service-name>
```

### Database Connection Issues
```bash
# Verify PostgreSQL is healthy
docker compose ps postgres

# Check connection from Odoo
docker compose exec odoo bash
```

### Task Processor Not Processing
```bash
# Check logs
docker compose logs task-processor

# Verify .env file is loaded
docker compose exec task-processor env

# Manual test
docker compose exec task-processor python process_tasks.py --dry-run
```

### Port Conflicts
```bash
# Check what's using port 8069
netstat -ano | findstr :8069  # Windows
lsof -i :8069                  # Linux/Mac

# Change port in docker-compose.yml
# ports:
#   - "8070:8069"  # Host:Container
```

## Backup & Restore

### Backup
```bash
# PostgreSQL
docker compose exec postgres pg_dump -U odoo odoo > backup_$(date +%Y%m%d).sql

# Volumes
docker run --rm -v aivault_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_data.tar.gz -C /data .
```

### Restore
```bash
# PostgreSQL
cat backup.sql | docker compose exec -T postgres psql -U odoo -d odoo

# Volumes
docker run --rm -v aivault_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres_data.tar.gz -C /data
```

## Future Enhancements

- [ ] Add Nginx reverse proxy for SSL
- [ ] Implement Docker Swarm/Kubernetes
- [ ] Add monitoring stack (Prometheus + Grafana)
- [ ] Set up CI/CD pipeline
- [ ] Add LinkedIn MCP server service
- [ ] Implement distributed task queue with Celery + Redis
