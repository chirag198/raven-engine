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
2. **Target Discovery**: Automatic detection of system capabilities (firewall tools, services, OS, package manager)
3. **Orchestration**: Redis-based job queue; all scanning tools run only in Scanner/Mitigator Docker images
4. **Context-Aware Remediation**: LLM generates environment-specific commands based on detected target capabilities
5. **Production Execution**: Docker SDK-based command execution with container name resolution, dry-run, and rollback
6. **Results**: Centralized tracking, execution output, and rollback support

**NEW in this version:**
- 🎯 **Target facts discovery** during scans (firewall tools, services, OS)
- 🧠 **LLM-aware command generation** using detected target capabilities
- 🐳 **Container name resolution** for user-friendly target naming
- 🔄 **Production-grade workflow** similar to Ansible/Chef/Puppet
- ✅ **Real command execution** via Docker SDK with rollback support

### Current Capabilities

| Capability | Description | API / Service |
|-------------|-------------|----------------|
| **System scan (nmap)** | Scan types: `system-quick` (fast port discovery), `system-full` (comprehensive), `system-vuln` (vulnerability/script). **NEW**: Includes target facts discovery (firewall tools, services, OS). | `POST /api/scan` → Scanner Service |
| **Target facts discovery** | Automatically detects target capabilities: available firewall tools (iptables/ufw/firewalld), package manager, running services, open ports, OS version. Used for context-aware mitigation. | Integrated in scan results |
| **Web scan** | Nikto and web vulnerability checks | `POST /api/web-vuln-scan` → Scanner Service |
| **Code scan (CodeQL)** | Static analysis via CodeQL (runs in Scanner container only) | `POST /api/code-scan` → Scanner Service `/scan/codeql` |
| **API vulnerability scan** | Over-exposure, IDOR, sensitive data checks (optional OpenAPI spec) | `POST /api/api-scan` → Backend (scanner gateway) |
| **System mitigation** | **Production-grade**: LLM generates context-aware commands using detected target capabilities (firewall tool selection, service management). Execution on target container with consent/dry-run; rollback support. Similar to Ansible/Chef/Puppet workflows. | `POST /api/system-mitigate`, `POST /api/system-mitigate/rollback` |
| **SARIF/code mitigation** | AI-driven code fixes: submit job with SARIF + source path; Mitigator runs VulnerabilityRemediationWorkflow in background (LangGraph + LLM); poll `GET /api/jobs/{id}` for status until completed/failed | `POST /api/mitigate-code` → Mitigator Service → background workflow; `GET /api/jobs/{id}` |
| **GitHub PR mitigation** | Create branch, commit fixes, open PR for code/API findings (credentials via request or `GITHUB_TOKEN`) | Used by code/API mitigation flows |

**Tool placement**: All new scanning tools (e.g. CodeQL) are installed only in the **Scanner Service** or **Mitigator Service** Docker images—never on the backend or host.

### Production-Grade Mitigation Workflow

Raven Engine uses an **enterprise-style remediation approach** similar to Ansible, Chef, and Puppet:

```
┌────────────────┐      ┌──────────────────┐      ┌─────────────────────┐
│  Scan Target   │ ───> │ Gather Facts     │ ───> │ Generate Playbook   │
│  (nmap + NSE)  │      │ (OS, tools, etc) │      │ (LLM + target facts)│
└────────────────┘      └──────────────────┘      └─────────────────────┘
                                                              │
                                                              ▼
┌────────────────┐      ┌──────────────────┐      ┌─────────────────────┐
│  Apply Changes │ <─── │ Resolve Container│ <─── │ Context-Aware Cmds  │
│  (Docker exec) │      │ (name mapping)   │      │ (iptables vs ufw)   │
└────────────────┘      └──────────────────┘      └─────────────────────┘
```

**Key differences from traditional security tools:**
- **Fact-based**: Detects what tools are available on the target (firewall type, package manager)
- **Context-aware**: LLM generates commands that match the target environment
- **Idempotent**: Safe to run multiple times (like Ansible playbooks)
- **Rollback support**: Every action has a defined rollback command
- **Container-native**: Maps user-facing names to actual container names

