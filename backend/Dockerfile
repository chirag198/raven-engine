FROM kalilinux/kali-rolling

# Use multiple mirrors for reliability
RUN echo "deb http://http.kali.org/kali kali-rolling main non-free contrib" > /etc/apt/sources.list && \
    echo "deb http://archive-4.kali.org/kali kali-rolling main non-free contrib" >> /etc/apt/sources.list

# Update and install tools with better error handling
RUN apt-get update --fix-missing && \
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
      procps \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# Create virtual environment and install Python packages
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/venv/bin/pip install --no-cache-dir \
      fastapi==0.104.1 \
      uvicorn==0.24.0 \
      requests==2.31.0 \
      beautifulsoup4==4.12.2

# Add venv to PATH
ENV PATH="/opt/venv/bin:${PATH}"

WORKDIR /app

# Copy application files
COPY app.py scanner.py ./
COPY scanners/ ./scanners/

# Add health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/ || exit 1

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]