# Scanner Service

**Isolated Docker Container with Security Scanning Tools**

## Overview

The Scanner Service is a dedicated, isolated container that runs security scanning tools on a private Docker network. **All new scanning tools (e.g. CodeQL) are installed in this image only**—not on the backend or host. This design provides:

- **Tool Isolation**: All security tools (nmap, nikto, CodeQL) run in this container
- **Network Isolation**: No direct access from localhost (security best practice)
- **No Internet Access**: Runs on isolated Docker network with no outbound connectivity
- **API-First**: All scanning operations via HTTP REST API
- **Testability**: Clean separation between target machine and scanning tools

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Network (Isolated)                │
│                      (No Internet Access)                   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────────┐  ┌──────────────────┐             │
│  │  Backend API         │  │ Scanner Service  │             │
│  │  (RAVEN)             │  │ (nmap, nikto)    │             │
│  └──────────────────────┘  └──────────────────┘             │
│           │                        │                        │
│           └────────────┬───────────┘                        │
│                        │                                    │
│                        v                                    │
│           ┌──────────────────────┐                          │
│           │  Target Machine      │                          │
│           │  (Apache, MySQL, ...)│                          │
│           └──────────────────────┘                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Building the Scanner Service

### Build Image

```bash
docker build -t raven-scanner:latest ./scanner-service
```

### Build with Docker Compose

```bash
docker compose build scanner-service
```

## Running

### With Docker Compose (Recommended for Local Development)

Start demo environment (Backend + Scanner + Target):

```bash
docker compose --profile demo up
```

Or individually:

```bash
# Start scanner service only
docker compose up -d scanner-service

# Start target machine only  
docker compose up -d target-machine

# Start backend
./dev.sh start
```

### Configuration

Environment variables in `.env`:

```bash
# Scanner Service Endpoint
SCANNER_SERVICE_URL=http://scanner-service:8100  # Docker
SCANNER_SERVICE_URL=http://localhost:8100         # Local dev
```

## API Endpoints

### Health Check

```bash
curl http://localhost:8100/health
```

Response:

```json
{
  "status": "healthy",
  "timestamp": "2026-02-09T10:30:00",
  "version": "2.0.0",
  "tools": {
    "nmap": true,
    "nikto": true,
    "netcat": true
  }
}
```

### nmap Scan

```bash
curl -X POST http://localhost:8100/scan/nmap \
  -H "Content-Type: application/json" \
  -d '{
    "target": "target-machine",
    "scan_type": "quick"
  }'
```

Scan types: `quick`, `full`, `vuln`

### nikto Scan

```bash
curl -X POST http://localhost:8100/scan/nikto \
  -H "Content-Type: application/json" \
  -d '{
    "target": "target-machine",
    "port": 80
  }'
```

### Port Check

```bash
curl -X POST http://localhost:8100/check/port?target=target-machine&port=80
```

### Service Info

```bash
curl http://localhost:8100/info
```

## Tools Included

- **nmap** - Network/port scanning and service detection
- **nikto** - Web server vulnerability scanning
- **netcat** - Port connectivity checking and more
- **Various utilities** - curl, wget, dig, whois, telnet, etc.

## Security

### Network Isolation

- Runs on private Docker bridge network
- No outbound internet access (container isolation)
- Only accessible via Docker network, not localhost
- Port 8100 exposed only to `127.0.0.1` (safe from external access)

### Capabilities

- `NET_RAW` dropped for additional security
- Runs as non-root user (uid 1000)
- Read-only filesystem where possible

## Troubleshooting

### Scanner Service Not Responding

```bash
# Check if container is running
docker ps | grep scanner

# Check logs
docker logs raven-scanner-service

# Check health
curl http://localhost:8100/health
```

### Tools Not Found

```bash
# Test tool availability from container
docker exec raven-scanner-service which nmap
docker exec raven-scanner-service nikto -Version
```

### Network Issues

```bash
# Check network connectivity from backend to scanner
docker exec raven-backend-api curl http://scanner-service:8100/health

# Check DNS resolution
docker exec raven-backend-api nslookup scanner-service
```

## Development

### Rebuilding After Changes

```bash
docker compose build --no-cache scanner-service
docker compose up -d scanner-service
```

### Adding New Tools

Edit `scanner-service/Dockerfile`:

```dockerfile
RUN apt-get install -y \
    # Add new tool here
    new-tool-name
```

Then rebuild:

```bash
docker compose build --no-cache scanner-service
```

## Local Development (Not Running Scanning Tools on Host)

If you want to run the Backend without Docker:

1. Install and start Redis locally:

   ```bash
   redis-server
   ```

2. Start Scanner Service in Docker:

   ```bash
   docker run -d -p 8100:8100 raven-scanner:latest
   ```

3. Set environment variables:

   ```bash
   export SCANNER_SERVICE_URL=http://localhost:8100
   export REDIS_HOST=localhost
   ```

4. Start Backend:

   ```bash
   ./dev.sh start
   ```

## References

- [nmap Documentation](https://nmap.org/book/man.html)
- [nikto GitHub](https://github.com/sullo/nikto)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
