# Raven Engine – Security Scanning & Mitigation Platform

A distributed, modular security scanning and vulnerability remediation system using FastAPI, Redis, and LangChain agents.

---

## 📚 Architecture & Planning

**For complete architecture documentation, design decisions, and implementation roadmap:**

👉 **Read:** [ARCHITECTURE.md](ARCHITECTURE.md) · **Implementation plan:** [COMBINED_RAVEN_IMPLEMENTATION_PLAN.md](COMBINED_RAVEN_IMPLEMENTATION_PLAN.md)

ARCHITECTURE.md covers:

- Unified Scanner-Mitigator architecture
- 5-year evolution roadmap (Service → Registry → Orchestrator → AI-Native)
- Phase 1-4 implementation guide (3 weeks)
- Component designs with code examples
- AI Agent Orchestrator patterns for future scaling
- Risk mitigation and design rationale

**Reading time:** 30 min for overview, 60 min for complete understanding

---

## 🎯 Overview

Raven Engine provides an end-to-end vulnerability scanning and mitigation pipeline:

1. **Scanning**: System (nmap), web (nikto), code (CodeQL), and API vulnerability scans via the Scanner Service
2. **Orchestration**: Redis-based job queue; all scanning tools run only in Scanner/Mitigator Docker images
3. **Remediation**: LangChain agents, execution agent (with consent/dry run/rollback), and GitHub PR-based fixes
4. **Results**: Centralized tracking, execution output, and rollback support

### Current Capabilities

| Capability | Description | API / Service |
|-------------|-------------|----------------|
| **System scan (nmap)** | Quick, full, and vuln scan roster; results as vulnerability report | `POST /api/scan` → Scanner Service |
| **Web scan** | Nikto and web vulnerability checks | `POST /api/web-vuln-scan` → Scanner Service |
| **Code scan (CodeQL)** | Static analysis via CodeQL (runs in Scanner container only) | `POST /api/code-scan` → Scanner Service `/scan/codeql` |
| **API vulnerability scan** | Over-exposure, IDOR, sensitive data checks (optional OpenAPI spec) | `POST /api/api-scan` → Backend (scanner gateway) |
| **System mitigation** | LLM-generated commands; execution on target with user consent or dry run; rollback on failure or on demand | `POST /api/system-mitigate`, `POST /api/system-mitigate/rollback` |
| **SARIF/code mitigation** | AI-driven code fixes: submit job with SARIF + source path; Mitigator runs VulnerabilityRemediationWorkflow in background (LangGraph + LLM); poll `GET /api/jobs/{id}` for status until completed/failed | `POST /api/mitigate` → Mitigator Service → background workflow; `GET /api/jobs/{id}` |
| **GitHub PR mitigation** | Create branch, commit fixes, open PR for code/API findings (credentials via request or `GITHUB_TOKEN`) | Used by code/API mitigation flows |

**Tool placement**: All new scanning tools (e.g. CodeQL) are installed only in the **Scanner Service** or **Mitigator Service** Docker images—never on the backend or host.

### Key Components (Microservices Architecture)

