FROM python:3.13-slim

# ========================================
# SYSTEM PACKAGES
# ========================================
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      curl ca-certificates procps \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# ========================================
# PYTHON ENV & DEPENDENCIES (uv, no requirements.txt)
# ========================================
WORKDIR /app
RUN pip install --no-cache-dir uv && \
        uv pip install --no-cache-dir --system \
            requests==2.31.0 \
            redis==5.0.1 \
            colorama==0.4.6 \
            tabulate==0.9.0
COPY . .

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

CMD ["python", "-m", "pinger.pinger_service"]
