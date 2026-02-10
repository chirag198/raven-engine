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

### Key Components (Microservices Architecture)

| Component | Purpose | Port | Network |
|-----------|---------|------|--------|
| **Backend API** | REST orchestrator, calls services via HTTP | 8000 | Public |
| **Scanner Service** | nmap, nikto, security scanning tools | 8100 | Internal (isolated) |
| **Mitigator Service** | LangChain agents for vulnerability remediation | 8200 | Internal (isolated) |
| **Target Machine** | Vulnerable Ubuntu/Debian app for testing | 8080/3306/2121/2222 | Internal |
| **Redis** | Job queue & async processing | 6379 | Internal |
| **Nginx** | Reverse proxy, load balancer, SSL termination (optional) | 80/443 | Public |
| **Ollama** | Local LLM inference (runs on host) | 11434 | Host machine |
| **docker network** | Isolated bridge network (raven-network) | - | Internal only |

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Ollama running locally on host (for LLM inference)
- Python 3.13+ (for local development)
- Git
- 4GB+ RAM available

### Setup (5 minutes)

```bash
# 1. Start Ollama on host machine
ollama serve
# Ollama will be available at http://localhost:11434

# 2. In another terminal, clone and navigate
git clone <repo-url>
cd raven-engine

# 3. Configure environment (optional - defaults work for local dev)
cp .env.example .env
# Edit .env if needed

# 4. Start all microservices
docker compose --profile demo up

# 5. Verify services are running
curl http://localhost:8000/health      # Backend
curl http://localhost:8100/health      # Scanner Service
curl http://localhost:8200/health      # Mitigator Service
```

### Access Services

- **Backend API**: http://localhost:8000
- **Health endpoints**:
  - Backend: http://localhost:8000/health
  - Scanner Service: http://localhost:8100/health (internal only)
  - Mitigator Service: http://localhost:8200/health (internal only)
- **Target Machine**: http://localhost:8080 (web), 3306 (MySQL), 2121 (FTP), 2222 (SSH)
- **Ollama LLM**: http://localhost:11434 (runs on host)

## 📂 Project Structure

```
raven-engine/
├── backend-api/            # FastAPI orchestration layer
│   ├── app.py              # Main app + routes
│   └── routes.py           # /api/scan, /api/mitigate endpoints
│
├── scanner-service/        # Isolated container (port 8100)
│   ├── Dockerfile          # Contains: nmap, nikto, tools
│   └── app.py              # FastAPI service (/scan/nmap, /scan/nikto)
│
├── mitigator-service/      # Isolated container (port 8200)
│   ├── Dockerfile          # Contains: LangChain, LLMChain
│   └── app.py              # FastAPI service (/mitigate, /mitigate/status)
│
├── target/                 # Vulnerable machine (port 8080+)
│   ├── Dockerfile          # Debian slim: Apache, MySQL, SSH, FTP
│   └── www/                # Vulnerable web application
│
├── src/                    # Backend source code
│   ├── backend_api/        # API routes & models
│   ├── services/           # Scanner/Mitigator gateways
│   ├── mitigator/          # LangGraph agent workflows
│   └── utils/              # Logging, helpers
│
├── docker-compose.yml      # All services + profiles
├── Dockerfile              # Backend API multi-stage build
├── .env.example            # Configuration template
├── ARCHITECTURE.md         # Design & patterns
└── README.md              # This file
```

## 🔄 Data Flow (Microservices)

```
Client Request to Backend API (8000)
    ↓
[Scanning]
  POST /api/scan
  ↓
  Backend validates request
  ↓
  HTTP POST to Scanner Service (8100)
  ↓
  nmap/nikto executes inside isolated container
  ↓
  Returns results to Backend
  ↓
  Backend returns to client

[Mitigation]
  POST /api/mitigate
  ↓
  Backend validates SARIF + source paths
  ↓
  HTTP POST to Mitigator Service (8200)
  ↓
  LangChain agents analyze & generate patches
  ↓
  Returns job_id to Backend
  ↓
  Backend returns to client
  ↓
  Client polls /api/jobs/{job_id} for status
```

## 💻 Development

### Service Communication

All services communicate via HTTP over the isolated Docker network:

