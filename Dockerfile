# Multi-stage Dockerfile for RAVEN Backend API (Phase 1-7 Complete)
# 
# Unified Scanner-Mitigator with AI Agent Orchestration
# - Phase 1-4: Service unification, MitigationService, Redis job queuing
# - Phase 5-6: Agent registry with auto-registration at startup
# - Phase 7: Dynamic orchestration (parallel, conditional, adaptive workflows)
#
# Build stages:
# 1. Builder: Install dependencies and prepare environment
# 2. Final: Minimal runtime with non-root user and health checks

FROM python:3.13-slim as builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy project files
COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY settings.py .env.example ./

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -e . && \
    pip install --no-cache-dir gunicorn requests redis


# Development stage - with hot reload
FROM python:3.13-slim as development

# Build-time arguments for configuration
ARG UVICORN_HOST=0.0.0.0
ARG UVICORN_PORT=8000

# Convert to environment variables for runtime
ENV UVICORN_HOST=${UVICORN_HOST}
ENV UVICORN_PORT=${UVICORN_PORT}
ENV DEV_MODE=true

# Install runtime dependencies + dev tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    redis-tools \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder /app .

# Create non-root user for security
RUN useradd -m -u 1000 raven && \
    chown -R raven:raven /app

USER raven

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${UVICORN_PORT}/health || exit 1

EXPOSE ${UVICORN_PORT}

# Development mode: Start with --reload for hot reload
# Source code is mounted as volume from docker-compose.yml
CMD ["sh", "-c", "python -m uvicorn src.backend_api.app:app --host ${UVICORN_HOST} --port ${UVICORN_PORT} --reload"]


# Production stage - optimized and secure
FROM python:3.13-slim as production

# Build-time arguments for configuration
ARG UVICORN_HOST=0.0.0.0
ARG UVICORN_PORT=8000

# Convert to environment variables for runtime
ENV UVICORN_HOST=${UVICORN_HOST}
ENV UVICORN_PORT=${UVICORN_PORT}
ENV DEV_MODE=false

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    redis-tools \
    ca-certificates \
    gnupg \
    lsb-release \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null \
    && apt-get update && apt-get install -y --no-install-recommends docker-ce-cli \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder /app .

# Create non-root user for security
RUN useradd -m -u 1000 raven && \
    chown -R raven:raven /app

USER raven

# Health check: Verify backend is operational
# Checks both API health and job queue connectivity
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${UVICORN_PORT}/health || exit 1

# Expose FastAPI port (configurable via build arg)
EXPOSE ${UVICORN_PORT}

# Production mode: Start without --reload for better performance
# Features enabled at startup:
# - Phase 1-4: Redis job queue for async mitigation
# - Phase 5-6: Agent auto-registration (all 5 agents)
# - Phase 7: Dynamic workflow composition (parallel, conditional, adaptive)
# Host and port configurable via environment variables
CMD ["sh", "-c", "python -m uvicorn src.backend_api.app:app --host ${UVICORN_HOST} --port ${UVICORN_PORT}"]
