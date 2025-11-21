FROM debian:bookworm-slim
FROM debian:bookworm-slim

# ========================================
# SYSTEM PACKAGES
# SYSTEM PACKAGES
# ========================================
RUN apt-get update && \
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
# PYTHON ENV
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

# ========================================
# BUILD GOLANG SERVICE
# ========================================
RUN cd go_middleware && go build -o /app/middleware


# ========================================
# START SCRIPT
# ========================================
RUN echo '#!/bin/bash\n\
/opt/venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 &\n\
echo "Python scanner started on port 8000"\n\
sleep 2\n\
echo "Starting Go middleware on port 5000"\n\
/app/middleware\n\
' > /start.sh && chmod +x /start.sh

EXPOSE 5000
EXPOSE 8000

CMD ["/start.sh"]