- **Backend → Scanner Service**: `http://scanner-service:8100`
- **Backend → Mitigator Service**: `http://mitigator-service:8200`
- **Services → Ollama**: `http://host.docker.internal:11434` (Docker Desktop)

See [scanner-service/README.md](scanner-service/README.md) for Scanner Service details.

### Local Development

For local testing without Docker:

```bash
# Start Ollama
ollama serve

# Start Redis
redis-server

# Install dependencies
pip install -e .

# Start Backend
cd src/backend_api && python -m uvicorn app:app --reload

# Start individual services
cd scanner-service && python -m uvicorn app:app --port 8100
cd mitigator-service && python -m uvicorn app:app --port 8200
```



### View Logs

```bash
docker compose logs                    # All services
docker compose logs backend-api        # Backend API only
docker compose logs scanner-service    # Scanner Service
docker compose logs mitigator-service  # Mitigator Service
docker compose logs -f                 # Follow logs (live)
```

### Rebuild After Changes

```bash
# Rebuild and restart all services
docker compose --profile demo down
docker compose --profile demo up --build

# Or rebuild specific service
docker compose build backend-api
docker compose up backend-api
```

### Stop Services

```bash
# Stop all running services
docker compose down

# Remove volumes (clean slate)
docker compose down -v
```

## 📝 Configuration

### Environment Variables

See `.env.example` for all available options:

```bash
# LLM Configuration (local Ollama on host)
LLM_PROVIDER=auto                          # auto, ollama, openai, azure
LLM_MODEL=mistral                          # Model name
OLLAMA_ENDPOINT=http://host.docker.internal:11434  # Host LLM

# Redis (internal)
REDIS_HOST=redis                           # Docker service name
REDIS_PORT=6379                            # Redis port
REDIS_DB=0                                 # Redis database

# Service URLs (Docker)
SCANNER_SERVICE_URL=http://scanner-service:8100
MITIGATOR_SERVICE_URL=http://mitigator-service:8200

# Logging
LOG_LEVEL=INFO                             # DEBUG, INFO, WARNING, ERROR
PYTHON_UNBUFFERED=1                        # Unbuffered output

# Optional: API keys (if using cloud LLM)
OPENAI_API_KEY=${OPENAI_API_KEY:-}
AZURE_OPENAI_API_KEY=${AZURE_OPENAI_API_KEY:-}
AZURE_OPENAI_ENDPOINT=${AZURE_OPENAI_ENDPOINT:-}
```

### Local vs Docker

When running locally (outside Docker), update `.env`:

```bash
OLLAMA_ENDPOINT=http://localhost:11434
SCANNER_SERVICE_URL=http://localhost:8100
MITIGATOR_SERVICE_URL=http://localhost:8200
REDIS_HOST=localhost
```

## 🧪 Testing

### API Health Checks

```bash
# Backend API health
curl http://localhost:8000/health

# Scanner Service health (from inside network)
docker compose exec scanner-service curl http://localhost:8100/health

# Mitigator Service health
docker compose exec mitigator-service curl http://localhost:8200/health
```

### Submit Scan Job

```bash
curl -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{
    "target": "192.168.1.1",
    "scan_type": "nmap"
  }'
```

### Submit Mitigation Job

```bash
curl -X POST http://localhost:8000/api/mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "sarif_report_path": "/app/input/report.sarif",
    "source_code_path": "/app/input/vulnerable_project",
    "source_language": "python",
    "output_path": "/app/output"
  }'
```

### Check Job Status

```bash
curl http://localhost:8000/api/jobs/{job_id}
```

### View Redis Data

```bash
# Access Redis inside container
docker compose exec redis redis-cli

# View keys
> KEYS *
> GET job:{id}
> LRANGE queue:pending 0 -1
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

- **Isolated Docker network** (raven-network): No internet access
- **Service ports** internal only: Scanner (8100) & Mitigator (8200) on 127.0.0.1
- **Redis**: Internal-only, no host exposure (port 6379 mapped internally)
- **No local tool execution**: All scanning/mitigation runs in isolated containers
- **Environment variables**: Sensitive data (API keys) via .env, never in code
- **Non-root users**: Services run as non-root (scanner, mitigator, raven users)
- **Health checks**: All services have health endpoints with strict timeouts

## 🚢 Deployment

### Production Build

```bash
# Build without cache
docker compose build --no-cache

