# Hot Reload Development Mode Guide

## Overview

RAVEN Engine supports **hot reload** for rapid development using the `DEV_MODE` flag. When enabled, code changes are instantly reflected in running containers without rebuilding images.

---

## What is Hot Reload?

**Hot reload** = Automatic application restart when source code changes are detected.

### How It Works

```
Developer edits code → Filesystem detects change → Uvicorn reloads app → New code runs
```

**Time comparison:**
- ❌ **Without hot reload**: Edit → Rebuild image (2-5 min) → Restart container → Test
- ✅ **With hot reload**: Edit → Wait 1-2 seconds → Test

---

## Quick Start

### Step 1: Start Containers with Development Mode

```bash
# Start with hot reload enabled using dev override
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile demo up --build
```

### Step 2: Edit Code

```bash
# Edit any Python file in src/
code src/backend_api/routes.py
```

### Step 3: See Changes Instantly

```
# Container logs will show:
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Detected file change, reloading...
INFO:     Application startup complete.
```

Test your changes immediately - no rebuild needed!

---

## DEV_MODE: Production vs Development

| Feature | Production (DEV_MODE=false) | Development (DEV_MODE=true) |
|---------|----------------------------|----------------------------|
| **Dockerfile Stage** | `production` | `development` |
| **Uvicorn Command** | `uvicorn app:app` | `uvicorn app:app --reload` |
| **Source Volumes** | Not mounted | Mounted read-write |
| **Performance** | Optimized | Slower (file watching) |
| **Security** | Hardened | Relaxed |
| **ID Generation** | Manual (required) | Auto-generated |
| **Rebuild Required** | Yes | No |

---

## Technical Implementation

### 1. Multi-Stage Dockerfile

The `Dockerfile` has two build targets:

```dockerfile
# Development stage - with hot reload
FROM python:3.13-slim as development
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage - optimized
FROM python:3.13-slim as production
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 2. docker-compose.yml + docker-compose.dev.yml

**Production (docker-compose.yml):**
```yaml
backend-api:
  build:
    target: production  # Optimized build
  volumes:
    - ./output:/app/output  # Only essential mounts
```

**Development (docker-compose.dev.yml - override file):**
```yaml
backend-api:
  build:
    target: development  # Hot reload enabled
  environment:
    - DEV_MODE=true
  volumes:
    - ./src:/app/src  # Mount source for live editing
```

**Usage:**
```bash
# Production mode (default)
docker compose --profile demo up

# Development mode with hot reload
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile demo up --build
```

### 3. Hot Reload Mechanism

**Uvicorn's `--reload` flag:**
- Watches files in the application directory
- Detects changes using filesystem events (inotify on Linux)
- Gracefully restarts the worker process
- Keeps the same container running

---

## Services Supporting Hot Reload

When `DEV_MODE=true`, the following services enable hot reload:

| Service | Hot Reload | Volume Mount | Rebuild Required |
|---------|-----------|--------------|------------------|
| **backend-api** | ✅ Yes | `./src:/app/src` | No |
| **scanner-service** | ✅ Yes | `./scanner-service:/app` | No |
| **mitigator-service** | ✅ Yes | `./src:/app/src` | No |
| **redis** | ❌ N/A | - | No |
| **nginx** | ❌ No | Config only | Yes (config changes) |
| **target-machine** | ❌ No | - | Yes |

---

## Usage Examples

### Example 1: Developing API Endpoints

```bash
# 1. Enable dev mode
echo "DEV_MODE=true" >> .env

# 2. Start services
docker compose --profile demo up

# 3. Edit routes.py
code src/backend_api/routes.py
```

Add a new endpoint:

```python
@app.get("/api/test")
async def test_endpoint():
    return {"message": "New endpoint!"}
```

**Result:** Immediately available at `http://localhost:8000/api/test` (no rebuild!)

### Example 2: Debugging with Logs

```bash
# Watch logs in real-time
docker compose logs -f backend-api

# Make code change
# Logs will show:
# INFO: Detected file change: src/backend_api/routes.py
# INFO: Reloading...
# INFO: Application startup complete
```

### Example 3: Testing Agent Changes

```bash
# Edit agent implementation
code src/common/agents/implementations.py

# Test immediately
curl -X POST http://localhost:8000/api/mitigate \
  -H "Content-Type: application/json" \
  -d '{"vulnerability_id": "test"}'
```

---

## Troubleshooting

### Issue: Changes not detected

**Possible causes:**
1. File not in mounted volume
2. DEV_MODE not set
3. Docker volume caching issues

**Solutions:**
```bash
# 1. Check if DEV_MODE is set
docker compose exec backend-api env | grep DEV_MODE

# 2. Check volume mounts
docker compose exec backend-api ls -la /app/src

# 3. Restart container
docker compose restart backend-api

# 4. Force rebuild
docker compose --profile demo up --build --force-recreate
```

### Issue: "File not found" errors

**Cause:** Volume mount syntax error or file deleted.

**Solution:**
```bash
# Check volume mounts in docker-compose.yml
docker compose config | grep -A 5 "volumes:"

# Verify files exist on host
ls -la src/backend_api/
```

### Issue: Slow reload times

**Causes:**
- Large project with many files
- Docker Desktop on Windows/Mac (slower I/O)
- Too many file watchers

**Solutions:**
```bash
# 1. Exclude unnecessary directories from Uvicorn watch
# Edit Dockerfile development stage:
CMD ["uvicorn", "app:app", "--reload", "--reload-exclude", "*.log"]

# 2. Increase inotify watchers (Linux only)
echo fs.inotify.max_user_watches=524288 | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

### Issue: Permission errors

**Cause:** File ownership mismatch between host and container.

**Solution:**
```bash
# Fix permissions (Linux/Mac)
sudo chown -R $(id -u):$(id -g) src/

