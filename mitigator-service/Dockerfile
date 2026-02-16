# Mitigator Service - Isolated Container for Vulnerability Remediation
# Executes AI-driven vulnerability mitigation workflows
# Leverages LangChain agents for automated code fixes

FROM python:3.13-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ============================================================================
# Install System Dependencies
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Build tools
    build-essential \
    git \
    # Utilities
    curl \
    wget \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# Install uv for fast Python package management
# ============================================================================
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# ============================================================================
# Create Non-Root User
# ============================================================================
RUN useradd -m -u 1000 mitigator && \
    mkdir -p /app /tmp/mitigations && \
    chown -R mitigator:mitigator /app /tmp/mitigations

WORKDIR /app

# ============================================================================
# Copy Source Code from Host
# ============================================================================
# Copy the entire project structure needed for mitigation
COPY --chown=mitigator:mitigator src/ /app/src/
COPY --chown=mitigator:mitigator mitigator-service/requirements.txt /app/requirements.txt
COPY --chown=mitigator:mitigator mitigator-service/app.py /app/app.py
COPY --chown=mitigator:mitigator settings.py /app/settings.py

# Copy root pyproject.toml for package versions
COPY --chown=mitigator:mitigator pyproject.toml /app/pyproject.toml
COPY --chown=mitigator:mitigator README.md /app/README.md

# ============================================================================
# Install Python Dependencies
# ============================================================================
# Install dependencies from root pyproject.toml using uv
RUN uv pip install --system --no-cache .

USER mitigator

# ============================================================================
# Health Check - Verify Mitigator Service is Ready
# ============================================================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8200/health || exit 1

# ============================================================================
# Expose Mitigator Service Port
# ============================================================================
# NOTE: This EXPOSE is for documentation only.
# Port is NOT mapped to host in docker-compose.yml
# Only accessible from within Docker network (raven-network)
EXPOSE 8200

# ============================================================================
# Start Mitigator Service
# ============================================================================
# Runs FastAPI service for executing mitigation workflows
# Network isolation: Only accessible via docker network
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8200"]