| Component | Purpose | Port | Network |
|-----------|---------|------|--------|
| **Backend API** | REST orchestrator, scanner/mitigator gateways, execution agent wiring | 8000 | Public |
| **Scanner Service** | nmap, nikto, **CodeQL**; all scanning tools run here only | 8100 | Internal (isolated) |
| **Mitigator Service** | Runs SARIF-based remediation: queues jobs, runs VulnerabilityRemediationWorkflow (LangGraph + LLM) in background; requires LLM (e.g. Ollama) for real fixes | 8200 | Internal (isolated) |
| **Target Machine (raven-target)** | Throwaway test container (Apache, MySQL, SSH, FTP); used for scans and mitigation dry run/live | 8080/3306/2121/2222 | Internal |
| **Redis** | Job queue & async processing | 6379 | Internal |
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
├── src/
│   ├── backend_api/           # FastAPI app, routes, models
│   │   ├── app.py             # Main app
│   │   ├── routes.py          # /api/scan, /api/mitigate, /api/code-scan, /api/api-scan, /api/system-mitigate, etc.
│   │   └── models.py          # Request/response models
│   ├── services/              # Scanner & mitigator gateways
│   │   ├── scanner_gateway/   # ScanService, system/web/code/API scanners
│   │   └── mitigator_gateway/ # MitigationService, execution agent integration
│   ├── common/
│   │   ├── execution/         # Execution agent (run commands on target, dry run, rollback, safety)
│   │   ├── github/            # GitHub PR tools (branch, commit, open PR)
│   │   └── agents/            # Agent registry, implementations
│   ├── mitigator/             # LangChain agent workflows, tools
│   └── utils/                 # Logging, helpers
│
├── scanner-service/           # Isolated container (port 8100) – all scanning tools here
│   ├── Dockerfile             # nmap, nikto, CodeQL CLI
│   └── app.py                 # /scan/nmap, /scan/nikto, /scan/codeql
│
├── mitigator-service/         # Isolated container (port 8200)
│   ├── Dockerfile             # LangChain, LLM, copies settings.py for LLM config
│   └── app.py                 # /mitigate (queue + background workflow), /mitigate/status/{id}
│
├── target/                    # Throwaway test container (raven-target)
│   ├── Dockerfile             # Debian: Apache, MySQL, SSH, FTP
│   ├── www/                   # Vulnerable web app
│   └── SAMPLE_README.md      # Sample code/API for testing
│
├── input/                     # Mounted as /app/input for code scan (e.g. input/code)
├── docker-compose.yml         # Services, volumes (./input for code scan)
├── Dockerfile                 # Backend API build
├── COMBINED_RAVEN_IMPLEMENTATION_PLAN.md   # Implementation plan
├── ARCHITECTURE.md            # Design & patterns
└── README.md                  # This file
```

## 🔄 Data Flow (Microservices)

```
Client → Backend API (8000)

[System scan]   POST /api/scan
  → Scanner Service: /scan/nmap (quick|full|vuln) → vulnerability report

[Web scan]     POST /api/web-vuln-scan
  → Scanner Service: nikto + web checks → vulnerabilities

[Code scan]    POST /api/code-scan  (source_path, language)
  → Scanner Service: /scan/codeql (CodeQL in scanner image only) → SARIF + vulnerabilities

[API scan]     POST /api/api-scan   (target URL, optional OpenAPI spec)
  → Backend: API vulnerability scanner (IDOR, over-exposure) → vulnerabilities

[System mitigation]  POST /api/system-mitigate  (target, vulnerability_context|scan_id, user_consent_to_execute)
  → MitigationService → LLM command generation → Execution agent (dry run or live on raven-target)
  → Rollback on failure or via POST /api/system-mitigate/rollback

[SARIF mitigation]  POST /api/mitigate  (sarif_report_path, source_code_path, source_language, output_path)
  → Backend → Mitigator Service: validate paths, create job (queued), start background task
  → Background: build MitigationConfig, WorkflowFactory.execute_workflow (vulnerability_remediation)
  → Client polls GET /api/jobs/{workflow_id} until status is completed or failed
```

### SARIF mitigation workflow (lifecycle)

1. **Submit** – `POST /api/mitigate` with SARIF path, source path, language, output path. Backend forwards to Mitigator; Mitigator validates paths, creates a job with status `queued`, starts a background task, and returns `job_id` (exposed as `workflow_id` by the backend).
2. **Background run** – The mitigator runs `VulnerabilityRemediationWorkflow`: copies the project to output, sets up tool context, runs the remediator agent (via configured LLM). Status moves to `running`, then `completed` (with result) or `failed` (with error).
3. **Poll** – Client calls `GET /api/jobs/{workflow_id}` until `status` is `completed` or `failed`. Result and error details are in the response.

LLM (e.g. Ollama) must be configured and reachable by the Mitigator container for real fixes; otherwise the workflow completes but uses a no-op agent.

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
TARGET_CONTAINER_NAME=raven-target   # For execution agent (system mitigation)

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

### Submit System Scan (nmap: quick, full, vuln)

```bash
curl -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "raven-target", "scan_type": "system-quick"}'
# scan_type: system-quick | system-full | system-vuln
```

### Submit Code Scan (CodeQL, runs in Scanner container)

```bash
# Place source in ./input/code; in Docker, use source_path=/app/input/code
curl -X POST http://localhost:8000/api/code-scan \
  -H "Content-Type: application/json" \
  -d '{"source_path": "/app/input/code", "language": "python"}'
