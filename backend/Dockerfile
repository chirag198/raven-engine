FROM kalilinux/kali-rolling

# Use reliable Cloudflare-backed mirror
RUN sed -i 's|http://http.kali.org/kali|http://archive-4.kali.org/kali|g' /etc/apt/sources.list || true

# Install Python, nmap, and essentials
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 \
      python3-venv \
      python3-pip \
      nmap \
      nikto \
      sqlmap \
      dirb \
      curl \
      ca-certificates \
      && rm -rf /var/lib/apt/lists/*

# Create virtual environment and install Python packages
RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip nmap ca-certificates && \
    python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir \
      fastapi \
      uvicorn \
      requests \
      beautifulsoup4 && \
    rm -rf /var/lib/apt/lists/*

# Add venv to PATH
ENV PATH="/opt/venv/bin:${PATH}"

WORKDIR /app

# Copy application files
COPY app.py scanner.py ./
COPY scanners/ ./scanners/

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]