**Example**: If target has `ufw`, generates `ufw deny 21`. If target has only `iptables`, generates `iptables -A INPUT -p tcp --dport 21 -j DROP`. No hardcoded assumptions!

### Key Components (Microservices Architecture)

| Component | Purpose | Port | Network |
|-----------|---------|------|--------|
| **Backend API** | REST orchestrator, scanner/mitigator gateways, execution agent wiring | 8000 | Public |
| **Scanner Service** | nmap, nikto, **CodeQL**; all scanning tools run here only | 8100 | Internal (isolated) |
| **Mitigator Service** | Runs SARIF-based remediation: queues jobs, runs VulnerabilityRemediationWorkflow (LangGraph + LLM) in background; requires LLM (e.g. Ollama) for real fixes | 8200 | Internal (isolated) |
| **Target Machine (raven-target)** | Throwaway test container (Apache, MySQL, SSH, FTP); used for scans and mitigation dry run/live | 8080/3306/2121/2222 | Internal |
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

### Quick Example (End-to-End)

```bash
# 1. Scan target (discovers vulnerabilities + target facts)
SCAN_ID=$(curl -s -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "target-machine", "scan_type": "system-vuln"}' | jq -r '.scan_id')

# 2. Wait for scan to complete (~30 seconds)
sleep 30

# 3. View target facts discovered
curl -s http://localhost:8000/api/jobs/$SCAN_ID | jq '.result.target_facts'
# Shows: firewall_tools, running_services, open_ports, os_type

# 4. Run mitigation (dry-run first)
MIT_ID=$(curl -s -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d "{
    \"target\": \"target-machine\",
    \"scan_id\": \"$SCAN_ID\",
    \"user_consent_to_execute\": false
  }" | jq -r '.job_id')

# 5. Wait for mitigation to complete (~20 seconds)
sleep 20

# 6. View generated commands (LLM uses target facts)
curl -s http://localhost:8000/api/jobs/$MIT_ID | jq '.result.commands_executed[0]'
# Shows context-aware commands (e.g., iptables if detected, not hardcoded ufw)

# 7. Execute for real (with consent)
curl -s -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d "{
    \"target\": \"target-machine\",
    \"scan_id\": \"$SCAN_ID\",
    \"user_consent_to_execute\": true
  }"
```

## 📂 Project Structure

```
raven-engine/
├── src/
│   ├── backend_api/           # FastAPI app, routes, models
│   │   ├── app.py             # Main app
│   │   ├── routes.py          # /api/scan, /api/mitigate-code, /api/code-scan, /api/api-scan, /api/system-mitigate, etc.
│   │   └── models.py          # Request/response models
│   ├── services/              # Scanner & mitigator gateways
│   │   ├── scanner_gateway/   # ScanService, system/web/code/API scanners
│   │   └── mitigator_gateway/ # MitigationService, execution agent integration
│   ├── common/
│   │   ├── execution/         # Execution agent (run commands on target, dry run, rollback, safety)
│   │   │   ├── command_generator.py  # LLM-based command generation with target facts
│   │   │   ├── runner.py      # Docker SDK execution with container name resolution
│   │   │   └── agent.py       # Execution agent with rollback support
│   │   ├── github/            # GitHub PR tools (branch, commit, open PR)
│   │   └── agents/            # Agent registry, implementations
│   ├── mitigator/             # LangChain agent workflows, tools
│   ├── infra/
│   │   └── pinger/
│   │       └── nmap_result_transformer.py  # Target facts extraction from nmap
│   └── utils/                 # Logging, helpers
│
├── orchestrator/
│   └── vulnerability_scanner/
│       └── models/
│           └── scan_result.py # ScanResult with TargetFacts model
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

[System scan]   POST /api/scan  (scan_type: system-quick | system-full | system-vuln)
  → Scanner Service: /scan/nmap → vulnerability report + target facts (firewall tools, services, OS)

[Web scan]     POST /api/web-vuln-scan
  → Scanner Service: nikto + web checks → vulnerabilities

[Code scan]    POST /api/code-scan  (source_path, language)
  → Scanner Service: /scan/codeql (CodeQL in scanner image only) → SARIF + vulnerabilities

[API scan]     POST /api/api-scan   (target URL, optional OpenAPI spec)
  → Backend: API vulnerability scanner (IDOR, over-exposure) → vulnerabilities

[System mitigation]  POST /api/system-mitigate  (target, vulnerability_context|scan_id, user_consent_to_execute)
  → MitigationService → Target facts analysis → LLM context-aware command generation
  → Commands use detected firewall tool (iptables/ufw/firewalld) and service manager
  → Execution agent: container name resolution (target-machine → raven-target)
  → Execute via Docker SDK in target container (dry run or live)
  → Rollback on failure or via POST /api/system-mitigate/rollback

[SARIF mitigation]  POST /api/mitigate-code  (sarif_report_path, source_code_path, source_language, output_path)
  → Backend → Mitigator Service: validate paths, create job (queued), start background task
  → Background: build MitigationConfig, WorkflowFactory.execute_workflow (vulnerability_remediation)
  → Client polls GET /api/jobs/{workflow_id} until status is completed or failed
```

