# Scanner Service - Isolated Container for Security Tools
# Contains: nmap, nikto, and other security scanning tools
# Runs on isolated Docker network with no outbound internet access

FROM python:3.13-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ============================================================================
# Install Security Scanning Tools
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Network scanning
    nmap \
    # Utilities
    curl \
    wget \
    netcat-openbsd \
    net-tools \
    iputils-ping \
    dnsutils \
    whois \
    telnet \
    # Build tools (needed for some Python packages)
    build-essential \
    git \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

# ============================================================================
# Install Nikto (Web vulnerability scanner) from GitHub
# ============================================================================
RUN git clone --depth 1 https://github.com/sullo/nikto /opt/nikto \
    && ln -sf /opt/nikto/program/nikto.pl /usr/local/bin/nikto \
    && chmod +x /opt/nikto/program/nikto.pl

# ============================================================================
# Install uv for fast Python package management
# ============================================================================
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# ============================================================================
# Install CodeQL CLI (code scan tool - scanner image only)
# ============================================================================
# CodeQL bundle: CLI + queries; download at build time (runtime has no network)
ARG CODEQL_BUNDLE_VERSION=codeql-bundle-v2.24.1
RUN wget -q "https://github.com/github/codeql-action/releases/download/${CODEQL_BUNDLE_VERSION}/codeql-bundle-linux64.tar.gz" -O /tmp/codeql.tar.gz \
    && tar -xzf /tmp/codeql.tar.gz -C /opt \
    && rm /tmp/codeql.tar.gz \
    && CODEQL_DIR="$(ls -d /opt/codeql* 2>/dev/null | head -1)" \
    && mv "$CODEQL_DIR" /opt/codeql-bundle \
    && ln -sf /opt/codeql-bundle/codeql /usr/local/bin/codeql
ENV PATH="/opt/codeql-bundle:$PATH"

# ============================================================================
# Create Non-Root User
# ============================================================================
RUN useradd -m -u 1000 scanner && \
    mkdir -p /app /tmp/scans && \
    chown -R scanner:scanner /app /tmp/scans

WORKDIR /app

# Copy application files
COPY scanner-service/app.py /app/app.py
COPY scanner-service/requirements.txt /app/requirements.txt

# Copy root pyproject.toml for package versions
COPY pyproject.toml /app/pyproject.toml
COPY README.md /app/README.md

# ============================================================================
# Install Python Dependencies
# ============================================================================
# Install dependencies from root pyproject.toml using uv
RUN uv pip install --system --no-cache .

USER scanner

# ============================================================================
# Health Check - Verify Scanner Service is Ready
# ============================================================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8100/health || exit 1

# ============================================================================
# Expose Scanner Service Port
# ============================================================================
# NOTE: This EXPOSE is for documentation only.
# Port is NOT mapped to host in docker-compose.yml
# Only accessible from within Docker network (raven-network)
EXPOSE 8100

# ============================================================================
# Start Scanner Service
# ============================================================================
# Runs FastAPI service for executing scans via HTTP API
# Network isolation: Only accessible via docker network, not localhost
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100"]
