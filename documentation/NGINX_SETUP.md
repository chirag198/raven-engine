# Nginx Setup and Configuration

## Overview

Nginx acts as a **reverse proxy** in front of the RAVEN Engine backend API, providing:
- Load balancing across multiple backend instances
- SSL/TLS termination for HTTPS
- Connection pooling and buffering
- Request routing and filtering
- Monitoring and status endpoints

---

## Quick Start

### Start with Nginx

```bash
# Start all services including nginx
docker compose --profile demo --profile with-nginx up -d

# Verify nginx is running
curl http://localhost/health
```

### Access Services Through Nginx

- **Backend API (via Nginx)**: http://localhost (port 80)
- **Backend API (direct)**: http://localhost:8000
- **Health Check**: http://localhost/health
- **API Endpoints**: http://localhost/api/*

---

## Configuration

The nginx configuration (`nginx.conf`) includes:

### 1. **Reverse Proxy**
- Routes all requests to backend-api:8000
- Adds proper proxy headers (X-Real-IP, X-Forwarded-For)
- WebSocket support for future real-time features

### 2. **Load Balancing**
- Uses `least_conn` algorithm (sends requests to server with fewest connections)
- Health checks via `max_fails` and `fail_timeout`
- Connection keepalive pooling

### 3. **Performance Optimizations**
- Gzip compression for API responses
- Request buffering
- Sendfile for static content
- HTTP/2 support (HTTPS only)

### 4. **Timeouts**
- Standard requests: 300s (5 min)
- API endpoints: 600s (10 min) - for long-running scans
- Connection timeout: 60s

### 5. **Monitoring**
- Status endpoint: http://localhost/nginx-status (internal only)
- Detailed access logs with timing information

---

## Scaling Backend with Nginx

To scale the backend API horizontally:

### Step 1: Update docker-compose.yml

Add more backend instances:

```yaml
backend-api-1:
  # ... same config as backend-api
  container_name: raven-backend-api-1

backend-api-2:
  # ... same config as backend-api
  container_name: raven-backend-api-2
  ports:
    - "8001:8000"

backend-api-3:
  # ... same config as backend-api
  container_name: raven-backend-api-3
  ports:
    - "8002:8000"
```

### Step 2: Update nginx.conf

Add servers to the upstream block:

```nginx
upstream raven_backend {
    least_conn;

    server backend-api-1:8000 max_fails=3 fail_timeout=30s;
    server backend-api-2:8000 max_fails=3 fail_timeout=30s;
    server backend-api-3:8000 max_fails=3 fail_timeout=30s;

    keepalive 32;
}
```

### Step 3: Restart

```bash
docker compose --profile demo --profile with-nginx up -d --scale backend-api=3
```

---

## SSL/TLS Configuration (Production)

For production HTTPS:

### Step 1: Generate/Obtain SSL Certificates

```bash
# Self-signed (testing only)
mkdir -p ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout ssl/key.pem -out ssl/cert.pem

# Or use Let's Encrypt (production)
certbot certonly --standalone -d your-domain.com
```

### Step 2: Update docker-compose.yml

Mount SSL certificates:

```yaml
nginx:
  volumes:
    - ./nginx.conf:/etc/nginx/nginx.conf:ro
    - ./ssl:/etc/nginx/ssl:ro  # Add this line
```

### Step 3: Uncomment HTTPS Block in nginx.conf

Edit `nginx.conf` lines 116-153 (the commented HTTPS server block).

Update:
- `server_name` to your domain
- SSL certificate paths if needed

### Step 4: Enable HTTPS Redirect

Uncomment line 71 in nginx.conf:

```nginx
return 301 https://$host$request_uri;
```

### Step 5: Restart

```bash
docker compose --profile demo --profile with-nginx restart nginx
```

---

## Load Balancing Algorithms

Edit `nginx.conf` line 44 to change algorithm:

### Available Options:

```nginx
# Round Robin (default) - distribute evenly
upstream raven_backend {
    server backend-api:8000;
    server backend-api-2:8000;
}

# Least Connections (current) - send to server with fewest active connections
upstream raven_backend {
    least_conn;
    server backend-api:8000;
}

# IP Hash - same client always goes to same server (for session persistence)
upstream raven_backend {
    ip_hash;
    server backend-api:8000;
}

# Weighted - some servers get more traffic
upstream raven_backend {
    server backend-api:8000 weight=3;
    server backend-api-2:8000 weight=1;
}
```