### SARIF mitigation workflow (lifecycle)

1. **Submit** – `POST /api/mitigate-code` with SARIF path, source path, language, output path. Backend forwards to Mitigator; Mitigator validates paths, creates a job with status `queued`, starts a background task, and returns `job_id` (exposed as `workflow_id` by the backend).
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
# Note: User-facing "target-machine" auto-resolves to "raven-target" container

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

### Submit System Scan (nmap)

Accepted **scan_type** values (also shown as a dropdown in Swagger `/docs`):

| Value | Description |
|-------|-------------|
| **system-quick** | Fast port discovery |
| **system-full** | Comprehensive scan |
| **system-vuln** | Vulnerability/script scan |

Default is `system-full` if omitted.

**NEW**: Scan results now include `target_facts` with:
- `firewall_tools`: Available firewall tools (iptables, ufw, firewalld)
- `running_services`: Detected services (apache, ssh, mysql, etc.)
- `open_ports`: List of open ports
- `os_type`, `os_version`: Target operating system
- `package_manager`: apt, yum, etc.

```bash
# Submit scan
curl -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "target-machine", "scan_type": "system-vuln"}'

# Response includes scan_id
# {"status": "queued", "scan_id": "abc-123", ...}

# Check results (includes target_facts)
curl http://localhost:8000/api/jobs/abc-123 | jq '.result.target_facts'
# {
#   "firewall_tools": ["iptables"],
#   "running_services": ["ftp", "ssh", "http"],
#   "open_ports": [21, 22, 80],
#   "os_type": "linux"
# }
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

**Production-grade workflow** (similar to Ansible/Chef/Puppet):
1. **Target facts** from scan passed to mitigation context
2. **LLM analyzes** available tools (firewall type, package manager, services)
3. **Context-aware commands** generated using detected capabilities
4. **Container name resolution**: `target-machine` → `raven-target` (actual container)
5. **Execution** via Docker SDK with timeout and rollback support

```bash
# Step 1: Run scan to gather target facts
curl -X POST http://localhost:8000/api/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "target-machine", "scan_type": "system-vuln"}' | jq -r '.scan_id'
# Returns: abc-123

# Wait for scan completion
curl http://localhost:8000/api/jobs/abc-123 | jq '.status'
# "completed"

# Step 2: Run mitigation with target facts (dry run)
curl -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "target": "target-machine",
    "scan_id": "abc-123",
    "user_consent_to_execute": false
  }' | jq -r '.job_id'
# Returns: def-456

