# Docker Compose Profiles Guide

This document explains how to use RAVEN Engine in different modes using Docker Compose profiles.

## Quick Start

### 1. Demo Mode (Internal Testing)
```bash
docker compose --profile demo up --build
```

**What it does:**
- ✅ Starts backend-api (port 8000)
- ✅ Starts redis (localhost:6379)
- ✅ Starts scanner-service (internal only)
- ✅ Starts target-machine (vulnerable test system)
- ✅ Starts mitigator-service (internal only)

**Network Configuration:**
- Scanner is **ISOLATED** - can only scan `raven-target` container
- Mitigator is **ISOLATED** - no external package/Git access
- All services communicate within `raven-network`
- No external network access for scanner/mitigator/target
- Perfect for testing and demonstrations

**Use Case:**
Testing vulnerability scanning and mitigation workflows on the included vulnerable target machine.

---

### 2. Production Mode (External Scanning & Remediation)
```bash
# With both scanner and mitigator
docker compose --profile with-scanners --profile with-mitigator up --build

# Scanner only
docker compose --profile with-scanners up --build

# Mitigator only
docker compose --profile with-mitigator up --build
```

**What it does:**
- ✅ Starts backend-api (port 8000)
- ✅ Starts redis (localhost:6379)
- ✅ Starts scanner-service-prod (with external network access)
- ✅ Starts mitigator-service-prod (with external network access)

**Network Configuration:**
- Scanner can reach **EXTERNAL systems** outside Docker network
- Scanner has network capabilities (`NET_RAW`, `NET_ADMIN`) for nmap/nikto
- Mitigator can access **external resources**:
  - Package registries (npm, PyPI, Maven, etc.)
  - Git repositories (GitHub, GitLab, etc.)
  - Vulnerability databases (NVD, CVE, etc.)
  - Patch sources and security advisories
- Uses public DNS (8.8.8.8, 8.8.4.4) for external name resolution
- Still integrated with backend-api for job management

**Use Case:**
- Scanning real production systems, external IPs, or networks
- Generating patches that require external dependency downloads
- Accessing vulnerability information from external databases
- Real-world vulnerability remediation workflows

**Example Requests:**
```bash
# Scan external IP
curl -X POST http://localhost:8000/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "192.168.1.100", "scan_type": "nmap"}'

# Scan external domain
curl -X POST http://localhost:8000/scan \
  -H "Content-Type: application/json" \
  -d '{"target": "example.com", "scan_type": "nmap"}'

# Mitigate vulnerability with external package access
curl -X POST http://localhost:8000/mitigate \
  -H "Content-Type: application/json" \
  -d '{"vulnerability_id": "CVE-2024-1234", "project_path": "/path/to/project"}'
```

---

### 3. Minimal Mode (Backend Only)
```bash
docker compose up
```

**What it does:**
- ✅ Starts backend-api (port 8000)
- ✅ Starts redis (localhost:6379)

**Use Case:**
Development mode when you only need the API and job queue.

---

### 4. With Nginx (Optional)
```bash
docker compose --profile with-nginx up
```

**What it does:**
- ✅ Starts backend-api, redis
- ✅ Starts nginx reverse proxy (ports 80/443)

**Use Case:**
Production deployment with SSL termination and reverse proxy.

---

## Profile Combinations

You can combine profiles:

```bash
# Demo + Nginx
docker compose --profile demo --profile with-nginx up

# Production scanner + Mitigator + Nginx
docker compose --profile with-scanners --profile with-mitigator --profile with-nginx up
```

---

## Service Access Points

### Backend API
- **URL:** `http://localhost:8000`
- **Docs:** `http://localhost:8000/docs`
- **Health:** `http://localhost:8000/health`

### Redis (Debug Only)
- **Host:** `localhost:6379`
- **Access:** `redis-cli -h localhost -p 6379`

### Scanner Service
- **Demo Mode:** Only accessible from within `raven-network`
- **Production Mode:** Only accessible from backend-api (not exposed to host)

### Mitigator Service
- **Demo Mode:** Only accessible from within `raven-network`
- **Production Mode:** Only accessible from backend-api (not exposed to host)

### Target Machine (Demo Only)
- **Container:** `raven-target`
- **From Scanner:** `nmap raven-target` or `nikto -h http://raven-target`

---

## Network Architecture

### Demo Mode
```
┌────────────────────────────────────────────────────┐
│            raven-network (isolated)                │
│                                                    │
│  ┌──────────┐  ┌─────────┐  ┌────────┐           │
│  │ scanner  │→ │ target  │←│backend │╌╌╌╌╌╌╌╌╌╌→ Host Network
│  │isolated  │  │ machine │  │  api   │           (Ollama LLM)
│  └──────────┘  └─────────┘  └───┬────┘           │
│                                  │                 │
│  ┌──────────┐              ┌────┴────┐           │
│  │mitigator │╌╌╌╌╌╌╌╌╌╌╌╌→│  redis  │           │
│  │ service  │  API calls   └─────────┘           │
│  └────┬─────┘                                     │
│       │                                           │
│       └──────────────────────────→ Host Network  │
│            Access to Ollama       (LLM)          │
└────────────────────────────────────────────────────┘

Security Model:
- Scanner: ISOLATED (no external access)
- Target: ISOLATED (only internal Docker network)
- Backend API: Can access host (for Ollama/LLM)
- Mitigator: Can access host (for LLM agents)
```