---

## Monitoring Nginx

### View Access Logs

```bash
# Real-time logs
docker compose logs -f nginx

# Logs include timing information:
# - rt: request time
# - uct: upstream connect time
# - uht: upstream header time
# - urt: upstream response time
```

### Check Nginx Status

```bash
# From inside Docker network
docker compose exec backend-api curl http://nginx/nginx-status

# Output:
# Active connections: 5
# server accepts handled requests
#  100 100 250
# Reading: 0 Writing: 1 Waiting: 4
```

### Health Check

```bash
curl http://localhost/health
```

---

## Troubleshooting

### Issue: "502 Bad Gateway"

**Cause**: Backend API is not responding.

**Solution**:
```bash
# Check backend status
docker compose ps backend-api

# Check backend logs
docker compose logs backend-api

# Restart backend
docker compose restart backend-api
```

### Issue: "Connection refused"

**Cause**: Nginx can't reach backend-api container.

**Solution**:
```bash
# Verify network connectivity
docker compose exec nginx ping backend-api

# Check if backend is listening
docker compose exec backend-api netstat -tlnp | grep 8000
```

### Issue: Slow responses

**Cause**: Timeouts too short or backend overloaded.

**Solution**:
- Increase timeouts in nginx.conf (lines 87-89, 126-128)
- Scale backend instances
- Check backend performance

### Issue: SSL errors

**Cause**: Certificate issues or wrong paths.

**Solution**:
```bash
# Verify certificate files exist
docker compose exec nginx ls -la /etc/nginx/ssl/

# Test SSL configuration
docker compose exec nginx nginx -t

# Check nginx error logs
docker compose logs nginx | grep -i ssl
```

---

## Performance Tuning

### For High Traffic

Edit `nginx.conf`:

```nginx
events {
    worker_connections 4096;  # Increase from 1024
    use epoll;
    multi_accept on;
}

http {
    keepalive_timeout 30;     # Reduce from 65
    keepalive_requests 1000;  # Add this

    upstream raven_backend {
        least_conn;
        server backend-api:8000;
        keepalive 64;         # Increase from 32
    }
}
```

### For Low Latency

```nginx
http {
    tcp_nodelay on;
    tcp_nopush on;
    sendfile on;

    proxy_buffering off;  # Disable buffering
}
```

---

## Comparison: With vs Without Nginx

| Feature | Direct (port 8000) | Via Nginx (port 80) |
|---------|-------------------|---------------------|
| Load Balancing | ❌ No | ✅ Yes |
| SSL/TLS | ❌ No | ✅ Yes |
| Horizontal Scaling | ❌ Manual | ✅ Automatic |
| Connection Pooling | ❌ No | ✅ Yes |
| Request Filtering | ❌ No | ✅ Yes |
| Monitoring | ⚠️ Limited | ✅ Full |
| Compression | ❌ No | ✅ Yes |
| Caching | ❌ No | ✅ Optional |

---

## When to Use Nginx

### Use Nginx When:
- ✅ Running in production
- ✅ Need HTTPS/SSL termination
- ✅ Scaling backend horizontally (multiple instances)
- ✅ Need advanced routing/filtering
- ✅ Want connection pooling and performance optimization

### Skip Nginx When:
- ❌ Local development/testing
- ❌ Single backend instance with no scaling needs
- ❌ Don't need HTTPS
- ❌ Want simpler architecture

---

## Commands Reference

```bash
# Start with nginx
docker compose --profile demo --profile with-nginx up -d

# Start without nginx
docker compose --profile demo up -d

# Restart nginx only
docker compose restart nginx

# View nginx config
docker compose exec nginx cat /etc/nginx/nginx.conf

# Test nginx config
docker compose exec nginx nginx -t

# Reload nginx (no downtime)
docker compose exec nginx nginx -s reload

# View nginx logs
docker compose logs -f nginx

# Stop nginx
docker compose stop nginx
```

---

## Configuration Files

| File | Purpose |
|------|---------|
| `nginx.conf` | Main nginx configuration |
| `ssl/cert.pem` | SSL certificate (optional) |
| `ssl/key.pem` | SSL private key (optional) |

---

**Your nginx setup is now complete and ready to use!** 🎉
