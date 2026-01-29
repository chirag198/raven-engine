# Multi-stage build for RAVEN Backend API
FROM python:3.13-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy project files
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
COPY settings.py .env .env.example ./

# Install Python dependencies
RUN pip install --no-cache-dir uv && \
    uv pip install --system -e . && \
    uv pip install --system gunicorn

# Final stage
FROM python:3.13-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy from builder
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder /app .

# Create non-root user
RUN useradd -m -u 1000 raven && \
    chown -R raven:raven /app

USER raven

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/ai-readiness || exit 1

# Expose port
EXPOSE 8000

# Run backend API
CMD ["python", "-m", "src.backend_api.app"]
