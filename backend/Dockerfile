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
      build-essential \
      libnet-ssleay-perl libio-socket-ssl-perl liblwp-protocol-https-perl \
      && apt-get clean \
      && rm -rf /var/lib/apt/lists/*

# ========================================
# INSTALL GOLANG
# ========================================
RUN curl -OL https://golang.org/dl/go1.22.0.linux-amd64.tar.gz && \
    tar -C /usr/local -xzf go1.22.0.linux-amd64.tar.gz && \
    rm go1.22.0.linux-amd64.tar.gz
ENV PATH="/usr/local/go/bin:${PATH}"

# ========================================
# INSTALL NIKTO (from GitHub)
# ========================================
RUN git clone https://github.com/sullo/nikto /opt/nikto
ENV PATH="/opt/nikto:${PATH}"

# ========================================
# PYTHON ENV & DEPENDENCIES
# ========================================
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip
COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install -r /tmp/requirements.txt
ENV PATH="/opt/venv/bin:${PATH}"

# ========================================
# APPLICATION FILES (PY + GO)
# ========================================
WORKDIR /app
COPY . .

# Create directory for mock data (will be mounted via volume)
RUN mkdir -p /app/mocks

# ========================================
# BUILD GOLANG SERVICE
# ========================================
RUN cd go_middleware && go build -o /app/middleware

# ========================================
# CREATE START SCRIPT (Simple approach)
# ========================================
RUN printf '#!/bin/bash\n\
echo "🚀 Starting BlackFlag Services..."\n\
echo "===================================="\n\
\n\
# Start Python FastAPI backend\n\
echo "Starting Python FastAPI backend..."\n\
cd /app && /opt/venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 &\n\
FASTAPI_PID=$!\n\
echo "✅ Python scanner started on port 8000 (PID: $FASTAPI_PID)"\n\
\n\
# Wait for backend to be ready\n\
sleep 5\n\
\n\
# Check if FastAPI started successfully\n\
if ! kill -0 $FASTAPI_PID 2>/dev/null; then\n\
    echo "❌ FastAPI failed to start"\n\
    exit 1\n\
fi\n\
\n\
# Start Go middleware\n\
echo "Starting Go middleware..."\n\
/app/middleware &\n\
GO_PID=$!\n\
echo "✅ Go middleware started on port 5000 (PID: $GO_PID)"\n\
\n\
# Wait for middleware to be ready\n\
sleep 3\n\
\n\
# Check if Go middleware started successfully\n\
if ! kill -0 $GO_PID 2>/dev/null; then\n\
    echo "❌ Go middleware failed to start"\n\
    exit 1\n\
fi\n\
\n\
# Start Pinger Service\n\
echo "Starting Pinger Service..."\n\
cd /app && /opt/venv/bin/python -m pinger.pinger_service &\n\
PINGER_PID=$!\n\
echo "✅ Pinger service started (PID: $PINGER_PID)"\n\
\n\
echo "🚀 All services started successfully!"\n\
echo "===================================="\n\
echo "FastAPI Backend: http://localhost:8000"\n\
echo "Go Middleware: http://localhost:5000"\n\
echo "===================================="\n\
\n\
# Wait for all background processes\n\
wait\n' > /start.sh && chmod +x /start.sh

# Verify the script was created
RUN ls -la /start.sh && head -5 /start.sh

EXPOSE 5000
EXPOSE 8000

CMD ["/start.sh"]