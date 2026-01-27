FROM python:3.13-slim

# ========================================
# SYSTEM PACKAGES
# ========================================
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      curl ca-certificates procps \
      nmap sqlmap dirb \
      git perl \
      build-essential \
      libnet-ssleay-perl libio-socket-ssl-perl liblwp-protocol-https-perl \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# ========================================
# INSTALL NIKTO (from GitHub)
# ========================================
RUN git clone https://github.com/sullo/nikto /opt/nikto
ENV PATH="/opt/nikto:${PATH}"

# ========================================
# PYTHON ENV & DEPENDENCIES (uv, no requirements.txt)
# ========================================
RUN pip install --no-cache-dir uv && \
        uv pip install --no-cache-dir --system \
            fastapi==0.104.1 \
            uvicorn==0.24.0 \
            requests==2.31.0 \
            beautifulsoup4==4.12.2 \
            redis==5.0.1 \
            tabulate==0.9.0 \
            colorama==0.4.6 \
            python-dateutil==2.8.2

# ========================================
# APPLICATION FILES (PY + GO)
# ========================================
WORKDIR /app
COPY . .

# Create directory for mock data (will be mounted via volume)
RUN mkdir -p /app/mocks

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8100

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8100"]