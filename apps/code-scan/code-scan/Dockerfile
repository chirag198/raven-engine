FROM ubuntu:22.04

# Avoid interactive prompts during build
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    curl \
    wget \
    unzip \
    nginx \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Install CodeQL CLI
RUN mkdir -p /opt/codeql && \
    cd /opt/codeql && \
    wget https://github.com/github/codeql-cli-binaries/releases/latest/download/codeql-linux64.zip && \
    unzip codeql-linux64.zip && \
    rm codeql-linux64.zip && \
    chmod +x codeql/codeql

# Add CodeQL to PATH
ENV PATH="/opt/codeql/codeql:${PATH}"

# Download CodeQL standard library and queries
RUN cd /opt/codeql && \
    git clone --depth 1 https://github.com/github/codeql.git queries

# Create Python virtual environment
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:${PATH}"

# Install Python dependencies with uv (no requirements.txt)
RUN pip install --no-cache-dir uv && \
        uv pip install --no-cache-dir \
            flask==3.0.0 \
            flask-cors==4.0.0 \
            requests==2.31.0 \
            gitpython==3.1.40 \
            celery==5.3.4 \
            redis==5.0.1 \
            gunicorn==21.2.0 \
            psutil==5.9.6

# Create application directories
WORKDIR /app
RUN mkdir -p /var/log/supervisor /tmp/codeql-workspace

# Copy backend application
COPY backend/ /app/backend/

# Copy frontend files
COPY www/ /app/www/

# Copy nginx configuration
COPY nginx.conf /etc/nginx/sites-available/default

# Copy supervisor configuration
COPY <<EOF /etc/supervisor/conf.d/supervisord.conf
[supervisord]
nodaemon=true
user=root

[program:nginx]
command=nginx -g "daemon off;"
autostart=true
autorestart=true
stderr_logfile=/var/log/supervisor/nginx.err.log
stdout_logfile=/var/log/supervisor/nginx.out.log

[program:flask-app]
command=/opt/venv/bin/python /app/backend/app.py
directory=/app/backend
autostart=true
autorestart=true
stderr_logfile=/var/log/supervisor/flask.err.log
stdout_logfile=/var/log/supervisor/flask.out.log
environment=PYTHONPATH="/app/backend"
EOF

# Set proper permissions
RUN chown -R www-data:www-data /app/www && \
    chmod -R 755 /app/www

# Expose port
EXPOSE 80

# Start supervisor
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]