# Check mitigation results
curl http://localhost:8000/api/jobs/def-456 | jq '.result.commands_executed[0]'
# {
#   "cmd": "iptables -A INPUT -p tcp --dport 21 -j DROP",
#   "rollback_cmd": "iptables -D INPUT -p tcp --dport 21 -j DROP",
#   "description": "Block FTP service if not required"
# }
# Note: Uses iptables (detected from target_facts), not hardcoded ufw

# Step 3: Execute for real (with consent)
curl -X POST http://localhost:8000/api/system-mitigate \
  -H "Content-Type: application/json" \
  -d '{
    "target": "target-machine",
    "scan_id": "abc-123",
    "user_consent_to_execute": true,
    "allow_dangerous_actions": false
  }'

# Rollback if needed
curl -X POST http://localhost:8000/api/system-mitigate/rollback \
  -H "Content-Type: application/json" \
  -d '{"job_id": "def-456"}'
```

### Submit SARIF Mitigation Job (Mitigator Service)

The mitigator queues the job and runs the **VulnerabilityRemediationWorkflow** in the background (LangGraph + LLM). Use the returned `workflow_id` to poll until the job completes. Paths must exist in the container (e.g. under `/app/input`, `/app/output`). An LLM (e.g. Ollama) must be configured for real code fixes.

```bash
# Submit (returns immediately with workflow_id)
curl -X POST http://localhost:8000/api/mitigate-code \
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
# Mitigation + Scan job status (queued | processing | completed | failed)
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

### Target Facts Not Showing in Scan Results

```bash
# Check scan completed successfully
curl http://localhost:8000/api/jobs/{scan_id} | jq '.status'

# Verify target_facts are present
curl http://localhost:8000/api/jobs/{scan_id} | jq '.result.target_facts'

# If missing, check nmap XML output
docker compose logs scanner-service | grep -A 20 "nmap"

# Verify nmap NSE scripts are running
docker compose exec scanner-service nmap --script-help vuln
```

### Mitigation Commands Not Executing

```bash
# Check container name resolution
docker compose exec backend-api docker ps --filter "name=raven-target"

# Verify Docker CLI is available in backend
docker compose exec backend-api which docker
# Should return: /usr/bin/docker

# Check Docker socket is mounted
docker compose exec backend-api ls -la /var/run/docker.sock

# Test direct execution
docker compose exec backend-api docker exec raven-target echo "test"

# Check execution agent logs
docker compose logs backend-api | grep -i "execution\|docker"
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

## 🌟 Why Production-Ready?

Raven Engine implements **enterprise-grade security automation** patterns:

### 1. **Fact-Based Remediation** (Like Ansible)
- **Discovers** target capabilities before generating commands
- **Adapts** to available tools (iptables vs ufw vs firewalld)
- **Idempotent**: Safe to run multiple times without side effects

### 2. **Context-Aware LLM**
- Passes target facts (OS, firewall tool, services) to LLM
- Generates appropriate commands for the specific environment
- No hardcoded assumptions about target configuration

### 3. **Real Execution with Safety**
- Commands execute in actual containers via Docker SDK
- Container name resolution (user-friendly → actual names)
- Blocklist for dangerous commands (override with explicit consent)
- Dry-run mode for testing before applying changes

### 4. **Rollback Support**
- Every remediation action has a defined rollback command
- Automatic rollback on execution failure
- Manual rollback via API endpoint

### 5. **Microservices Architecture**
- Isolated scanning in dedicated containers (no tools on host)
- Independent scaling of scanner, mitigator, backend
- Internal Docker network with no internet access
- Health checks and monitoring for all services

### 6. **Production Tools Used**
| Tool | Purpose | Industry Standard |
|------|---------|-------------------|
| **nmap + NSE** | Vulnerability scanning | ✅ Used by pentesters worldwide |
| **Docker SDK** | Container orchestration | ✅ Same as Kubernetes, Docker Swarm |
| **Redis** | Job queuing | ✅ Used by GitHub, Stack Overflow |
| **LangChain** | Agent orchestration | ✅ Enterprise AI framework |
| **FastAPI** | REST API | ✅ Used by Netflix, Uber |

**This is how real enterprises automate security remediation at scale.** 🚀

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