# Use production configuration
cp .env.example .env.prod

# Update .env.prod with:
# - Production OLLAMA_ENDPOINT (e.g., internal LLM server)
# - Production Redis endpoint
# - API keys if using cloud LLMs
# - LOG_LEVEL=WARNING (reduce noise)

# Start services
docker compose up -d
```

### Scaling Services

Services scale independently via docker-compose profiles:

```bash
# Demo environment (all services)
docker compose --profile demo up

# With scanners only
docker compose --profile with-scanners up

# With mitigator only
docker compose --profile with-mitigator up

# With nginx proxy
docker compose --profile with-nginx up
```

For production scaling:

- Run multiple Backend API instances behind a load balancer
- Scale Scanner Service for parallel scanning
- Scale Mitigator Service independently for concurrent remediation
- Use production Redis with clustering

## 📊 Monitoring

### Service Health

```bash
# Check all container status
docker compose ps

# Check health status
docker inspect raven-backend-api | jq '.[] | .State.Health'

# View live logs
docker compose logs -f

# View specific service logs
docker compose logs -f backend-api
```

### Redis Metrics

```bash
# Connect to Redis CLI
docker compose exec redis redis-cli

# View server info
> INFO

# View memory usage
> INFO memory

# View active jobs
> KEYS '*'
```

### LLM Readiness

```bash
# Check if LLM is configured and accessible
curl http://localhost:8000/api/ai-readiness

# Should return:
# {"status": "ready", "llm_provider": "ollama", "model": "mistral", ...}
```

## 🐛 Troubleshooting

### Services Won't Start

```bash
# Check logs
docker compose logs

# Check specific service
docker compose logs backend-api

# Verify ports are free
lsof -i :8000   # Backend
lsof -i :8100   # Scanner
lsof -i :8200   # Mitigator
lsof -i :6379   # Redis
```

### Ollama Connection Issues

```bash
# Verify Ollama is running on host
ollama serve &

# Test from your machine
curl http://localhost:11434/api/tags

# Inside container, connect to host
curl http://host.docker.internal:11434/api/tags

# Check .env is set correctly
grepOLLAMA_ENDPOINT .env
```

### Redis Connection Failed

```bash
# Check Redis is running
docker compose exec redis redis-cli ping

# Verify REDIS_HOST in .env
grep REDIS .env

# Check Redis healthcheck
docker compose logs redis
```

### Scanner/Mitigator Service Not Responding

```bash
# Check service is running
docker compose ps scanner-service

# Check logs
docker compose logs scanner-service

# Verify from backend container
docker compose exec backend-api curl http://scanner-service:8100/health

# Check network
docker network inspect raven-network
```

### Can't Connect to Target Machine

```bash
# Check target is running
docker compose ps target-machine

# Test from backend
docker compose exec backend-api curl http://target-machine:80

# SSH test
docker compose exec backend-api ssh -p 22 root@target-machine
```

### Port Already in Use

```bash
# Find process using port
lsof -i :8000      # Change to desired port

# Kill process
kill -9 <PID>

# Or change port in docker-compose.yml
```

## 📞 Support

- **Logs**: `docker compose logs -f <service>`
- **Documentation**: [ARCHITECTURE.md](ARCHITECTURE.md), [scanner-service/README.md](scanner-service/README.md)
- **Configuration**: Refer to `.env.example` for all environment variables
- **Network debugging**: `docker network inspect raven-network`

## 📄 License

[Add your license here]

## 🤝 Contributing

Contributions welcome! To add new scanners or mitigation strategies:

1. **New Scanner**: Create in `scanner-service/app.py` or contribute to main app
2. **New Mitigator**: Add LangChain agent to `mitigator-service/app.py`
3. **New Tools**: Use in isolated service containers (no local execution)
4. **Testing**: Run in demo profile: `docker compose --profile demo up`

See [ARCHITECTURE.md](ARCHITECTURE.md#adding-new-capabilities) for patterns.

---