```

### Submit API Vulnerability Scan

```bash
curl -X POST http://localhost:8000/api/api-scan \
  -H "Content-Type: application/json" \
  -d '{"target": "http://api:8080", "openapi_spec_url": null}'
```

### Submit System Mitigation (with optional execution on target)

```bash
# Dry run (run commands in raven-target, return output; no rollback)
curl -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "target": "raven-target",
    "vulnerability_context": { "vulnerabilities": [], "results": {} },
    "user_consent_to_execute": false
  }'

# With consent: run for real; rollback on failure or via POST /api/system-mitigate/rollback
curl -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "target": "raven-target",
    "scan_id": "<completed_scan_id>",
    "user_consent_to_execute": true,
    "allow_dangerous_actions": false
  }'
```

### Submit SARIF Mitigation Job (Mitigator Service)

The mitigator queues the job and runs the **VulnerabilityRemediationWorkflow** in the background (LangGraph + LLM). Use the returned `workflow_id` to poll until the job completes. Paths must exist in the container (e.g. under `/app/input`, `/app/output`). An LLM (e.g. Ollama) must be configured for real code fixes.

```bash
# Submit (returns immediately with workflow_id)
curl -X POST http://localhost:8000/api/mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "sarif_report_path": "/app/input/report.sarif",
    "source_code_path": "/app/input/vulnerable_project",
    "source_language": "python",
    "output_path": "/app/output"
  }'

# Poll until status is "completed" or "failed" (use workflow_id from the response)
curl http://localhost:8000/api/jobs/{workflow_id}
```

### Check Job Status

```bash
# Mitigation job (SARIF) – status: queued | running | completed | failed
curl http://localhost:8000/api/jobs/{job_id}

# Scan job status
curl http://localhost:8000/api/scan/status/{scan_id}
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
| [ARCHITECTURE.md](ARCHITECTURE.md) | Design, components, evolution roadmap |
| [COMBINED_RAVEN_IMPLEMENTATION_PLAN.md](COMBINED_RAVEN_IMPLEMENTATION_PLAN.md) | Execution agent, nmap roster, CodeQL, API scan, PR mitigation |
| [scanner-service/README.md](scanner-service/README.md) | Scanner Service (nmap, nikto, CodeQL) |
| Mitigator Service | Runs SARIF mitigation in background (VulnerabilityRemediationWorkflow); poll `/api/jobs/{id}` for status. |
| [target/SAMPLE_README.md](target/SAMPLE_README.md) | Sample code/API for testing in raven-target |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development guide & conventions |

## 🔐 Security

- **Isolated Docker network** (raven-network): No internet access
- **Service ports** internal only: Scanner (8100) & Mitigator (8200) on 127.0.0.1
- **Tools only in Scanner/Mitigator images**: nmap, nikto, CodeQL, etc. run only inside those containers—never on the backend or host
- **No local tool execution**: All scanning and tool execution runs in isolated containers
- **Execution agent safety**: Blocklist for dangerous commands (e.g. `rm -rf /`, firewall disable); override only with explicit `allow_dangerous_actions`
- **raven-target**: Throwaway test container only; not for production
- **Environment variables**: Sensitive data (API keys, `GITHUB_TOKEN`) via .env or request, never hardcoded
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
grep OLLAMA_ENDPOINT .env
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

1. **New scanning tool**: Install and expose it in **scanner-service** only (see [scanner-service/README.md](scanner-service/README.md)); add an endpoint in `scanner-service/app.py` and call it from the backend gateway.
2. **New mitigator flow**: Add or extend agents in `mitigator-service` or the backend mitigator gateway; use execution agent or GitHub PR tools as needed.
3. **New tools**: Install only in Scanner or Mitigator Docker images—never on the backend or host.
4. **Testing**: Run in demo profile: `docker compose --profile demo up`

See [ARCHITECTURE.md](ARCHITECTURE.md) and [COMBINED_RAVEN_IMPLEMENTATION_PLAN.md](COMBINED_RAVEN_IMPLEMENTATION_PLAN.md) for patterns.

---


