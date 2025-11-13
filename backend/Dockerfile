FROM kalilinux/kali-rolling

# Use multiple mirrors for reliability
RUN echo "deb http://http.kali.org/kali kali-rolling main non-free contrib" > /etc/apt/sources.list && \
    echo "deb http://archive-4.kali.org/kali kali-rolling main non-free contrib" >> /etc/apt/sources.list

# ========================================
# SYSTEM PACKAGES (CHANGES RARELY)
# ========================================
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

# ========================================
# PYTHON ENVIRONMENT (CHANGES RARELY)
# ========================================
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip

# Copy requirements first (for better caching)
COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

# Add venv to PATH
ENV PATH="/opt/venv/bin:${PATH}"

# ========================================
# APPLICATION SETUP (CHANGES OFTEN)
# ========================================
WORKDIR /app

# Copy application files (this layer will rebuild when code changes)
COPY app.py scanner.py ./
COPY scanners/ ./scanners/

# Add health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/ || exit 1

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]