# Or run container as root (not recommended)
docker compose exec --user root backend-api chown -R raven:raven /app
```

---

## Performance Considerations

### Development (DEV_MODE=true)

**Pros:**
- ✅ Instant feedback loop
- ✅ No rebuilds = faster iteration
- ✅ Better debugging experience

**Cons:**
- ❌ ~10-20% slower response times (file watching overhead)
- ❌ Memory overhead from reload mechanism
- ❌ Not suitable for load testing

### Production (DEV_MODE=false)

**Pros:**
- ✅ Optimized performance
- ✅ Smaller image size
- ✅ Better security (no source mounts)

**Cons:**
- ❌ Requires rebuild for every change
- ❌ Slower development cycle

---

## Best Practices

### ✅ Do This

1. **Use DEV_MODE for local development**
   ```bash
   DEV_MODE=true docker compose --profile demo up
   ```

2. **Keep .env in .gitignore**
   ```bash
   echo ".env" >> .gitignore
   ```

3. **Use .env.example for team standards**
   ```bash
   cp .env.example .env
   # Edit .env with your preferences
   ```

4. **Watch specific logs during development**
   ```bash
   docker compose logs -f backend-api | grep -i "error\|reload"
   ```

5. **Commit with DEV_MODE=false**
   ```bash
   # Before committing, test in production mode
   DEV_MODE=false docker compose --profile demo up --build
   ```

### ❌ Don't Do This

1. **Never use DEV_MODE=true in production**
   - Security risk (source code accessible)
   - Performance degradation
   - Unpredictable behavior

2. **Don't commit .env file**
   - Contains secrets and API keys
   - Each developer has different config

3. **Don't edit files inside containers**
   ```bash
   # ❌ Wrong
   docker compose exec backend-api vi /app/src/app.py

   # ✅ Correct
   code src/backend_api/app.py
   ```

4. **Don't mount entire project root**
   - Unnecessary files (node_modules, __pycache__)
   - Slower reload times
   - Only mount what you need (src/)

---

## Advanced Configuration

### Custom Reload Directories

Edit Dockerfile development stage:

```dockerfile
CMD ["sh", "-c", "python -m uvicorn src.backend_api.app:app \
    --host ${UVICORN_HOST} \
    --port ${UVICORN_PORT} \
    --reload \
    --reload-dir /app/src \
    --reload-exclude '*.pyc' \
    --reload-exclude '__pycache__'"]
```

### Conditional Environment Variables

In `.env`:

```bash
# Enable extra logging in dev mode
DEV_MODE=true
LOG_LEVEL=${DEV_MODE:+DEBUG}  # DEBUG if DEV_MODE set, else INFO
```

### Multiple Development Profiles

Create `.env.dev` and `.env.prod`:

```bash
# Start with dev config
docker compose --env-file .env.dev --profile demo up

# Start with prod config
docker compose --env-file .env.prod --profile demo up
```

---

## Comparison: Hot Reload vs Traditional Development

### Traditional Workflow (Without Hot Reload)

```
1. Edit code                              Time: 10s
2. Stop containers                        Time: 5s
3. Rebuild images:
   - docker compose build backend-api     Time: 2-5 min
4. Start containers                       Time: 10-30s
5. Test changes                           Time: 5s
6. Find bug, repeat...
---
Total per iteration: 3-6 minutes
```

### Hot Reload Workflow (With DEV_MODE=true)

```
1. Edit code                              Time: 10s
2. Uvicorn auto-reloads                   Time: 1-2s
3. Test changes                           Time: 5s
4. Find bug, repeat...
---
Total per iteration: 15-20 seconds
```

**Productivity gain:** 10-20x faster iteration!

---

## Commands Reference

```bash
# Start in production mode (default)
docker compose --profile demo up

# Start with hot reload (development)
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile demo up --build

# Build and start fresh
docker compose --profile demo up --build

# Watch logs
docker compose logs -f backend-api

# Check reload status
docker compose exec backend-api ps aux | grep uvicorn

# Restart single service
docker compose restart backend-api

# Stop all
docker compose down

# Force rebuild
docker compose --profile demo up --build --force-recreate
```

---

## FAQ

**Q: How do I enable hot reload?**
A: Use the development compose file:
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile demo up --build
```

**Q: Can I use hot reload for production deployments?**
A: **NO.** Hot reload is ONLY for development. Use the default `docker compose --profile demo up` in production.

**Q: Why are my changes not showing up?**
A: Check these:
1. You're using the dev compose file (`-f docker-compose.dev.yml`)
2. File is in mounted volume (./src/)
3. Container logs show "Detected file change"
4. No syntax errors in code

**Q: Is hot reload available on Windows?**
A: Yes, but file watching may be slower due to Docker Desktop file sharing. Consider using WSL2 for better performance.

**Q: Can I hot reload Dockerfile changes?**
A: No. Dockerfile changes require rebuild:
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile demo up --build
```

**Q: Does hot reload work with breakpoint debugging?**
A: Yes, but you need to attach debugger to the reloaded process. Use `debugpy` with remote debugging in dev mode.

---

## Summary

| Aspect | Details |
|--------|---------|
| **Flag** | `DEV_MODE=true` in .env |
| **Mechanism** | Uvicorn `--reload` + volume mounts |
| **Supported Services** | backend-api, scanner-service, mitigator-service |
| **Rebuild Required** | Only when changing DEV_MODE or Dockerfile |
| **Production Use** | ❌ Never |
| **Performance Impact** | ~10-20% slower (acceptable in dev) |

**Hot reload makes development 10-20x faster!** ✨

Enable it for development, disable it for production. Simple as that.
