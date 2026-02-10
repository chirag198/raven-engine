# Scanner Service - Isolated Container for Security Tools
# Contains: nmap, nikto, and other security scanning tools
# Runs on isolated Docker network with no outbound internet access

FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# ============================================================================
# Install Security Scanning Tools
# ============================================================================
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Network scanning
    nmap \
    # Web vulnerability scanning
    nikto \
    # Utilities
    curl \
    wget \
    netcat-openbsd \
    net-tools \
    iputils-ping \
    dnsutils \
    whois \
    telnet \
    python3 \
    python3-pip \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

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
# Install Python Dependencies
# ============================================================================
RUN pip3 install --no-cache-dir \
    fastapi \
    uvicorn \
    pydantic \
    python-multipart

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

# Install Python requirements
RUN pip3 install --no-cache-dir -r /app/requirements.txt

USER scanner

# ============================================================================
# Health Check - Verify Scanner Service is Ready
# ============================================================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8100/health || exit 1

# ============================================================================
# Expose Scanner Service Port
# ============================================================================
EXPOSE 8100

# ============================================================================
# Start Scanner Service
# ============================================================================
# Runs FastAPI service for executing scans via HTTP API
# Network isolation: Only accessible via docker network, not localhost
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100"]
