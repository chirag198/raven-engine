FROM debian:bookworm-slim

# ========================================
# SYSTEM PACKAGES
# ========================================
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 python3-pip python3-venv \
      curl ca-certificates procps \
      nmap sqlmap dirb \
      git perl \
      libnet-ssleay-perl libio-socket-ssl-perl liblwp-protocol-https-perl \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# ========================================
# INSTALL NIKTO (from GitHub)
# ========================================
RUN git clone https://github.com/sullo/nikto /opt/nikto
ENV PATH="/opt/nikto:${PATH}"

# ========================================
# PYTHON ENV
# ========================================
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip

COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install -r /tmp/requirements.txt

ENV PATH="/opt/venv/bin:${PATH}"

# ========================================
# APPLICATION FILES
# ========================================
WORKDIR /app

COPY app.py scanner.py ./
COPY scanners/ ./scanners/

# ========================================
# HEALTHCHECK + START
# ========================================
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/ || exit 1

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]