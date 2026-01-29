# Raven Engine – Security Scanning & Mitigation Platform

A distributed, modular security scanning and vulnerability remediation system using FastAPI, Redis, and LangChain agents.

---

## 📚 Architecture & Planning

**For complete architecture documentation, design decisions, and implementation roadmap:**

👉 **Read:** [ARCHITECTURE.md](ARCHITECTURE.md)

This document covers:
- Unified Scanner-Mitigator architecture
- 5-year evolution roadmap (Service → Registry → Orchestrator → AI-Native)
- Phase 1-4 implementation guide (3 weeks)
- Component designs with code examples
- AI Agent Orchestrator patterns for future scaling
- Risk mitigation and design rationale

**Reading time:** 30 min for overview, 60 min for complete understanding

---

## 🎯 Overview

Raven Engine provides an end-to-end vulnerability scanning pipeline:
1. **Scanning**: System, web, and code analysis via distributed workers
2. **Orchestration**: Redis-based job queue with autonomous pinger service
3. **Remediation**: LangChain-powered AI agents for vulnerability fixing
4. **Results**: Centralized tracking and reporting

### Key Components

| Component | Purpose | Port |
|-----------|---------|------|
| **Backend API** | Public REST interface | 8000 |
| **Scanner Gateway** | Unified scanning executor | 8100 |
| **Pinger** | Redis job orchestrator | N/A |
| **CodeQL** | Static code analysis | 5001 |
| **Frontend** | Web UI | 3000 |
| **Redis** | Job queue & results | 6379 |

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.13+
- Git
- 4GB+ RAM available

### Setup (5 minutes)

```bash
# 1. Clone and navigate
git clone <repo-url>
cd raven-engine

# 2. Create Docker network (required for service communication)
docker network create blackflag

# 3. Configure environment (optional - defaults work for local dev)
cp .env.example .env
# Edit .env if needed

# 4. Start services
./dev.sh start

# 5. Verify
./dev.sh status
```

### Access Services

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Scanner Gateway**: http://localhost:8100
- **CodeQL**: http://localhost:5001
- **Target (test app)**: http://localhost:8080

## 📂 Project Structure

```
raven-engine/
├── apps/                    # Public-facing services
│   ├── backend-api/         # FastAPI REST interface
│   ├── code-scan/           # CodeQL static analysis
│   └── frontend/            # Web UI (Nginx)
├── services/                # Internal workers
│   ├── pinger/              # Redis job orchestrator
│   ├── scanner-gateway/     # Distributed scanner
│   └── go-middleware/       # Legacy (unused, can remove)
├── packages/                # Shared libraries
│   ├── mitigator/           # LangChain workflows
│   └── python-common/       # Utilities (to do)
├── infra/                   # Infrastructure
│   ├── redis/               # Redis setup
│   └── compose/             # Docker Compose
├── target/                  # Vulnerable test app
├── tools/                   # Utility scripts
├── docs/                    # Extended documentation
└── test-data/               # Test fixtures
```

## 🔄 Data Flow

```
Redis Queue (queued)
    ↓
Pinger (checks reachability)
    ↓
Backend API (validates & routes)
    ↓
Scanner Gateway (executes scan)
    ↓
Redis Queue (completed)
```

## 💻 Development

## TODO


|#	|Task|	Impact|
|--|--|--|
|1	|Standardize import paths	Fixes 30+ import errors; |enables refactoring
2	Remove duplicate Backend/Scanner APIs	~150 lines of duplicated code
3	Create missing src/common module	Unblocks agent initialization
4	Flatten mitigator path hierarchy	From src/services/mitigator_gateway/mitigator/* → src/mitigator/*
5	Refactor Settings config	Split into domain-specific configs
6	Create service abstraction layer	Gateway between API and scanners
7	Document module purposes	Add __init__.py docstrings



### View Logs

```bash
./dev.sh logs              # All services
./dev.sh logs-backend      # Backend API only
./dev.sh logs-pinger       # Pinger only
./dev.sh logs-scanner      # Scanner Gateway only
```

### Rebuild After Changes

```bash
./dev.sh rebuild           # Rebuild all containers
./dev.sh start             # Start services
```

### Stop Services

```bash
./dev.sh stop              # Stop all services
./dev.sh clean             # Remove volumes & containers
```

## 📝 Configuration

### Environment Variables

See `.env.example` for all available options:

```bash
# Redis
REDIS_HOST=redis           # Redis connection host
REDIS_PORT=6379           # Redis port
REDIS_DB=0                # Redis database

# Services
BACKEND_API_URL=http://backend-api:8000
SCANNER_GATEWAY_URL=http://scanner-gateway:8100

# Development
DEBUG=false               # Debug mode
LOG_LEVEL=INFO           # Logging level
PYTHONUNBUFFERABLE=1     # Unbuffered Python output
```

### Per-Service Configuration

Each service has a `.env.dev` file. Modify as needed before rebuilding.

## 🧪 Testing

### Manual API Test

```bash
# Health check
curl http://localhost:8000/

# Submit scan
curl -X POST http://localhost:8100/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "http://example.com", "scan_type": "web"}'
```

### View Redis Data

```bash
docker compose -f infra/compose/docker-compose.dev.yml exec redis redis-cli
> KEYS requests:*
> LRANGE requests:queued: 0 -1
```

## 🛠️ Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- Development setup
- Code style guidelines
- Commit conventions
- Pull request process

## 📚 Documentation

| Document | Purpose |
|----------|---------|
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development guide & conventions |
| [STRUCTURE.md](STRUCTURE.md) | Architecture & module overview |
| [ROOT_FOLDER_GUIDE.md](ROOT_FOLDER_GUIDE.md) | Root directory organization |
| [REORG_COMPLETE.md](REORG_COMPLETE.md) | Reorganization reference |

## 🔐 Security

- All inter-service communication uses internal Docker network
- Redis is not exposed to host (internal only)
- Services authenticate via auth tokens
- Environment variables for sensitive data

## 🚢 Deployment

### Production Build

```bash
# Build images
docker compose -f infra/compose/docker-compose.dev.yml build --no-cache

# Use production .env
cp .env.example .env.prod
# Edit .env.prod with production values
```

### Scaling

Services can be scaled horizontally:
- Multiple Pinger instances for faster job processing
- Multiple Scanner Gateway instances for parallel scans
- Redis handles queue distribution

## 📊 Monitoring

### Service Health

```bash
./dev.sh status            # Running containers
docker compose logs -f     # Live logs
```

### Redis Metrics

```bash
docker compose exec redis redis-cli INFO
```

## 🐛 Troubleshooting

### Services Won't Start

1. Check logs: `./dev.sh logs`
2. Verify network exists: `docker network ls`
3. Check ports are available: `lsof -i :8000`

### Import Errors

1. Rebuild containers: `./dev.sh rebuild`
2. Check PYTHONPATH is set in Dockerfiles
3. Verify dependencies in requirements.txt

### Redis Connection Failed

1. Check Redis is running: `./dev.sh status`
2. Verify REDIS_HOST is correct (default: redis)
3. Check Redis healthcheck: `docker compose logs redis`

### Can't Access Services

1. Verify services are running: `./dev.sh status`
2. Check ports: `curl http://localhost:8000/`
3. Check Docker network: `docker network inspect blackflag`
4. Create Docker Network: `docker network create blackflag`

## 📞 Support

- Review logs: `./dev.sh logs-<service>`
- Check documentation in `docs/`
- See GitHub issues for known problems
- Ask in team Slack/chat

## 📄 License

[Add your license here]

## 🤝 Contributing

Contributions welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---