### Production Mode
```
┌────────────────────────────────────────────────────┐
│           raven-network + default                  │
│                                                    │
│  ┌──────────┐                         ┌────────┐  │
│  │ scanner  │╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌→│backend │←──── Host (port 8000)
│  │ (prod)   │  API calls              │  api   │  │
│  └────┬─────┘                         └───┬────┘  │
│       │                                   │        │
│       │ External Networks           ┌─────┴────┐  │
│       ↓                             │  redis   │  │
│  [Internet/External IPs]            └──────────┘  │
│       ↑                                   ↑        │
│       │                                   │        │
│  ┌────┴─────┐  External Resources        │        │
│  │mitigator │  (packages, Git repos) ╌╌╌╌┘        │
│  │ (prod)   │                                      │
│  └──────────┘                                      │
└────────────────────────────────────────────────────┘
```

---

## Environment Variables

Create a `.env` file in the root directory:

```bash
# Development Mode
DEV_MODE=false

# LLM Configuration
LLM_PROVIDER=auto
LLM_MODEL=mistral
OLLAMA_ENDPOINT=http://host.docker.internal:11434

# API Keys (optional)
OPENAI_API_KEY=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=

# Target Configuration (demo mode)
TARGET_CONTAINER_NAME=raven-target
TARGET_APACHE_PORT=80
TARGET_MYSQL_PORT=3306
TARGET_RANDOM_PORT_MIN=20000
TARGET_RANDOM_PORT_MAX=60000
TARGET_MIN_RANDOM_PORTS=3
TARGET_MAX_RANDOM_PORTS=7
```

---

## Security Notes

### Demo Mode
- ✅ **Scanner is ISOLATED** - cannot reach external networks
  - Only scans internal Docker network (target-machine)
  - Threat tools (nmap, nikto) contained within Docker network
  
- ⚠️ **Backend API can access host** - needed for Ollama/LLM
  - Connects to `http://host.docker.internal:11434` for LLM
  - Required for mitigation agents to function
  - Only accessible from Docker network to host, not vice versa
  
- ⚠️ **Mitigator can access host** - for LLM agents
  - Agents use LLM through backend-api calls
  - Cannot directly access external networks
  - Isolated from production systems
  
- ✅ **Target machine is secure** - only accessible from Docker network

### Production Mode
- ⚠️ **Scanner** has full network capabilities
  - Can scan external systems/IPs
  - Use responsibly - only scan systems you have permission to test
  - Firewall rules recommended to restrict access
  
- ⚠️ **Mitigator** has external network access
  - Can download packages from public registries
  - Can clone Git repositories
  - Access to vulnerability databases
  - Both still not exposed to host machine
  
- ✅ **All services remain unexposed to localhost**
- ✅ All access through backend-api only

---

## Troubleshooting

### Check running services
```bash
docker compose ps
```

### View logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f scanner-service
docker compose logs -f mitigator-service
docker compose logs -f backend-api
```

### Test scanner connectivity

**Demo Mode (internal):**
```bash
# Should work - internal target
docker exec raven-scanner-service nmap -p 20000-60000 raven-target

# Should fail - no external access
docker exec raven-scanner-service ping -c 2 8.8.8.8
```

**Production Mode (external):**
```bash
# Should work - external scanning
docker exec raven-scanner-service-prod nmap -p 80,443 example.com

# Should work - internet access
docker exec raven-scanner-service-prod ping -c 2 8.8.8.8
```

### Test mitigator connectivity

**Demo Mode (isolated):**
```bash
# Should fail - no external access
docker exec raven-mitigator-service curl -I https://pypi.org

# Should work - internal API calls
docker exec raven-mitigator-service curl http://localhost:8200/health
```

**Production Mode (external):**
```bash
# Should work - can access package registries
docker exec raven-mitigator-service-prod curl -I https://pypi.org

# Should work - can access Git repos
docker exec raven-mitigator-service-prod curl -I https://github.com

# Should work - can resolve external DNS
docker exec raven-mitigator-service-prod nslookup github.com
```

### Rebuild after changes
```bash
docker compose --profile demo down
docker compose --profile demo up --build
```

---

## Additional Resources

- Main README: [README.md](README.md)
- Documentation: [DOCUMENTATION.md](DOCUMENTATION.md)
- DIAL Integration: [documentation/DIAL_INTEGRATION.md](documentation/DIAL_INTEGRATION.md)
